import os
import shutil
import zipfile
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk

def main():
    CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
    PARAM_ZIP = os.path.join(CURRENT_DIR, "param.zip")
    TEMP_PARAM_DIR = tempfile.mkdtemp(prefix="param_")

    # Распаковка param.zip
    if os.path.exists(PARAM_ZIP):
        with zipfile.ZipFile(PARAM_ZIP, 'r') as zip_ref:
            zip_ref.extractall(TEMP_PARAM_DIR)

    root = tk.Tk()
    root.title("Samsung Electronics Recovery")
    root.configure(bg="black")

    # --- Центрируем окно ---
    window_width = 500
    window_height = 300
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    x = (screen_width // 2) - (window_width // 2)
    y = (screen_height // 2) - (window_height // 2)
    root.geometry(f"{window_width}x{window_height}+{x}+{y}")
    root.resizable(False, False)

    # === Иконка в верхнем левом углу экрана ===
    icon_path = os.path.join(TEMP_PARAM_DIR, "icon_rec.jpg")
    if os.path.exists(icon_path):
        img = Image.open(icon_path)
        img = img.resize((150, 150))
        img_tk = ImageTk.PhotoImage(img)

        top_icon = tk.Toplevel()
        top_icon.overrideredirect(True)
        top_icon.attributes("-topmost", True)
        top_icon.attributes("-alpha", 0.0)
        top_icon.geometry("150x150+0+0")
        top_icon.config(bg="black")

        label_icon = tk.Label(top_icon, image=img_tk, bg="black", borderwidth=0, highlightthickness=0)
        label_icon.image = img_tk
        label_icon.pack()

        # Плавное появление
        def fade_in(alpha=0.0):
            alpha += 0.05
            if alpha <= 1.0:
                top_icon.attributes("-alpha", alpha)
                root.after(40, fade_in, alpha)
            else:
                top_icon.attributes("-alpha", 1.0)
        fade_in()

    # === Основное окно Recovery ===
    title_label = tk.Label(root, text="Recovery Mode", font=("Arial", 16, "bold"), fg="white", bg="black")
    title_label.pack(pady=20)

    def check_updates():
        updates_dir = os.path.join(CURRENT_DIR, "updates")
        os.makedirs(updates_dir, exist_ok=True)

        update_zip = os.path.join(updates_dir, "update.zip")
        if os.path.exists(update_zip):
            if validate_update(update_zip):
                install_update(update_zip)
            else:
                messagebox.showerror("Ошибка", "update.zip повреждён или некорректен.")
        else:
            messagebox.showinfo("Информация", "Файл update.zip не найден. Выберите вручную.")
            choose_update()

    def choose_update():
        file_path = filedialog.askopenfilename(title="Выберите пакет обновления", filetypes=[("ZIP файлы", "*.zip")])
        if file_path:
            if validate_update(file_path):
                install_update(file_path)
            else:
                messagebox.showerror("Ошибка", "Некорректный пакет обновления.")

    def validate_update(zip_path):
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            files = zip_ref.namelist()
            return any(name in files for name in ["ui.py", "multiext.py", "installer.py"])

    def install_update(zip_path):
        progress_path = os.path.join(TEMP_PARAM_DIR, "Progress_bar.jpg")
        if os.path.exists(progress_path):
            img = Image.open(progress_path)
            img = img.resize((400, 80))
            img_tk = ImageTk.PhotoImage(img)

            progress_win = tk.Toplevel(root)
            progress_win.overrideredirect(True)

            # Центрируем progress окно
            pw = 400
            ph = 80
            px = (screen_width // 2) - (pw // 2)
            py = (screen_height // 2) - (ph // 2)
            progress_win.geometry(f"{pw}x{ph}+{px}+{py}")

            progress_label = tk.Label(progress_win, image=img_tk, bg="black")
            progress_label.image = img_tk
            progress_label.pack()

        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            for file in zip_ref.namelist():
                target_path = os.path.join(CURRENT_DIR, file)
                if os.path.exists(target_path):
                    os.rename(target_path, target_path + ".backup.py")
                zip_ref.extract(file, CURRENT_DIR)

        messagebox.showinfo("Готово", "Обновление успешно установлено!")

    def exit_recovery():
        root.destroy()

    btn_check = tk.Button(root, text="Проверить обновления", command=check_updates, width=30)
    btn_check.pack(pady=10)

    btn_choose = tk.Button(root, text="Выбрать файл обновления", command=choose_update, width=30)
    btn_choose.pack(pady=10)

    btn_exit = tk.Button(root, text="Выход", command=exit_recovery, width=30)
    btn_exit.pack(pady=10)

    root.mainloop()


if __name__ == "__main__":
    main()