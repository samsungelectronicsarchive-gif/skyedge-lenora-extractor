#!/usr/bin/env python3
"""
Скрипт для извлечения изображений из файлов с помощью binwalk
Использование: python file.py (file directory) (folder directory)
"""

import sys
import os
import subprocess
import shutil
from pathlib import Path

def extract_images_with_binwalk(file_path, output_folder):
    """
    Извлекает изображения из файла с помощью binwalk
    """
    # Создаем выходную папку, если она не существует
    os.makedirs(output_folder, exist_ok=True)
    
    # Проверяем существование файла
    if not os.path.exists(file_path):
        print(f"Ошибка: Файл '{file_path}' не найден!")
        return False
    
    # Формируем команду binwalk
    command = [
        'binwalk',
        '-M',  # рекурсивное сканирование
        '-z',  # выполнить carv
        '-D', 'jpeg:jpg',  # извлекать JPEG как .jpg
        '-D', 'png:png',   # извлекать PNG как .png
        '-D', 'bmp:bmp',   # извлекать BMP как .bmp
        file_path
    ]
    
    print(f"Извлечение изображений из: {file_path}")
    print(f"Выходная папка: {output_folder}")
    print(f"Выполняемая команда: {' '.join(command)}")
    
    try:
        # Выполняем команду binwalk
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False  # Не вызываем исключение при ненулевом коде возврата
        )
        
        # Выводим вывод binwalk
        if result.stdout:
            print("Вывод binwalk:")
            print(result.stdout)
        
        if result.stderr:
            print("Ошибки binwalk:")
            print(result.stderr)
        
        # Проверяем код возврата
        if result.returncode != 0:
            print(f"Binwalk завершился с кодом ошибки: {result.returncode}")
            # Binwalk может возвращать ненулевой код даже при частичном успехе
            # Поэтому продолжаем обработку
        
        # По умолчанию binwalk создает папку с именем файла в текущей директории
        # Находим созданную папку и копируем файлы
        extracted_folder = None
        
        # Проверяем несколько возможных мест
        possible_paths = [
            os.path.join(os.path.dirname(file_path), f"_extracted"),
            os.path.join(os.path.dirname(file_path), f"{os.path.basename(file_path)}.extracted"),
            "_extracted",
            f"{os.path.basename(file_path)}.extracted",
        ]
        
        for path in possible_paths:
            if os.path.exists(path) and os.path.isdir(path):
                extracted_folder = path
                break
        
        if extracted_folder:
            print(f"Найдена папка с извлеченными файлами: {extracted_folder}")
            
            # Копируем все найденные изображения
            copied_files = []
            extensions = ('.jpg', '.jpeg', '.png', '.bmp')
            
            for root, dirs, files in os.walk(extracted_folder):
                for file in files:
                    if file.lower().endswith(extensions):
                        src_path = os.path.join(root, file)
                        dst_path = os.path.join(output_folder, file)
                        
                        # Проверяем, существует ли файл с таким именем
                        counter = 1
                        base_name = os.path.splitext(file)[0]
                        extension = os.path.splitext(file)[1]
                        
                        while os.path.exists(dst_path):
                            dst_path = os.path.join(output_folder, f"{base_name}_{counter}{extension}")
                            counter += 1
                        
                        shutil.copy2(src_path, dst_path)
                        copied_files.append(dst_path)
                        print(f"Скопировано: {os.path.basename(dst_path)}")
            
            print(f"\nВсего извлечено изображений: {len(copied_files)}")
            return True
        else:
            print("Не удалось найти папку с извлеченными файлами")
            return False
            
    except FileNotFoundError:
        print("Ошибка: binwalk не найден. Убедитесь, что binwalk установлен и доступен в PATH.")
        return False
    except Exception as e:
        print(f"Произошла ошибка: {e}")
        return False

def main():
    # Проверяем аргументы командной строки
    if len(sys.argv) != 3:
        print("Использование: python file.py <файл_для_анализа> <выходная_папка>")
        print("\nПримеры:")
        print("  python extract_images.py suspicious_file.bin ./extracted_images")
        print("  python extract_images.py /path/to/file.dump ./output")
        sys.exit(1)
    
    file_path = sys.argv[1]
    output_folder = sys.argv[2]
    
    # Извлекаем изображения
    success = extract_images_with_binwalk(file_path, output_folder)
    
    if success:
        print(f"\nОперация завершена успешно!")
        print(f"Извлеченные изображения находятся в: {output_folder}")
    else:
        print(f"\nОперация завершилась с ошибками")
        sys.exit(1)

if __name__ == "__main__":
    main()