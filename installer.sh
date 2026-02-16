#!/data/data/com.termux/files/usr/bin/bash

echo "==========================================="
echo " SkyEdge Lenora Extractor – установка"
echo "==========================================="

# Обновление системы
echo "[1/8] Обновление пакетов..."
pkg update -y && pkg upgrade -y

# Базовые пакеты
echo "[2/8] Установка Python и базовых утилит..."
pkg install -y python git clang make

# Репозитории
echo "[3/8] Подключение X11 репозитория..."
pkg install -y x11-repo

# Qt и PyQt5
echo "[4/8] Установка Qt5 и PyQt5..."
pkg install -y qt5-base qt5-tools pyqt5

# X-сервер (два варианта)
echo "[5/8] Установка Termux X11 и VNC..."
pkg install -y termux-x11-nightly tigervnc

# Звук (нужен Qt)
echo "[6/8] Установка PulseAudio..."
pkg install -y pulseaudio

# Доступ к памяти Android
echo "[7/8] Настройка доступа к памяти..."
termux-setup-storage

# Проверка PyQt5
echo "[8/8] Проверка PyQt5..."
python - << 'EOF'
from PyQt5.QtWidgets import QApplication, QLabel
import sys
app = QApplication(sys.argv)
QLabel("PyQt5 работает ✔").show()
app.exec_()
EOF

echo "==========================================="
echo " Установка завершена!"
echo "==========================================="
echo ""
echo "Для запуска GUI:"
echo "  termux-x11 :0 &"
echo "  export DISPLAY=:0"
echo "  python your_script.py"
echo ""