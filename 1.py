import os
import sys
import shutil
import subprocess
import time
import itertools
from threading import Thread

DOWNLOADS_DIR = "/sdcard/Download"
WORK_DIR = os.path.expanduser("~/bootanim_tmp")

# Профили платформ
PRESETS = {
    "1": {"name": "MediaTek (MTK)", "fps": 30},
    "2": {"name": "Qualcomm Snapdragon", "fps": 60},
    "3": {"name": "Exynos / Unisoc / Generic", "fps": 30},
    "4": {"name": "Кастомный (FPS 30)", "fps": 30}
}

# Подподменю вендоров и их системных путей
VENDOR_PATHS = {
    "1": {
        "name": "Tecno / Infinix / Itel (HiOS / XOS)",
        "paths": [
            "system/media/bootanimation.zip",
            "system/product/media/bootanimation.zip",
            "system/system_ext/media/bootanimation.zip",
            "system/india/media/bootanimation.zip"
        ]
    },
    "2": {
        "name": "Xiaomi / Redmi / Poco (MIUI / HyperOS)",
        "paths": [
            "system/media/bootanimation.zip",
            "system/product/media/bootanimation.zip"
        ]
    },
    "3": {
        "name": "Realme / OPPO / OnePlus (ColorOS / RealmeUI)",
        "paths": [
            "system/media/bootanimation.zip",
            "system/my_product/media/bootanimation.zip",
            "system/product/media/bootanimation.zip"
        ]
    },
    "4": {
        "name": "Samsung (OneUI - если поддерживается)",
        "paths": [
            "system/media/bootanimation.zip"
        ]
    },
    "5": {
        "name": "Универсальный (AOSP / Pixel / Все пути)",
        "paths": [
            "system/media/bootanimation.zip",
            "system/product/media/bootanimation.zip",
            "system/system_ext/media/bootanimation.zip"
        ]
    }
}

class Loader:
    def __init__(self, desc="Обработка..."):
        self.desc = desc
        self.done = False
        self._thread = None

    def _animate(self):
        for c in itertools.cycle(['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']):
            if self.done:
                break
            print(f"\r\033[1;36m[{c}]\033[0m \033[1m{self.desc}\033[0m", end="", flush=True)
            time.sleep(0.08)
        print(f"\r\033[1;32m[✓]\033[0m \033[1m{self.desc}\033[0m")

    def start(self):
        self.done = False
        self._thread = Thread(target=self._animate)
        self._thread.start()

    def stop(self):
        self.done = True
        if self._thread:
            self._thread.join()

def print_banner():
    os.system("clear")
    banner = """
\033[1;35m  ____              _      _            _             
 |  _ \  ___   ___ | |_   / \   _ __   (_)_ __ ___   
 | |_) |/ _ \ / _ \| __| / _ \ | '_ \  | | '_ ` _ \  
 |  _ <| (_) | (_) | |_ / ___ \| | | | | | | | | | | 
 |_| \_\\___/ \___/ \__/_/   \_\_| |_| |_|_| |_| |_| 
\033[0m\033[1;33m      Magisk Boot Animation Generator v1.5 by \033[0m
    """
    print(banner)

def check_root_and_env():
    loader = Loader("Проверка системных прав и окружения...")
    loader.start()
    
    root_check = subprocess.run(["su", "-c", "id"], capture_output=True, text=True)
    if root_check.returncode != 0:
        loader.stop()
        print("\n\033[1;31m[-] ОШИБКА: Устройство не имеет Root-прав (или отказано в доступе su).\033[0m")
        sys.exit(1)

    missing_pkgs = []
    for pkg in ["ffmpeg", "zip"]:
        if shutil.which(pkg) is None:
            missing_pkgs.append(pkg)

    loader.stop()

    if missing_pkgs:
        print(f"\n\033[1;33m[!] Не хватает пакетов: {', '.join(missing_pkgs)}\033[0m")
        choice = input("\033[1mУстановить автоматически? (y/n): \033[0m").strip().lower()
        if choice == 'y':
            loader = Loader("Установка зависимостей...")
            loader.start()
            subprocess.run(["pkg", "install", "-y"] + missing_pkgs, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            loader.stop()
        else:
            sys.exit(1)

    if not os.path.exists(DOWNLOADS_DIR):
        subprocess.run(["termux-setup-storage"])

def get_screen_resolution(input_file):
    try:
        res = subprocess.run(["su", "-c", "wm size"], capture_output=True, text=True)
        if "Physical size:" in res.stdout:
            size_str = res.stdout.split("Physical size:")[1].strip()
            w, h = map(int, size_str.split("x"))
            print(f"\033[1;32m[+] Определено разрешение экрана устройства: {w}x{h}\033[0m")
            return w, h
    except Exception:
        pass

    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "csv=s=x:p=0",
        input_file
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        w, h = map(int, res.stdout.strip().split('x'))
        default_w, default_h = w, h
    except Exception:
        default_w, default_h = 1080, 2400

    print(f"\n\033[1;33mРазрешение для анимации [по умолчанию {default_w}x{default_h}]:\033[0m")
    print("  \033[1;36m[1]\033[0m Использовать определенное автоматически")
    print("  \033[1;36m[2]\033[0m Ввести ширину и высоту вручную")
    
    choice = input("\033[1mВыберите вариант (1-2) [по умолчанию 1]: \033[0m").strip()
    if choice == "2":
        try:
            w = int(input("\033[1mШирина (например 1080): \033[0m").strip())
            h = int(input("\033[1mВысота (например 2400): \033[0m").strip())
            return w, h
        except ValueError:
            print("\033[1;31m[-] Ошибка ввода! Применены стандартные значения.\033[0m")

    return default_w, default_h

def select_file_interactive():
    print("\n\033[1;34m[>] Выбор файла:\033[0m")
    print("  \033[1;36m[1]\033[0m Открыть галерею (Termux:API)")
    print("  \033[1;36m[2]\033[0m Ввести имя файла из папки Download")
    print("  \033[1;36m[3]\033[0m Ввести полный путь к файлу вручную")
    
    mode = input("\n\033[1mВыберите вариант (1-3) [по умолчанию 1]: \033[0m").strip()
    
    if mode == "2":
        filename = input("\033[1mВведите имя файла (например, video.mp4 или anim.gif): \033[0m").strip()
        full_path = os.path.join(DOWNLOADS_DIR, filename)
        if os.path.exists(full_path):
            return full_path
        else:
            print(f"\033[1;31m[-] Файл {full_path} не найден!\033[0m")
            return None

    elif mode == "3":
        full_path = input("\033[1mВведите полный путь к файлу: \033[0m").strip()
        if os.path.exists(full_path):
            return full_path
        else:
            print("\033[1;31m[-] Файл не найден!\033[0m")
            return None

    try:
        result = subprocess.run(["termux-storage-get"], capture_output=True, text=True, timeout=30)
        file_path = result.stdout.strip()
        if file_path and os.path.exists(file_path):
            return file_path
    except Exception:
        pass
        
    print("\n\033[1;33m[!] Выбор через галерею не сработал. Введите имя файла вручную.\033[0m")
    filename = input("\033[1mИмя файла из Загрузок (Download): \033[0m").strip()
    full_path = os.path.join(DOWNLOADS_DIR, filename)
    if os.path.exists(full_path):
        return full_path
    return None

def clean_work_dir():
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

def process_media(input_file, fps, width, height):
    loader = Loader("Извлечение и нарезка кадров (FFmpeg)...")
    loader.start()
    
    part0_dir = os.path.join(WORK_DIR, "bootanimation", "part0")
    os.makedirs(part0_dir, exist_ok=True)
    out_pattern = os.path.join(part0_dir, "%05d.png")
    
    cmd = [
        "ffmpeg", "-y", "-i", input_file,
        "-vf", f"fps={fps},scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
        out_pattern
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    loader.stop()

def create_desc_txt(width, height, fps):
    desc_path = os.path.join(WORK_DIR, "bootanimation", "desc.txt")
    content = f"{width} {height} {fps}\np 0 0 part0\n"
    with open(desc_path, "w", newline="\n") as f:
        f.write(content)

def build_bootanimation_zip():
    loader = Loader("Упаковка bootanimation.zip (без сжатия)...")
    loader.start()
    
    bootanim_dir = os.path.join(WORK_DIR, "bootanimation")
    zip_path = os.path.join(WORK_DIR, "bootanimation.zip")
    
    cmd = ["zip", "-r", "-0", zip_path, "desc.txt", "part0"]
    subprocess.run(cmd, cwd=bootanim_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    loader.stop()
    return zip_path

def build_magisk_module(bootanim_zip, vendor_info):
    loader = Loader("Компиляция модуля Magisk...")
    loader.start()
    
    module_dir = os.path.join(WORK_DIR, "module")
    
    # Копирование под все пути выбранного вендора
    for target_rel_path in vendor_info["paths"]:
        full_target_path = os.path.join(module_dir, target_rel_path)
        os.makedirs(os.path.dirname(full_target_path), exist_ok=True)
        shutil.copy(bootanim_zip, full_target_path)
    
    prop_content = (
        "id=custom_bootanimation\n"
        "name=Custom Boot Animation\n"
        "version=v1.5\n"
        "versionCode=2\n"
        "author=t.me/Rus_Pon\n"
        f"description=Кастомная бут-анимация для {vendor_info['name']}.\n"
    )
    with open(os.path.join(module_dir, "module.prop"), "w", newline="\n") as f:
        f.write(prop_content)
        
    with open(os.path.join(module_dir, "service.sh"), "w", newline="\n") as f:
        f.write("#!/system/bin/sh\n")

    # Генерация подробного customize.sh
    customize_content = """#!/sbin/sh

ui_print "--------------------------------------"
ui_print "[>] BootAnim Generator v1.5"
ui_print "[>] Проверка окружения и файлов..."

# 1. Проверка переменной окружения
if [ -z "$MODPATH" ]; then
    ui_print "[!] ОШИБКА: Переменная MODPATH не задана."
    ui_print "[!] Причина: Запуск вне среды Magisk/KSU/APatch."
    abort "[-] Статус: Сбой установки [ERR_NO_MODPATH]"
fi

# 2. Проверка первого целевого файла
FIRST_PATH="$(head -n 1 << 'EOF'
"
"""
    # Динамически прописываем главный путь для проверки
    primary_path = vendor_info["paths"][0]
    customize_content = f"""#!/sbin/sh

ui_print "--------------------------------------"
ui_print "[>] BootAnim Generator v1.5"
ui_print "[>] Проверка структуры модуля..."

if [ -z "$MODPATH" ]; then
    ui_print "[!] ОШИБКА: Запуск вне менеджмента Root-модулей."
    abort "[-] Статус: Сбой [ERR_NO_MODPATH]"
fi

TARGET_FILE="$MODPATH/{primary_path}"

if [ ! -f "$TARGET_FILE" ]; then
    ui_print "[!] ОШИБКА: Не найден целевой bootanimation.zip!"
    ui_print "[!] Ожидался путь: {primary_path}"
    ui_print "[!] Причина: Сбой при упаковке модуля."
    abort "[-] Статус: Сбой установки [ERR_MISSING_ANIMATION]"
fi

FILE_SIZE=$(stat -c%s "$TARGET_FILE" 2>/dev/null || echo 0)
if [ "$FILE_SIZE" -lt 1000 ]; then
    ui_print "[!] ОШИБКА: Файл анимации поврежден или пуст."
    ui_print "[!] Размер файла: $FILE_SIZE байт."
    abort "[-] Статус: Сбой установки [ERR_EMPTY_FILE]"
fi

ui_print "[>] Настройка прав доступа (0644)..."
"""
    for p in vendor_info["paths"]:
        customize_content += f'if [ -f "$MODPATH/{p}" ]; then set_perm "$MODPATH/{p}" 0 0 0644; fi\n'

    customize_content += """
ui_print "[+] УСПЕШНО: Бут-анимация успешно применена!"
ui_print "[!] Перезагрузите устройство."
ui_print "--------------------------------------"
"""

    with open(os.path.join(module_dir, "customize.sh"), "w", newline="\n") as f:
        f.write(customize_content)

    output_zip = os.path.join(DOWNLOADS_DIR, "BootAnimation_Magisk_Module.zip")
    if os.path.exists(output_zip):
        os.remove(output_zip)
        
    cmd = ["zip", "-r", output_zip, "."]
    subprocess.run(cmd, cwd=module_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    loader.stop()
    return output_zip

def main():
    print_banner()
    check_root_and_env()
    clean_work_dir()
    
    input_file = select_file_interactive()
    if not input_file:
        print("\n\033[1;31m[-] Ошибка: Файл не найден или не выбран.\033[0m")
        sys.exit(1)
        
    print(f"\n\033[1;32m[+] Исходный файл:\033[0m {os.path.basename(input_file)}")
    
    w, h = get_screen_resolution(input_file)
    
    print("\n\033[1;33m[1] Выберите платформу / чипсет устройства:\033[0m")
    for key, data in PRESETS.items():
        print(f"  \033[1;36m[{key}]\033[0m {data['name']} (FPS: {data['fps']})")
        
    choice_preset = input("\n\033[1mВведите цифру (1-4) [по умолчанию 1]: \033[0m").strip()
    preset = PRESETS.get(choice_preset, PRESETS["1"])
    
    print("\n\033[1;33m[2] Выберите производителя / оболочку телефона:\033[0m")
    for key, data in VENDOR_PATHS.items():
        print(f"  \033[1;36m[{key}]\033[0m {data['name']}")
        
    choice_vendor = input("\n\033[1mВведите цифру (1-5) [по умолчанию 1]: \033[0m").strip()
    vendor = VENDOR_PATHS.get(choice_vendor, VENDOR_PATHS["1"])

    print(f"\n\033[1;35m[*] Применен профиль: {preset['name']} | {vendor['name']} ({w}x{h})\033[0m")
    
    process_media(input_file, preset["fps"], w, h)
    create_desc_txt(w, h, preset["fps"])
    
    bootanim_zip = build_bootanimation_zip()
    final_module = build_magisk_module(bootanim_zip, vendor)
    
    clean_work_dir()
    
    print("\n" + "="*55)
    print(f"\033[1;32m[УСПЕХ] Модуль «Custom Boot Animation» скомпилирован!\033[0m")
    print(f"\033[1;37mПуть к файлу:\033[0m \033[1;34m{final_module}\033[0m")
    print("="*55)
    print("\033[1;33m  ★ Автор: \033[1;36mVexx \033[1;30m(\033[1;34mt.me/Rus_Pon\033[1;30m)\033[0m")
    print("="*55 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\033[1;31m[-] Завершено пользователем.\033[0m")
        clean_work_dir()
        sys.exit(0)

# ==========================================
#  bootanim-generator
#  Created by: Vexx (t.me/Rus_Pon)
#  GitHub: https://github.com/iliaruskiy
# ==========================================
d
