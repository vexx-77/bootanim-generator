import os
import sys
import shutil
import subprocess
import time
import itertools
import logging
import importlib.metadata
from threading import Thread

# Попытка импорта tqdm для прогресс-бара
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

DOWNLOADS_DIR = "/sdcard/Download"
WORK_DIR = os.path.expanduser("~/bootanim_tmp")

# Настройка стилизованного логирования
class ANSIColorFormatter(logging.Formatter):
    COLORS = {
        logging.DEBUG: "\033[1;36m",    # Cyan
        logging.INFO: "\033[1;32m",     # Green
        logging.WARNING: "\033[1;33m",  # Yellow
        logging.ERROR: "\033[1;31m",    # Red
        logging.CRITICAL: "\033[1;41m" # Red Background
    }
    RESET = "\033[0m"

    def format(self, record):
        color = self.COLORS.get(record.levelno, self.RESET)
        prefix = {
            logging.INFO: "[+]",
            logging.WARNING: "[!]",
            logging.ERROR: "[-]",
            logging.DEBUG: "[*]"
        }.get(record.levelno, "[*]")
        
        message = super().format(record)
        return f"{color}{prefix} {message}{self.RESET}"

handler = logging.StreamHandler()
handler.setFormatter(ANSIColorFormatter("%(message)s"))
logger = logging.getLogger("BootAnim")
logger.setLevel(logging.INFO)
logger.addHandler(handler)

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
\033[0m\033[1;33m      Magisk Boot Animation Generator v1.6 by \033[0m
    """
    print(banner)

def check_dependencies_and_updates():
    """Проверка и обновление бинарных и Python зависимостей."""
    print("\n\033[1;34m[>] Диагностика и проверка зависимостей:\033[0m")
    
    bin_pkgs = ["ffmpeg", "zip"]
    missing_bin = [pkg for pkg in bin_pkgs if shutil.which(pkg) is None]
    
    python_pkgs = ["tqdm"]
    missing_py = []
    
    for pkg in python_pkgs:
        try:
            importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            missing_py.append(pkg)

    if not missing_bin and not missing_py:
        logger.info("Все необходимые зависимости и пакеты уже установлены!")
        return

    if missing_bin:
        logger.warning(f"Отсутствуют системные пакеты: {', '.join(missing_bin)}")
    if missing_py:
        logger.warning(f"Отсутствуют Python библиотеки: {', '.join(missing_py)}")

    choice = input("\033[1mУстановить / Обновить отсутствующие компоненты? (y/n): \033[0m").strip().lower()
    if choice == 'y':
        if missing_bin:
            loader = Loader("Установка системных пакетов via pkg...")
            loader.start()
            try:
                subprocess.run(["pkg", "install", "-y"] + missing_bin, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception as e:
                logger.error(f"Не удалось установить системные пакеты: {e}")
            loader.stop()

        if missing_py:
            loader = Loader("Установка Python пакетов via pip...")
            loader.start()
            try:
                subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade"] + missing_py, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                logger.info("Python библиотеки успешно обновлены. Перезапустите скрипт при необходимости.")
            except Exception as e:
                logger.error(f"Не удалось установить Python библиотеки: {e}")
            loader.stop()
    else:
        logger.warning("Пропуск установки зависимостей. Некоторые функции могут быть недоступны.")

def check_root_and_env():
    loader = Loader("Проверка системных прав и окружения...")
    loader.start()
    
    try:
        root_check = subprocess.run(["su", "-c", "id"], capture_output=True, text=True, timeout=10)
        if root_check.returncode != 0:
            loader.stop()
            logger.error("Устройство не имеет Root-прав (или отказано в доступе su).")
            sys.exit(1)
    except Exception as e:
        loader.stop()
        logger.error(f"Ошибка проверки Root-прав: {e}")
        sys.exit(1)

    missing_pkgs = [pkg for pkg in ["ffmpeg", "zip"] if shutil.which(pkg) is None]
    loader.stop()

    if missing_pkgs:
        logger.warning(f"Не хватает пакетов: {', '.join(missing_pkgs)}")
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
        res = subprocess.run(["su", "-c", "wm size"], capture_output=True, text=True, timeout=5)
        if "Physical size:" in res.stdout:
            size_str = res.stdout.split("Physical size:")[1].strip()
            w, h = map(int, size_str.split("x"))
            logger.info(f"Определено разрешение экрана устройства: {w}x{h}")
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
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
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
            logger.error("Ошибка ввода! Применены стандартные значения.")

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
            logger.error(f"Файл {full_path} не найден!")
            return None

    elif mode == "3":
        full_path = input("\033[1mВведите полный путь к файлу: \033[0m").strip()
        if os.path.exists(full_path):
            return full_path
        else:
            logger.error("Файл не найден!")
            return None

    try:
        result = subprocess.run(["termux-storage-get"], capture_output=True, text=True, timeout=30)
        file_path = result.stdout.strip()
        if file_path and os.path.exists(file_path):
            return file_path
    except Exception:
        pass
        
    logger.warning("Выбор через галерею не сработал. Введите имя файла вручную.")
    filename = input("\033[1mИмя файла из Загрузок (Download): \033[0m").strip()
    full_path = os.path.join(DOWNLOADS_DIR, filename)
    if os.path.exists(full_path):
        return full_path
    return None

def clean_work_dir():
    try:
        if os.path.exists(WORK_DIR):
            shutil.rmtree(WORK_DIR)
        os.makedirs(WORK_DIR, exist_ok=True)
    except Exception as e:
        logger.error(f"Не удалось очистить рабочую директорию: {e}")

def process_media(input_file, fps, width, height):
    part0_dir = os.path.join(WORK_DIR, "bootanimation", "part0")
    os.makedirs(part0_dir, exist_ok=True)
    out_pattern = os.path.join(part0_dir, "%05d.png")
    
    cmd = [
        "ffmpeg", "-y", "-i", input_file,
        "-vf", f"fps={fps},scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
        out_pattern
    ]
    
    if HAS_TQDM:
        logger.info("Извлечение и нарезка кадров (FFmpeg)...")
        try:
            process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            pbar = tqdm(desc="Генерация кадров", unit="frame", bar_format="{l_bar}\033[1;36m{bar}\033[0m| {n_fmt} [{elapsed}]")
            while process.poll() is None:
                count = len(os.listdir(part0_dir))
                pbar.n = count
                pbar.refresh()
                time.sleep(0.1)
            pbar.n = len(os.listdir(part0_dir))
            pbar.refresh()
            pbar.close()
        except Exception as e:
            logger.error(f"Сбой при исполнении FFmpeg: {e}")
    else:
        loader = Loader("Извлечение и нарезка кадров (FFmpeg)...")
        loader.start()
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            logger.error(f"Сбой FFmpeg: {e}")
        loader.stop()

def create_desc_txt(width, height, fps):
    try:
        desc_path = os.path.join(WORK_DIR, "bootanimation", "desc.txt")
        content = f"{width} {height} {fps}\np 0 0 part0\n"
        with open(desc_path, "w", newline="\n") as f:
            f.write(content)
    except IOError as e:
        logger.error(f"Ошибка записи desc.txt: {e}")

def build_bootanimation_zip():
    loader = Loader("Упаковка bootanimation.zip (без сжатия)...")
    loader.start()
    
    bootanim_dir = os.path.join(WORK_DIR, "bootanimation")
    zip_path = os.path.join(WORK_DIR, "bootanimation.zip")
    
    cmd = ["zip", "-r", "-0", zip_path, "desc.txt", "part0"]
    try:
        subprocess.run(cmd, cwd=bootanim_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        logger.error(f"Ошибка упаковывания bootanimation.zip: {e}")
    
    loader.stop()
    return zip_path

def build_magisk_module(bootanim_zip, vendor_info):
    loader = Loader("Компиляция модуля Magisk...")
    loader.start()
    
    module_dir = os.path.join(WORK_DIR, "module")
    
    try:
        for target_rel_path in vendor_info["paths"]:
            full_target_path = os.path.join(module_dir, target_rel_path)
            os.makedirs(os.path.dirname(full_target_path), exist_ok=True)
            shutil.copy(bootanim_zip, full_target_path)
        
        prop_content = (
            "id=custom_bootanimation\n"
            "name=Custom Boot Animation\n"
            "version=v1.6\n"
            "versionCode=2\n"
            "author=t.me/Rus_Pon\n"
            f"description=Кастомная бут-анимация для {vendor_info['name']}.\n"
        )
        with open(os.path.join(module_dir, "module.prop"), "w", newline="\n") as f:
            f.write(prop_content)
            
        with open(os.path.join(module_dir, "service.sh"), "w", newline="\n") as f:
            f.write("#!/system/bin/sh\n")

        primary_path = vendor_info["paths"][0]
        customize_content = f"""#!/sbin/sh

ui_print "--------------------------------------"
ui_print "[>] BootAnim Generator v1.6"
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
    except Exception as e:
        loader.stop()
        logger.error(f"Сбой при сборке модуля Magisk: {e}")
        return None

def main():
    print_banner()
    
    print("\033[1;33m[0] Главное меню / Выбор действия:\033[0m")
    print("  \033[1;36m[1]\033[0m Создать модуль бут-анимации")
    print("  \033[1;36m[2]\033[0m Проверить и обновить зависимости (FFmpeg, tqdm, Zip)")
    
    main_choice = input("\n\033[1mВыберите действие (1-2) [по умолчанию 1]: \033[0m").strip()
    
    if main_choice == "2":
        check_dependencies_and_updates()
        input("\n\033[1mНажмите Enter, чтобы продолжить к созданию анимации...\033[0m")
        print_banner()

    check_root_and_env()
    clean_work_dir()
    
    input_file = select_file_interactive()
    if not input_file:
        logger.error("Файл не найден или не выбран.")
        sys.exit(1)
        
    logger.info(f"Исходный файл: {os.path.basename(input_file)}")
    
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
    
    if final_module:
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
        logger.warning("Завершено пользователем.")
        clean_work_dir()
        sys.exit(0)

# ==========================================
#  bootanim-generator
#  Created by: Vexx (t.me/Rus_Pon)
#  GitHub: https://github.com/iliaruskiy
# ==========================================
