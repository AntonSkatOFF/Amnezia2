// AmneziaWG Panel JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Copy public key functionality
    const copyButtons = document.querySelectorAll('.copy-key');
    copyButtons.forEach(button => {
        button.addEventListener('click', function() {
            const publicKey = this.getAttribute('data-key');
            navigator.clipboard.writeText(publicKey).then(() => {
                // Show temporary feedback
                const originalText = this.textContent;
                this.textContent = '✓';
                this.style.backgroundColor = '#00b894';
                
                setTimeout(() => {
                    this.textContent = originalText;
                    this.style.backgroundColor = '';
                }, 1500);
            }).catch(err => {
                console.error('Failed to copy:', err);
                alert('Failed to copy public key');
            });
        });
    });

    // Edit modal functionality
    const editButtons = document.querySelectorAll('.btn-edit');
    const modal = document.getElementById('editModal');
    const closeButtons = document.querySelectorAll('.modal .close');
    const editForm = document.getElementById('editForm');

    if (editButtons.length > 0 && modal && editForm) {
        editButtons.forEach(button => {
            button.addEventListener('click', function() {
                const clientId = this.getAttribute('data-id');
                const name = this.getAttribute('data-name');
                const expiration = this.getAttribute('data-expiration');
                const dns = this.getAttribute('data-dns');
                const telegram = this.getAttribute('data-telegram');
                const isActive = this.getAttribute('data-active') === '1';
                const userId = this.getAttribute('data-userid');

                // Populate form fields
                document.getElementById('edit_name').value = name;

                if (expiration) {
                    // Convert ISO format to datetime-local format
                    const expDate = new Date(expiration);
                    const localDate = expDate.toISOString().slice(0, 16);
                    document.getElementById('edit_expiration_date').value = localDate;
                } else {
                    document.getElementById('edit_expiration_date').value = '';
                }

                document.getElementById('edit_dns_servers').value = dns;
                document.getElementById('edit_telegram_id').value = telegram;
                document.getElementById('edit_is_active').checked = isActive;
                document.getElementById('edit_user_id').value = userId || '';

                document.getElementById('edit_new_username').value = '';
                document.getElementById('edit_new_password').value = '';

                // Set form action
                editForm.action = `/client/${clientId}/edit`;

                // Show modal
                modal.classList.add('show');
            });
        });

        // Close modal
        closeButtons.forEach(button => {
            button.addEventListener('click', function() {
                modal.classList.remove('show');
            });
        });

        // Close modal when clicking outside
        window.addEventListener('click', function(event) {
            if (event.target === modal) {
                modal.classList.remove('show');
            }
        });
    }

    // Client-only edit modal functionality
    const editClientOnlyButtons = document.querySelectorAll('.btn-edit-client-only');
    const clientOnlyModal = document.getElementById('editClientOnlyModal');
    const closeClientOnlyButtons = document.querySelectorAll('.modal .close-client-only');
    const editClientOnlyForm = document.getElementById('editClientOnlyForm');

    if (editClientOnlyButtons.length > 0 && clientOnlyModal && editClientOnlyForm) {
        editClientOnlyButtons.forEach(button => {
            button.addEventListener('click', function() {
                const clientId = this.getAttribute('data-id');
                const dns = this.getAttribute('data-dns');

                document.getElementById('client_edit_dns_servers').value = dns;
                editClientOnlyForm.action = `/client/${clientId}/edit`;
                clientOnlyModal.classList.add('show');
            });
        });

        closeClientOnlyButtons.forEach(button => {
            button.addEventListener('click', function() {
                clientOnlyModal.classList.remove('show');
            });
        });

        window.addEventListener('click', function(event) {
            if (event.target === clientOnlyModal) {
                clientOnlyModal.classList.remove('show');
            }
        });
    }

    // View Config Modal
    const viewConfigButtons = document.querySelectorAll('.btn-view-config');
    const viewConfigModal = document.getElementById('viewConfigModal');
    const closeViewConfigButtons = document.querySelectorAll('.close-view-config');
    const configTextContent = document.getElementById('config-text-content');
    const copyConfigBtn = document.getElementById('copy-config-btn');

    if (viewConfigButtons.length > 0 && viewConfigModal) {
        viewConfigButtons.forEach(button => {
            button.addEventListener('click', async function() {
                const clientId = this.getAttribute('data-id');
                configTextContent.textContent = 'Loading...';
                viewConfigModal.classList.add('show');

                try {
                    const response = await fetch(`/client/${clientId}/config_text`);
                    const data = await response.json();

                    if (data.config) {
                        configTextContent.textContent = data.config;
                    } else {
                        configTextContent.textContent = 'Error loading configuration: ' + (data.error || 'Unknown error');
                    }
                } catch (error) {
                    configTextContent.textContent = 'Error loading configuration: ' + error.message;
                }
            });
        });

        closeViewConfigButtons.forEach(button => {
            button.addEventListener('click', function() {
                viewConfigModal.classList.remove('show');
            });
        });

        window.addEventListener('click', function(event) {
            if (event.target === viewConfigModal) {
                viewConfigModal.classList.remove('show');
            }
        });

        if (copyConfigBtn) {
            copyConfigBtn.addEventListener('click', function() {
                const textToCopy = configTextContent.textContent;
                navigator.clipboard.writeText(textToCopy).then(() => {
                    const originalText = copyConfigBtn.textContent;
                    copyConfigBtn.textContent = 'Copied!';
                    setTimeout(() => {
                        copyConfigBtn.textContent = originalText;
                    }, 2000);
                });
            });
        }
    }

    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity 0.5s';
            setTimeout(() => {
                alert.remove();
            }, 500);
        }, 5000);
    });

    // Form validation for DNS servers
    const dnsInput = document.getElementById('dns_servers');
    if (dnsInput) {
        dnsInput.addEventListener('blur', function() {
            const dnsValue = this.value.trim();
            const dnsPattern = /^(\d{1,3}\.){3}\d{1,3}(,\s*(\d{1,3}\.){3}\d{1,3})*$/;
            
            if (dnsValue && !dnsPattern.test(dnsValue)) {
                this.style.borderColor = '#e74c3c';
                console.warn('Invalid DNS format. Expected: IP,IP or IP');
            } else {
                this.style.borderColor = '#dfe6e9';
            }
        });
    }
});

// Helper function to format date
function formatDate(dateString) {
    if (!dateString) return 'No expiration';
    
    const date = new Date(dateString);
    const options = { 
        year: 'numeric', 
        month: 'short', 
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    };
    return date.toLocaleDateString('en-US', options);
}

// Helper function to check if date is expired
function isExpired(dateString) {
    if (!dateString) return false;
    return new Date(dateString) < new Date();
}
