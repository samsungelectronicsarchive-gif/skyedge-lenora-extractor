#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
import threading
import subprocess
import datetime
import time
import signal


# Путь для XDG_RUNTIME_DIR
xdg_runtime_dir = f"/data/data/com.termux/files/usr/tmp/runtime-{os.environ.get('USER','u0_a238')}"

# Создаём папку, если её нет
os.makedirs(xdg_runtime_dir, exist_ok=True)

# Задаём переменную окружения
os.environ["XDG_RUNTIME_DIR"] = xdg_runtime_dir 

from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel, QFileDialog,
    QMessageBox, QVBoxLayout, QHBoxLayout, QComboBox, QTextEdit, QProgressBar, QFrame
)
from PyQt5.QtGui import QPixmap, QPalette, QBrush, QPainterPath, QRegion
from PyQt5.QtCore import Qt, QTimer

# Каталог этого файла
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Directory for logs
LOG_DIR = os.path.join("/storage/emulated/0", "log_LenoraExtractor")
try:
    os.makedirs(LOG_DIR, exist_ok=True)
except Exception:
    LOG_DIR = os.path.join(BASE_DIR, "logs")
    os.makedirs(LOG_DIR, exist_ok=True)

# ---------- Дополнительные классы ----------

class WallpaperBackground(QWidget):
    def __init__(self, image_path=None):
        super().__init__(None, Qt.Window)
        try:
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnBottomHint)
            screen = QApplication.primaryScreen()
            if not screen:
                return
            size = screen.size()
            self.setGeometry(0, 0, size.width(), size.height())
            if image_path and os.path.exists(image_path):
                pixmap = QPixmap(image_path).scaled(size.width(), size.height(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                palette = QPalette()
                palette.setBrush(QPalette.Window, QBrush(pixmap))
                self.setPalette(palette)
                self.setAutoFillBackground(True)
                self.showFullScreen()
        except Exception as e:
            print("WallpaperBackground init error:", e)

    def stop(self):
        try:
            self.close()
        except Exception:
            pass


class WaitWindow(QWidget):
    def __init__(self, message="Пожалуйста, подождите..."):
        super().__init__(None, Qt.Window)
        self.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint | Qt.CustomizeWindowHint)
        self.setFixedSize(500, 120)
        self.setStyleSheet("""
            background-color: rgba(18, 26, 40, 200); 
            color: white; 
            border-radius: 12px;
        """)
        self.center()

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)

        self.label = QLabel(message)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("color: white;")
        layout.addWidget(self.label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(18)
        self.progress.setStyleSheet("""
            QProgressBar { border-radius: 6px; background-color: rgba(0,0,0,60); }
            QProgressBar::chunk { background-color: rgba(78, 91, 126, 200); width: 40px; }
        """)
        layout.addWidget(self.progress)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setFixedHeight(32)
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(28, 41, 66, 120);
                color: white;
                border-radius:6px;
                border: 1px solid rgba(255,255,255,10);
                padding: 6px 10px;
            }
            QPushButton:hover { background-color: rgba(78, 91, 126, 160); }
            QPushButton:pressed { background-color: rgba(18, 26, 40, 200); }
        """)
        layout.addWidget(self.cancel_btn)

        self.setLayout(layout)

    def center(self):
        screen = QApplication.primaryScreen().geometry()
        self.move((screen.width() - self.width()) // 2, (screen.height() - self.height()) // 2)


class StyledFileDialog(QFileDialog):
    """Кастомный QFileDialog со стилями под наше приложение"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setStyleSheet("""
            QFileDialog {
                background-color: rgba(77, 92, 149, 255);
                color: white;
            }
            QFileDialog QLabel {
                color: white;
            }
            QFileDialog QTreeView {
                background-color: rgba(57, 72, 129, 200);
                color: white;
                border: 1px solid rgba(255, 255, 255, 40);
                border-radius: 6px;
            }
            QFileDialog QTreeView::item {
                padding: 5px;
                border-radius: 3px;
            }
            QFileDialog QTreeView::item:selected {
                background-color: rgba(97, 112, 169, 200);
                color: white;
            }
            QFileDialog QTreeView::item:hover {
                background-color: rgba(77, 92, 149, 200);
                color: white;
            }
            QFileDialog QHeaderView::section {
                background-color: rgba(57, 72, 129, 200);
                color: white;
                padding: 5px;
                border: 1px solid rgba(255, 255, 255, 30);
            }
            QFileDialog QComboBox {
                background-color: rgba(77, 92, 149, 200);
                color: white;
                border: 1px solid rgba(255, 255, 255, 40);
                border-radius: 4px;
                padding: 3px;
            }
            QFileDialog QComboBox::drop-down {
                border: none;
            }
            QFileDialog QComboBox QAbstractItemView {
                background-color: rgba(77, 92, 149, 255);
                color: white;
                border: 1px solid rgba(255, 255, 255, 40);
                selection-background-color: rgba(97, 112, 169, 200);
            }
            QFileDialog QPushButton {
                background-color: rgba(97, 112, 169, 180);
                color: white;
                border: 1px solid rgba(255, 255, 255, 40);
                border-radius: 6px;
                padding: 8px 15px;
                font-size: 12px;
                min-width: 80px;
            }
            QFileDialog QPushButton:hover {
                background-color: rgba(117, 132, 189, 220);
            }
            QFileDialog QPushButton:pressed {
                background-color: rgba(57, 72, 129, 200);
            }
            QFileDialog QLineEdit {
                background-color: rgba(57, 72, 129, 200);
                color: white;
                border: 1px solid rgba(255, 255, 255, 40);
                border-radius: 4px;
                padding: 5px;
            }
            QFileDialog QToolButton {
                background-color: rgba(97, 112, 169, 180);
                border: 1px solid rgba(255, 255, 255, 40);
                border-radius: 4px;
            }
            QFileDialog QToolButton:hover {
                background-color: rgba(117, 132, 189, 220);
            }
            QFileDialog QListView {
                background-color: rgba(57, 72, 129, 200);
                color: white;
                border: 1px solid rgba(255, 255, 255, 40);
                border-radius: 6px;
            }
            QFileDialog QListView::item {
                padding: 5px;
                border-radius: 3px;
            }
            QFileDialog QListView::item:selected {
                background-color: rgba(97, 112, 169, 200);
                color: white;
            }
            QFileDialog QListView::item:hover {
                background-color: rgba(77, 92, 149, 200);
                color: white;
            }
            QFileDialog QDialogButtonBox {
                background-color: transparent;
            }
        """)


class ExtractorGUI(QWidget):
    def __init__(self):
        super().__init__()
        self.LANG = "ru"
        self.file_path = ""
        self.folder_path = ""
        self.process = None
        self.process_pg = None

        wallpaper_path = os.path.join(BASE_DIR, "wallpaper.jpg")
        self.bg = WallpaperBackground(wallpaper_path)
        self.wait_window = None

        self.setWindowFlags(Qt.FramelessWindowHint)
        self.radius = 18
        self._old_pos = None

        # Применяем стиль ко всему приложению для диалоговых окон
        self.setup_global_style()
        
        self.init_ui()

    def setup_global_style(self):
        """Устанавливает глобальный стиль для всех диалоговых окон"""
        app_style = """
            QFileDialog {
                background-color: rgba(77, 92, 149, 255);
                color: white;
            }
            QFileDialog QWidget {
                background-color: rgba(77, 92, 149, 255);
                color: white;
            }
            QMessageBox {
                background-color: rgba(77, 92, 149, 255);
                color: white;
            }
            QMessageBox QLabel {
                color: white;
            }
            QMessageBox QPushButton {
                background-color: rgba(97, 112, 169, 180);
                color: white;
                border: 1px solid rgba(255, 255, 255, 40);
                border-radius: 6px;
                padding: 8px 15px;
                min-width: 80px;
            }
            QMessageBox QPushButton:hover {
                background-color: rgba(117, 132, 189, 220);
            }
            QMessageBox QPushButton:pressed {
                background-color: rgba(57, 72, 129, 200);
            }
        """
        QApplication.instance().setStyleSheet(app_style)

    # ------------------- Логирование -------------------
    def _log_to_file(self, text):
        try:
            if self.folder_path:
                log_file = os.path.join(self.folder_path, "log_Extractor.txt")
            else:
                log_file = os.path.join(LOG_DIR, "log_Extractor.txt")
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(text + "\n")
        except Exception:
            pass

    def log(self, text):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{timestamp}] {text}"
        QTimer.singleShot(0, lambda: self.log_box.append(line))
        threading.Thread(target=self._log_to_file, args=(line,), daemon=True).start()

    # ------------------- Выбор файлов и папок -------------------
    def select_file(self):
        dialog = StyledFileDialog(self, "Выбрать файл" if self.LANG=="ru" else "Select File", "/storage/emulated/0")
        path, _ = dialog.getOpenFileName()
        if path:
            self.file_path = path
            self.log(f"📄 Файл выбран: {path}")

    def select_folder(self):
        dialog = StyledFileDialog(self, "Выбрать папку" if self.LANG=="ru" else "Select Folder", "/storage/emulated/0")
        path = dialog.getExistingDirectory()
        if path:
            self.folder_path = path
            self.log(f"📁 Папка выбрана: {path}")

    # ------------------- Язык -------------------
    def change_language(self, index):
        self.LANG = "ru" if index == 0 else "en"

    # ------------------- Извлечение -------------------
    def extract_v2_improved(self):
        if not self.file_path or not self.folder_path:
            QMessageBox.warning(self, "Ошибка", "Выберите файл и папку")
            return
        self.run_script("multiextV2.py", "Извлечение картинок (улучшенная) завершено!", extra_args=[])

    def run_firmware_analyzer(self):
        """Запуск Firmware Analyzer"""
        if not self.file_path:
            QMessageBox.warning(self, "Ошибка", "Выберите файл для анализа")
            return
        
        script_path = os.path.join(BASE_DIR, "Uiany.py")
        if not os.path.exists(script_path):
            self.log(f"❌ Скрипт Firmware Analyzer не найден: Uiany.py")
            return
        
        self.log("🔍 Запуск Firmware Analyzer...")
        self.run_script("Uiany.py", "Анализ прошивки завершён!", extra_args=[])

    def _set_running_state(self, running: bool):
        for btn in (self.extract_btn, self.extract_v2_btn, self.extract_v2_improved_btn, 
                   self.recovery_btn, self.boot_btn, self.analyzer_btn):
            try: 
                btn.setEnabled(not running)
            except Exception: 
                pass
        try:
            self.stop_btn.setEnabled(running)
            self.file_btn.setEnabled(not running)
            self.folder_btn.setEnabled(not running)
        except Exception: 
            pass

    def run_script(self, script_name, finish_msg, extra_args=None):
        if not self.file_path or not self.folder_path:
            QMessageBox.warning(self, "Ошибка", "Выберите файл и папку")
            return

        script_path = os.path.join(BASE_DIR, script_name)
        if not os.path.exists(script_path):
            self.log(f"❌ Скрипт не найден: {script_name}")
            return

        if self.process and self.process.poll() is None:
            self.log("⚠ Процесс уже запущен — остановите или дождитесь завершения.")
            return

        self.wait_window = WaitWindow(f"{finish_msg}... Подождите")
        try:
            self.wait_window.cancel_btn.clicked.connect(self.stop_extraction)
            self.wait_window.show()
        except Exception:
            pass

        python_exec = sys.executable or "python3"
        cmd = [python_exec, script_path]
        if extra_args:
            cmd.extend(extra_args)
        cmd.append(self.file_path)
        cmd.append(self.folder_path)
        self.log(f"▶ Команда: {' '.join(cmd)}")

        def target():
            try:
                preexec = os.setsid if os.name == "posix" and hasattr(os, "setsid") else None
                self.process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, bufsize=1, preexec_fn=preexec)
                try:
                    self.process_pg = os.getpgid(self.process.pid) if hasattr(os, "getpgid") else None
                except Exception:
                    self.process_pg = None

                QTimer.singleShot(0, lambda: self._set_running_state(True))

                for line in iter(self.process.stdout.readline, ''):
                    if not line: break
                    self.log(line.rstrip('\n'))

                self.process.wait()
                code = self.process.returncode
                if code == 0:
                    self.log(f"✅ {finish_msg}")
                else:
                    self.log(f"❌ Скрипт завершился с кодом {code}")

            except Exception as e:
                self.log(f"⚠ Ошибка при запуске: {e}")
            finally:
                try: 
                    self.process.stdout.close()
                except Exception: 
                    pass
                self.process = None
                self.process_pg = None
                QTimer.singleShot(0, lambda: self._set_running_state(False))
                QTimer.singleShot(0, lambda: (self.wait_window.close() if self.wait_window else None))
                self.wait_window = None

        threading.Thread(target=target, daemon=True).start()

    def stop_extraction(self):
        proc = getattr(self, "process", None)
        pg = getattr(self, "process_pg", None)
        if proc and proc.poll() is None:
            self.log("🛑 Останавливаю процесс...")
            try: 
                proc.terminate()
            except Exception as e: 
                self.log(f"⚠ Ошибка при terminate(): {e}")
            time.sleep(0.3)
            if proc.poll() is None:
                try:
                    if pg and os.name == "posix":
                        os.killpg(pg, signal.SIGKILL)
                    else:
                        proc.kill()
                except Exception as e:
                    self.log(f"⚠ Ошибка при принудительном завершении: {e}")
            self.log("🛑 Извлечение остановлено.")
            self.process = None
            self.process_pg = None
            self._set_running_state(False)
            if self.wait_window: 
                self.wait_window.close(); 
                self.wait_window=None
        else:
            self.log("⚠ Нет активного процесса для остановки.")

    def restart_extractor(self):
        try: 
            self.bg.stop()
        except Exception: 
            pass
        python = sys.executable or "python3"
        try:
            os.execl(python, python, __file__)
        except Exception as e:
            self.log(f"⚠ Не удалось перезапустить: {e}")

    def confirm_exit(self):
        reply = QMessageBox.question(self, "Выход" if self.LANG=="ru" else "Exit",
                                     "Вы точно хотите закрыть программу?" if self.LANG=="ru" else "Are you sure you want to exit?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            try: 
                self.bg.stop()
            except Exception: 
                pass
            if self.process and self.process.poll() is None:
                self.stop_extraction()
            self.close()

    # ------------------- Перетаскивание окна -------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._old_pos = event.globalPos()
            event.accept()

    def mouseMoveEvent(self, event):
        try:
            if self._old_pos and event.buttons() & Qt.LeftButton:
                delta = event.globalPos() - self._old_pos
                self.move(self.x() + delta.x(), self.y() + delta.y())
                self._old_pos = event.globalPos()
        except Exception:
            pass
        event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._old_pos = None
        event.accept()

    # ------------------- UI -------------------
    def init_ui(self):
        self.setWindowTitle("SkyEdge Lenora Extractor 31 Ultra")
        self.setFixedSize(700, 600)
        
        # Основной макет с двумя колонками
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ЛЕВАЯ ПАНЕЛЬ - НАВИГАЦИЯ
        nav_frame = QFrame()
        nav_frame.setFixedWidth(180)
        nav_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(57, 72, 129, 200);
                border-top-left-radius: 18px;
                border-bottom-left-radius: 18px;
            }
        """)
        
        nav_layout = QVBoxLayout()
        nav_layout.setContentsMargins(10, 20, 10, 20)
        nav_layout.setSpacing(8)
        
        # Заголовок навигации
        nav_title = QLabel("Меню")
        nav_title.setStyleSheet("""
            QLabel {
                color: white;
                font-weight: bold;
                font-size: 14px;
                padding: 8px;
                border-bottom: 1px solid rgba(255,255,255,40);
            }
        """)
        nav_title.setAlignment(Qt.AlignCenter)
        nav_layout.addWidget(nav_title)
        
        # Стиль кнопок - сделаны ярче
        btn_style = """
            QPushButton {
                background-color: rgba(97, 112, 169, 180);
                color: white;
                border: 1px solid rgba(255,255,255,40);
                border-radius: 6px;
                padding: 10px;
                text-align: left;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: rgba(117, 132, 189, 220);
            }
            QPushButton:pressed {
                background-color: rgba(77, 92, 149, 200);
            }
            QPushButton:disabled {
                background-color: rgba(67, 82, 139, 150);
                color: rgba(200,200,200,120);
            }
        """
        
        # Создаем кнопки навигации
        self.file_btn = QPushButton(" Выбрать файлы")
        self.folder_btn = QPushButton(" Выбрать папку")
        self.extract_btn = QPushButton(" Извлечь картинки")
        self.extract_v2_btn = QPushButton(" Извлечь из ABL")
        self.extract_v2_improved_btn = QPushButton("Извлечь картинки +")
        self.analyzer_btn = QPushButton(" Firmware Analyzer")
        self.recovery_btn = QPushButton(" Извлечь recovery")
        self.boot_btn = QPushButton(" Извлечь boot")
        self.restart_btn = QPushButton(" Перезапуск")
        self.stop_btn = QPushButton(" Остановить")
        self.exit_btn = QPushButton(" Выход")
        
        nav_buttons_widgets = [
            self.file_btn, self.folder_btn, self.extract_btn,
            self.extract_v2_btn, self.extract_v2_improved_btn,
            self.analyzer_btn, self.recovery_btn, self.boot_btn,
            self.restart_btn, self.stop_btn, self.exit_btn
        ]
        
        for btn in nav_buttons_widgets:
            btn.setStyleSheet(btn_style)
            nav_layout.addWidget(btn)
        
        self.stop_btn.setEnabled(False)
        
        nav_layout.addStretch()
        nav_frame.setLayout(nav_layout)
        main_layout.addWidget(nav_frame)

        # ПРАВАЯ ПАНЕЛЬ - КОНТЕНТ
        content_frame = QFrame()
        content_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(77, 92, 149, 1);
                border-top-right-radius: 18px;
                border-bottom-right-radius: 18px;
            }
        """)
        
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(20, 20, 20, 20)
        content_layout.setSpacing(12)

        # Заголовок
        title = QLabel("SkyEdge Lenora Extractor 31 Ultra")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                color: white;
                padding-bottom: 10px;
                border-bottom: 2px solid rgba(255,255,255,50);
            }
        """)
        content_layout.addWidget(title)

        # Приветствие
        welcome_label = QLabel("Добро пожаловать в SkyEdge Lenora Extractor")
        welcome_label.setStyleSheet("font-size: 14px; color: white; font-weight: bold;")
        content_layout.addWidget(welcome_label)

        # Описание
        desc_text = """SkyEdge Lenora Extractor - профессиональный инструмент для извлечения файлов из прошивок

Возможности:
- Извлечение из Abl, Sbl, Aboot, Sboot, Param, Up_param
- Работа с Recovery.img и Boot.img
- Простое извлечение картинок из любых файлов
- Firmware Analyzer - детальный анализ прошивок и извлечение их
- В случае проблемы можно перезапустить экстрактор

Следите за новостями! https://t.me/skyedgetools

Важно!

Мод разработан официально SkyEdge Tools не волнуйтесь о утечки данных и так далее если код будет модифицирован то программа сообщит вам это помогайте нам в telegram-канале выше и находите баги и ошибки!""" 
        
        desc_label = QLabel(desc_text)
        desc_label.setStyleSheet("""
            QLabel {
                background-color: rgba(57, 72, 129, 150);
                color: white;
                padding: 15px;
                border-radius: 8px;
                font-size: 12px;
                line-height: 1.4;
            }
        """)
        desc_label.setWordWrap(True)
        content_layout.addWidget(desc_label)

        # Лог
        log_label = QLabel("Лог выполнения:")
        log_label.setStyleSheet("color: white; font-weight: bold;")
        content_layout.addWidget(log_label)
        
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setFixedHeight(150)
        self.log_box.setStyleSheet("""
            QTextEdit {
                background-color: rgba(47, 62, 119, 180);
                color: rgba(120, 255, 120, 1);
                border-radius: 8px;
                font-family: monospace;
                font-size: 11px;
                padding: 8px;
                border: 1px solid rgba(255,255,255,30);
            }
        """)
        content_layout.addWidget(self.log_box)

        # Статус бар
        status_layout = QHBoxLayout()
        
        self.page_label = QLabel("Lenora 11 Turbo Realistic Mod")
        self.page_label.setStyleSheet("color: rgba(255,255,255,200); font-size: 11px;")
        
        status_label = QLabel("SkyEdge 2026")
        status_label.setStyleSheet("color: #FFFFFF; font-weight: bold;")
        
        version_label = QLabel(f"v11.01.00 | Lenora UI 11")
        version_label.setStyleSheet("color: rgba(255,255,255,200); font-size: 11px;")
        
        # Кнопки навигации (декоративные)
        nav_buttons_layout = QHBoxLayout()
        back_btn = QPushButton("< Назад")
        next_btn = QPushButton("")

        back_btn.hide()
        next_btn.hide()
        
        for btn in [back_btn, next_btn]:
            btn.setStyleSheet("""
                QPushButton {
                    background-color: rgba(97, 112, 169, 150);
                    color: white;
                    border-radius: 4px;
                    padding: 4px 10px;
                    font-size: 11px;
                    border: none;
                }
                QPushButton:hover { background-color: rgba(117, 132, 189, 200); }
            """)
            nav_buttons_layout.addWidget(btn)
        
        status_layout.addWidget(self.page_label)
        status_layout.addStretch()
        status_layout.addWidget(status_label)
        status_layout.addStretch()
        status_layout.addLayout(nav_buttons_layout)
        status_layout.addStretch()
        status_layout.addWidget(version_label)
        
        content_layout.addLayout(status_layout)

        content_frame.setLayout(content_layout)
        main_layout.addWidget(content_frame)

        self.setLayout(main_layout)

        # Подключаем кнопки
        self.file_btn.clicked.connect(self.select_file)
        self.folder_btn.clicked.connect(self.select_folder)
        self.extract_btn.clicked.connect(lambda: self.run_script("multiext.py", "Извлечение картинок идёт, пожалуйста подождите"))
        self.extract_v2_btn.clicked.connect(lambda: self.run_script("extforabl.py", "Извлечение картинок идёт, пожалуйста подождите"))
        self.extract_v2_improved_btn.clicked.connect(self.extract_v2_improved)
        self.analyzer_btn.clicked.connect(self.run_firmware_analyzer)
        self.recovery_btn.clicked.connect(lambda: self.run_script("recext.py", "Извлечение recovery завершено!"))
        self.boot_btn.clicked.connect(lambda: self.run_script("bootext.py", "Извлечение boot завершено!"))
        self.stop_btn.clicked.connect(self.stop_extraction)
        self.restart_btn.clicked.connect(self.restart_extractor)
        self.exit_btn.clicked.connect(self.confirm_exit)

        # Закругленные углы для всего окна
        try:
            path = QPainterPath()
            path.addRoundedRect(0, 0, self.width(), self.height(), self.radius, self.radius)
            region = QRegion(path.toFillPolygon().toPolygon())
            self.setMask(region)
        except Exception:
            pass

        self.center()
        self.show()

    def center(self):
        screen = QApplication.primaryScreen().geometry()
        self.move((screen.width() - self.width()) // 2, (screen.height() - self.height()) // 2)


# ------------------- Запуск -------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    gui = ExtractorGUI()
    sys.exit(app.exec_())