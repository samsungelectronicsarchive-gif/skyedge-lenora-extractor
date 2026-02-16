#!/usr/bin/env python3
# coding: utf-8

import os
import re
import struct
import subprocess
import sys
from PIL import Image  # <-- для проверки изображений
import glob
import shutil

# -------------------------------
#  Run commands
# -------------------------------
def run(cmd):
    p = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return p.stdout.decode(errors='ignore')

# -------------------------------
#  Find FV with binwalk
# -------------------------------
def find_fv(elf_path):
    print("[*] Запуск binwalk для поиска FV...")
    out = run(f"binwalk {elf_path}")
    offsets = []

    for line in out.splitlines():
        if "UEFI PI Firmware Volume" in line:
            parts = line.split()
            off = int(parts[0])
            print(f"[+] Найден FV offset = 0x{off:X}")
            offsets.append(off)

    if not offsets:
        print("[-] FV не найден!")
        sys.exit(1)

    return offsets

# -------------------------------
#  Cut FV from ELF
# -------------------------------
def cut_fv(elf_path, offsets, out_dir):
    fv_paths = []
    size = os.path.getsize(elf_path)

    with open(elf_path, "rb") as f:
        data = f.read()

    for i, off in enumerate(offsets):
        # Estimate FV size: until next FV or EOF
        if i + 1 < len(offsets):
            end = offsets[i + 1]
        else:
            end = size

        fv = data[off:end]
        out_fv = os.path.join(out_dir, f"fv_{i:02}.bin")
        with open(out_fv, "wb") as fw:
            fw.write(fv)

        print(f"[✓] FV сохранён: {out_fv}, size={len(fv)}")
        fv_paths.append(out_fv)

    return fv_paths

# -------------------------------
#  Extract with binwalk -e
# -------------------------------
def extract_binwalk(fv_path):
    print(f"[*] Распаковка binwalk: {fv_path}")
    run(f"rm -rf _{os.path.basename(fv_path)}.extracted*")
    run(f'binwalk -e "{fv_path}"')  # Кавычки для путей с пробелами

# -------------------------------
#  Найти распакованную папку после binwalk
# -------------------------------
def get_extracted_dir(fv_path):
    pattern = f"_{os.path.basename(fv_path)}.extracted*"
    matches = glob.glob(pattern)
    for m in matches:
        if os.path.isdir(m):
            return m
    return None

# -------------------------------
#  Extract JPG from raw data
# -------------------------------
def extract_jpg(raw_data, out_dir, count, img_type="jpg"):
    jpg_start = [m.start() for m in re.finditer(b'\xff\xd8', raw_data)]
    for start in jpg_start:
        end = raw_data.find(b'\xff\xd9', start)
        if end != -1:
            end += 2
            fname = os.path.join(out_dir, f"img_{count:04}.jpg")
            with open(fname, "wb") as f:
                f.write(raw_data[start:end])

            # Проверка целостности JPG через Pillow
            try:
                img = Image.open(fname)
                img.verify()  # Проверка на повреждение
                img = Image.open(fname)  # Открываем снова после verify
                print(f"[JPG] Валидный: {fname} ({img.size[0]}x{img.size[1]})")
                count += 1
            except Exception as e:
                os.remove(fname)
                print(f"[-] Повреждённый JPG удалён: {fname} ({e})")
    return count

# -------------------------------
#  Extract PNG from raw data
# -------------------------------
def extract_png(raw_data, out_dir, count):
    # PNG signature: \x89PNG\r\n\x1a\n
    png_start = [m.start() for m in re.finditer(b'\x89PNG\r\n\x1a\n', raw_data)]
    for start in png_start:
        # Ищем конец PNG - IEND chunk
        iend_pos = raw_data.find(b'IEND\xaeB`\x82', start)
        if iend_pos != -1:
            end = iend_pos + 8  # IEND chunk + 8 байт
            fname = os.path.join(out_dir, f"img_{count:04}.png")
            with open(fname, "wb") as f:
                f.write(raw_data[start:end])

            # Проверка целостности PNG
            try:
                img = Image.open(fname)
                img.verify()
                img = Image.open(fname)
                print(f"[PNG] Валидный: {fname} ({img.size[0]}x{img.size[1]})")
                count += 1
            except Exception as e:
                os.remove(fname)
                print(f"[-] Повреждённый PNG удалён: {fname} ({e})")
    return count

# -------------------------------
#  Extract BMP from raw data
# -------------------------------
def extract_bmp(raw_data, out_dir, count):
    # BMP signature: 'BM' (42 4D)
    bmp_start = [m.start() for m in re.finditer(b'BM', raw_data)]
    for start in bmp_start:
        if start + 6 > len(raw_data):
            continue
            
        # Читаем размер файла из заголовка BMP (смещение 2)
        try:
            file_size = struct.unpack('<I', raw_data[start+2:start+6])[0]
        except:
            continue
            
        if file_size > 100 * 1024 * 1024:  # Слишком большой BMP (>100MB) - пропускаем
            continue
            
        end = start + file_size
        if end > len(raw_data):
            continue
            
        fname = os.path.join(out_dir, f"img_{count:04}.bmp")
        with open(fname, "wb") as f:
            f.write(raw_data[start:end])

        # Проверка целостности BMP
        try:
            img = Image.open(fname)
            img.verify()
            img = Image.open(fname)
            print(f"[BMP] Валидный: {fname} ({img.size[0]}x{img.size[1]})")
            count += 1
        except Exception as e:
            os.remove(fname)
            print(f"[-] Повреждённый BMP удалён: {fname} ({e})")
    return count

# -------------------------------
#  Extract all image formats from raw data
# -------------------------------
def extract_all_images(raw_data, out_dir, count):
    # Извлекаем все форматы по очереди
    count = extract_jpg(raw_data, out_dir, count, "jpg")
    count = extract_png(raw_data, out_dir, count)
    count = extract_bmp(raw_data, out_dir, count)
    return count

# -------------------------------
#  Search & dump all images recursively
# -------------------------------
def extract_images(root, out_dir):
    print("[*] Поиск изображений (JPG/PNG/BMP)...")
    count = 0
    stats = {"jpg": 0, "png": 0, "bmp": 0}

    for path, dirs, files in os.walk(root):
        for name in files:
            full = os.path.join(path, name)
            try:
                data = open(full, "rb").read()
                
                # Считаем статистику по форматам в этом файле
                jpg_count = len([m.start() for m in re.finditer(b'\xff\xd8', data)])
                png_count = len([m.start() for m in re.finditer(b'\x89PNG\r\n\x1a\n', data)])
                bmp_count = len([m.start() for m in re.finditer(b'BM', data)])
                
                if jpg_count > 0 or png_count > 0 or bmp_count > 0:
                    print(f"[*] Файл {name}: JPG={jpg_count}, PNG={png_count}, BMP={bmp_count}")
                    
                    old_count = count
                    count = extract_all_images(data, out_dir, count)
                    
                    # Обновляем статистику
                    stats["jpg"] += extract_jpg(data, out_dir, 0, "count_only") - old_count
                    stats["png"] += extract_png(data, out_dir, 0) - old_count
                    stats["bmp"] += extract_bmp(data, out_dir, 0) - old_count
                    
            except Exception as e:
                print(f"[-] Ошибка чтения файла {name}: {e}")
                continue

    print(f"\n[✓] Статистика извлечения:")
    print(f"    JPG: {stats['jpg']}")
    print(f"    PNG: {stats['png']}")
    print(f"    BMP: {stats['bmp']}")
    print(f"    Всего изображений: {count}")

# -------------------------------
#  Проверка наличия зависимостей
# -------------------------------
def check_dependencies():
    try:
        # Проверяем Pillow
        from PIL import Image
        print("[✓] Pillow (PIL) установлен")
    except ImportError:
        print("[-] Pillow не установлен. Установите: pip install Pillow")
        sys.exit(1)
    
    # Проверяем binwalk
    try:
        result = run("which binwalk")
        if "binwalk" not in result:
            print("[-] binwalk не найден. Установите: sudo apt-get install binwalk")
            sys.exit(1)
        print("[✓] binwalk установлен")
    except:
        print("[-] Ошибка проверки binwalk")

# -------------------------------
#  MAIN
# -------------------------------
if len(sys.argv) != 3:
    print("Использование: python abl_auto_extract.py abl.elf out_dir")
    print("Поддерживаемые форматы: JPG, PNG, BMP")
    sys.exit(0)

elf = sys.argv[1]
out_dir = sys.argv[2]

os.makedirs(out_dir, exist_ok=True)

print("[*] Анализ:", elf)
print("[*] Проверка зависимостей...")
check_dependencies()

# 1. Find FV
offsets = find_fv(elf)

# 2. Cut FV
fv_files = cut_fv(elf, offsets, out_dir)

all_extract_dirs = []

# 3. Extract with binwalk
for fv in fv_files:
    extract_binwalk(fv)
    extr = get_extracted_dir(fv)
    if extr:
        all_extract_dirs.append(extr)

# 4. Search all images inside all extracted directories
for d in all_extract_dirs:
    extract_images(d, out_dir)

# 5. Удаляем FV после успешного извлечения
for fv in fv_files:
    if os.path.exists(fv):
        os.remove(fv)
        print(f"[✓] FV удалён: {fv}")

print("\n[✓] Полный авто-экстрактор завершил работу!")
print(f"[✓] Все изображения сохранены в: {out_dir}")