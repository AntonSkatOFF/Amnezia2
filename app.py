#!/usr/bin/env python3
"""
AmneziaWG Web Panel - Server Application
Version 2.0
"""

import os
import sys
import json
import hashlib
import secrets
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
import subprocess
import re

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'amnezia_panel.db')
CONFIGS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'configs')

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with tables"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            telegram_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create clients table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            private_key TEXT NOT NULL,
            public_key TEXT NOT NULL,
            preshared_key TEXT,
            dns_servers TEXT DEFAULT '8.8.8.8,8.8.4.4',
            expiration_date TIMESTAMP,
            is_active INTEGER DEFAULT 1,
            telegram_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create server config table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS server_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            interface_name TEXT DEFAULT 'wg0',
            port INTEGER DEFAULT 51820,
            server_private_key TEXT,
            server_public_key TEXT,
            server_ip TEXT DEFAULT '10.0.0.1',
            subnet_mask TEXT DEFAULT '/24',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

def hash_password(password):
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to require admin privileges"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login'))
        if not session.get('is_admin'):
            flash('Admin access required.', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def generate_wg_keys():
    """Generate AmneziaWG key pair using official Docker image"""
    try:
        # Check if docker is available
        subprocess.run(["docker", "--version"], check=True, capture_output=True)
        
        # Generate private key using Amnezia WG tools
        result_priv = subprocess.run(
            ["docker", "run", "--rm", "amnezia/amnezia-wg-tools", "genkey"],
            capture_output=True, text=True, check=True
        )
        private_key = result_priv.stdout.strip()
        
        # Generate public key from private
        result_pub = subprocess.run(
            ["docker", "run", "--rm", "-i", "amnezia/amnezia-wg-tools", "pubkey"],
            input=private_key, capture_output=True, text=True, check=True
        )
        public_key = result_pub.stdout.strip()
        
        # Generate preshared key
        result_psk = subprocess.run(
            ["docker", "run", "--rm", "amnezia/amnezia-wg-tools", "genpsk"],
            capture_output=True, text=True, check=True
        )
        preshared_key = result_psk.stdout.strip()
        
        return private_key, public_key, preshared_key
    except subprocess.CalledProcessError as e:
        print(f"Error generating keys with Docker: {e}")
        raise Exception("Failed to generate AmneziaWG keys. Ensure Docker is installed and running, and internet access is available to pull amnezia/amnezia-wg-tools image.")
    except FileNotFoundError:
        raise Exception("Docker not found. Please install Docker first.")

def check_expiration():
    """Check and deactivate expired configs"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE clients 
        SET is_active = 0 
        WHERE expiration_date IS NOT NULL 
        AND expiration_date < CURRENT_TIMESTAMP
        AND is_active = 1
    ''')
    conn.commit()
    conn.close()

@app.route('/')
def index():
    """Redirect to login or dashboard"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        
        if user and user['password_hash'] == hash_password(password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = bool(user['is_admin'])
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Logout"""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard"""
    check_expiration()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM clients ORDER BY created_at DESC')
    clients_rows = cursor.fetchall()
    conn.close()
    
    # Convert to list of dicts for modification
    clients = []
    for client in clients_rows:
        client_dict = dict(client)
        if client_dict['expiration_date']:
            exp_date = datetime.fromisoformat(client_dict['expiration_date'])
            client_dict['is_expired'] = exp_date < datetime.now()
        else:
            client_dict['is_expired'] = False
        clients.append(client_dict)
    
    return render_template('dashboard.html', clients=clients, is_admin=session.get('is_admin', False))

@app.route('/client/add', methods=['POST'])
@admin_required
def add_client():
    """Add new client"""
    name = request.form.get('name')
    expiration_date = request.form.get('expiration_date')
    dns_servers = request.form.get('dns_servers', '8.8.8.8,8.8.4.4')
    telegram_id = request.form.get('telegram_id')
    
    if not name:
        flash('Client name is required.', 'error')
        return redirect(url_for('dashboard'))
    
    private_key, public_key, preshared_key = generate_wg_keys()
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO clients (name, private_key, public_key, preshared_key, dns_servers, expiration_date, telegram_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (name, private_key, public_key, preshared_key, dns_servers, expiration_date if expiration_date else None, telegram_id))
    conn.commit()
    conn.close()
    
    flash(f'Client "{name}" added successfully!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/client/<int:client_id>/edit', methods=['POST'])
@admin_required
def edit_client(client_id):
    """Edit client"""
    name = request.form.get('name')
    expiration_date = request.form.get('expiration_date')
    dns_servers = request.form.get('dns_servers', '8.8.8.8,8.8.4.4')
    telegram_id = request.form.get('telegram_id')
    is_active = 1 if request.form.get('is_active') else 0
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE clients 
        SET name = ?, expiration_date = ?, dns_servers = ?, telegram_id = ?, is_active = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    ''', (name, expiration_date if expiration_date else None, dns_servers, telegram_id, is_active, client_id))
    conn.commit()
    conn.close()
    
    flash(f'Client "{name}" updated successfully!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/client/<int:client_id>/toggle', methods=['POST'])
@admin_required
def toggle_client(client_id):
    """Toggle client active status"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE clients SET is_active = NOT is_active WHERE id = ?', (client_id,))
    conn.commit()
    conn.close()
    
    flash('Client status updated.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/client/<int:client_id>/delete', methods=['POST'])
@admin_required
def delete_client(client_id):
    """Delete client"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM clients WHERE id = ?', (client_id,))
    conn.commit()
    conn.close()
    
    flash('Client deleted.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/client/<int:client_id>/config')
@login_required
def get_client_config(client_id):
    """Get client config file"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM clients WHERE id = ?', (client_id,))
    client = cursor.fetchone()
    
    if not client:
        flash('Client not found.', 'error')
        return redirect(url_for('dashboard'))
    
    # Check if user has access (admin or own config via telegram)
    if not session.get('is_admin'):
        if not client['telegram_id'] or client['telegram_id'] != session.get('telegram_id'):
            flash('Access denied.', 'error')
            return redirect(url_for('dashboard'))
    
    conn.close()
    
    # Generate config content
    config_content = f"""[Interface]
PrivateKey = {client['private_key']}
Address = 10.0.0.{client['id'] + 2}/24
DNS = {client['dns_servers']}

[Peer]
PublicKey = SERVER_PUBLIC_KEY
PresharedKey = {client['preshared_key']}
Endpoint = YOUR_SERVER_IP:51820
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = 25
"""
    
    from flask import Response
    return Response(
        config_content,
        mimetype='text/plain',
        headers={'Content-Disposition': f'attachment;filename={client["name"]}.conf'}
    )

@app.route('/api/client/<int:client_id>/public_key')
@login_required
def get_client_public_key(client_id):
    """Get client public key as JSON"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT public_key FROM clients WHERE id = ?', (client_id,))
    client = cursor.fetchone()
    conn.close()
    
    if not client:
        return jsonify({'error': 'Client not found'}), 404
    
    return jsonify({'public_key': client['public_key']})

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='AmneziaWG Web Panel')
    parser.add_argument('--init-admin', metavar='USER:PASS', help='Initialize admin user')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind to')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    
    args = parser.parse_args()
    
    # Initialize database
    init_db()
    
    # Create configs directory
    os.makedirs(CONFIGS_DIR, exist_ok=True)
    
    # Initialize admin user if requested
    if args.init_admin:
        parts = args.init_admin.split(':')
        if len(parts) != 2:
            print("Error: Use format --init-admin username:password")
            sys.exit(1)
        
        username, password = parts
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO users (username, password_hash, is_admin)
                VALUES (?, ?, 1)
            ''', (username, hash_password(password)))
            conn.commit()
            print(f"Admin user '{username}' created successfully!")
        except sqlite3.IntegrityError:
            print(f"User '{username}' already exists!")
        finally:
            conn.close()
        sys.exit(0)
    
    # Check if any admin exists
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_admin = 1')
    admin_count = cursor.fetchone()[0]
    conn.close()
    
    if admin_count == 0:
        print("\n" + "="*50)
        print("WARNING: No admin user found!")
        print("Create one with: python app.py --init-admin username:password")
        print("="*50 + "\n")
    
    print(f"Starting AmneziaWG Web Panel on {args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=args.debug)
