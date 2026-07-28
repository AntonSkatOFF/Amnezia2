#!/bin/bash

echo "========================================="
echo "  Скрипт полного удаления Amnezia Panel"
echo "========================================="
echo ""

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Проверка прав root
if [ "$EUID" -ne 0 ]; then 
  echo -e "${RED}Ошибка: Запустите скрипт от имени root (sudo ./uninstall.sh)${NC}"
  exit 1
fi

echo -e "${YELLOW}Внимание! Это действие необратимо.${NC}"
read -p "Вы уверены, что хотите удалить панель и все данные? (y/N): " confirm
if [[ ! $confirm =~ ^[Yy]$ ]]; then
    echo "Удаление отменено."
    exit 0
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo ""
echo "[1/6] Остановка служб..."
# Попытка остановить systemd сервис, если он существует
if systemctl is-active --quiet amnezia-panel; then
    systemctl stop amnezia-panel
    systemctl disable amnezia-panel
    rm -f /etc/systemd/system/amnezia-panel.service
    systemctl daemon-reload
    echo "   - Сервис systemd остановлен и удален."
else
    echo "   - Сервис systemd не найден."
fi

# Убийство процесса python, если он запущен в фоне
pkill -f "python3.*app.py" || true

echo ""
echo "[2/6] Удаление Docker контейнеров и образов (если использовались)..."
# Удаляем контейнеры, связанные с amnezia-wg-tools, если они остались
docker rm -f $(docker ps -aq --filter ancestor=amnezia/amnezia-wg-tools) 2>/dev/null || true
# Образы обычно не удаляем, чтобы можно было быстро переустановить, но можно раскомментировать:
# docker rmi amnezia/amnezia-wg-tools 2>/dev/null || true
echo "   - Контейнеры очищены."

echo ""
echo "[3/6] Удаление файлов проекта..."
# Удаляем всё содержимое директории, кроме самого скрипта uninstall.sh (он удалится в конце)
find "$SCRIPT_DIR" -mindepth 1 -maxdepth 1 ! -name 'uninstall.sh' -exec rm -rf {} \;
echo "   - Файлы проекта удалены из $SCRIPT_DIR"

echo ""
echo "[4/6] Удаление системных пакетов (опционально)..."
read -p "Удалить Docker и Python venv пакеты? (Это затронет другие проекты!) (y/N): " remove_sys
if [[ $remove_sys =~ ^[Yy]$ ]]; then
    apt-get remove -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    apt-get autoremove -y
    echo "   - Docker удален."
else
    echo "   - Пропущено."
fi

echo ""
echo "[5/6] Очистка портов..."
# Освобождаем порт 5000, если занят
fuser -k 5000/tcp 2>/dev/null || true
echo "   - Порт 5000 освобожден."

echo ""
echo "[6/6] Удаление скрипта установки..."
rm -f "$SCRIPT_DIR/uninstall.sh"

echo ""
echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}  Панель успешно удалена!${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""
echo "Если вы устанавливали панель в /opt/amnezia_panel, папка теперь пуста."
echo "Для полной очистки можно удалить саму папку: rm -rf $SCRIPT_DIR"
