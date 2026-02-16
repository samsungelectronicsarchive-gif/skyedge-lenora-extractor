#!/usr/bin/env python3
# SkyEdge Firmware Analyzer
# Copyright © SkyEdge KZ 2026

import os
import sys
import shutil
import subprocess

# ---------------- UI ----------------

def clear():
    os.system("clear")

BANNER = """
SkyEdge Firmware Analyzer
Copyright © SkyEdge KZ 2026
------------------------------------
"""

def die(msg):
    print(f"[-] {msg}")
    sys.exit(1)

def run(cmd):
    return subprocess.run(cmd, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True)

def need(cmd):
    if shutil.which(cmd) is None:
        die(f"Не найден инструмент: {cmd}")

# ---------------- Detect ----------------

def is_sparse(img):
    with open(img, "rb") as f:
        return f.read(4) == b"\x3A\xFF\x26\xED"

def is_payload(img):
    return os.path.basename(img) == "payload.bin"

def detect_fs(img):
    out = run(["file", img]).stdout.lower()
    if "ext4" in out:
        return "ext4"
    if "erofs" in out:
        return "erofs"
    if "super" in out:
        return "super"
    return "unknown"

# ---------------- build.prop ----------------

def scan_build_prop(root):
    for r, _, files in os.walk(root):
        if "build.prop" in files:
            props = {}
            with open(os.path.join(r, "build.prop"), errors="ignore") as f:
                for line in f:
                    if "=" in line:
                        k, v = line.strip().split("=", 1)
                        props[k] = v
            return props
    return None

# ---------------- Extractors ----------------

def extract_ext4(img, out):
    os.makedirs(out, exist_ok=True)
    run(["debugfs", "-R", f"rdump / {out}", img])

def extract_erofs(img, out):
    os.makedirs(out, exist_ok=True)
    run(["dump.erofs", "-x", img, out])

def extract_super(img, out):
    os.makedirs(out, exist_ok=True)
    print("[*] Распаковка super.img ...")
    run(["lpunpack", img, out])

def extract_payload(payload, out):
    os.makedirs(out, exist_ok=True)
    print(f"[*] Распаковка payload.bin в: {out}")
    need("payload-dumper-go")

    r = run(["payload-dumper-go", "-o", out, payload])
    if r.returncode != 0:
        print(r.stderr)
        die("Ошибка распаковки payload.bin")

# ---------------- Main ----------------

def main():
    clear()
    print(BANNER)

    if len(sys.argv) < 3:
        die("Пример: python main.py <прошивка.img | payload.bin> <папка_вывода>")

    image = os.path.abspath(sys.argv[1])
    output = os.path.abspath(sys.argv[2])

    if not os.path.isfile(image):
        die("Файл не найден")

    os.makedirs(output, exist_ok=True)

    # tools check
    for t in ("file", "simg2img", "debugfs", "dump.erofs", "lpunpack"):
        need(t)

    # ---------- PAYLOAD ----------
    if is_payload(image):
        payload_dir = os.path.join(output, "payload_parts")
        extract_payload(image, payload_dir)

        print("\n[✓] Payload полностью распакован:")
        for f in sorted(os.listdir(payload_dir)):
            print("   ", f)

        # Дальше работаем со всеми найденными img
        images = [os.path.join(payload_dir, f) for f in os.listdir(payload_dir) if f.endswith(".img")]

    else:
        images = [image]

    # ---------- PROCESS EACH IMAGE ----------
    extracted_root = os.path.join(output, "extracted_partitions")
    os.makedirs(extracted_root, exist_ok=True)

    for img in images:
        name = os.path.basename(img).replace(".img","")
        print(f"\n[*] Обработка: {name}.img")

        cur_img = img

        # sparse
        if is_sparse(cur_img):
            print("[*] Обнаружен sparse → конвертация")
            raw = cur_img + ".raw"
            run(["simg2img", cur_img, raw])
            cur_img = raw

        fs = detect_fs(cur_img)

        # super
        if fs == "super":
            super_out = os.path.join(extracted_root, "super_unpack")
            extract_super(cur_img, super_out)

            # добавляем найденные разделы
            for f in os.listdir(super_out):
                if f.endswith(".img"):
                    images.append(os.path.join(super_out, f))
            continue

        if fs not in ("ext4", "erofs"):
            print(f"[!] Пропуск {name}.img (неподдерживаемый формат)")
            continue

        print(f"[+] Файловая система: {fs}")

        part_out = os.path.join(extracted_root, name)
        os.makedirs(part_out, exist_ok=True)

        if fs == "ext4":
            extract_ext4(cur_img, part_out)
        else:
            extract_erofs(cur_img, part_out)

        print(f"[✓] Извлечён раздел: {name}")

        # --- попытка найти build.prop ---
        props = scan_build_prop(part_out)
        if props:
            print("    Найден build.prop:")
            for k in ["ro.product.brand","ro.product.model","ro.build.version.release"]:
                if k in props:
                    print(f"      {k}: {props[k]}")

    print("\n====================================")
    print("[✓] Готово! Все файлы находятся в:")
    print(extracted_root)
    print("====================================")

if __name__ == "__main__":
    main()