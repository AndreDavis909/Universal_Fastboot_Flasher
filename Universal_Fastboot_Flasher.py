#!/usr/bin/env python3  # Запуск скрипта через системный интерпретатор Python 3
"""
Universal Fastboot Flasher (Windows / Linux / macOS)
Кроссплатформенная графическая утилита для прошивки устройств Xiaomi / Redmi / POCO
в режиме Fastboot по штатным .bat и .sh сценариям.
"""  # Докстрока модуля с кратким описанием утилиты

from __future__ import annotations  # Отложенная оценка аннотаций типов (совместимость со старыми Python)

import os  # Работа с путями и разделителями ОС
import re  # Регулярные выражения для парсинга скриптов и вывода fastboot
import shlex  # Корректный разбор аргументов команд в стиле shell
import stat  # Права доступа файлов (для chmod +x на Linux/macOS)
import shutil  # Поиск бинарников в PATH (shutil.which)
import time  # Паузы и ожидания перезагрузки устройства
import platform  # Определение текущей ОС (Windows / Linux / Darwin)
import subprocess  # Запуск внешних процессов (fastboot, adb, xattr, codesign)
import threading  # Фоновые потоки для GUI и потокового чтения вывода
from datetime import datetime  # Метки времени для имён логов и записей
from pathlib import Path  # Объектно-ориентированная работа с путями
import tkinter as tk  # Базовый модуль графического интерфейса Tkinter
from tkinter import ttk, filedialog, messagebox  # Виджеты, диалоги файлов и сообщений

TEXTS = {  # Словарь локализаций интерфейса (ru / en / zh)
    "ru": {  # Русская локализация
        "app_title": "Universal Fastboot Flasher (Windows / Linux / macOS)",  # Заголовок главного окна
        "status_not_checked": "Статус устройства: не проверено",  # Начальный статус устройства
        "status_checking": "Статус устройства: проверка...",  # Статус во время опроса
        "status_not_found": "Статус устройства: Не найдено в Fastboot",  # Устройство не найдено
        "status_no_fb": "Статус устройства: fastboot не найден",  # Нет бинарника fastboot
        "status_line": "Статус: {serial} | product={product} | anti={anti}",  # Краткая строка статуса
        "status_line_bl": "Статус: {serial} | product={product} | anti={anti} | bl={bl}",  # Статус с загрузчиком
        "btn_check": "Проверить устройство",  # Кнопка проверки устройства
        "btn_flash": "Прошить",  # Кнопка запуска прошивки
        "btn_clear_logs": "Очистить логи",  # Кнопка очистки папки логов
        "rom_frame": "Папка прошивки (должна содержать подпапку images/)",  # Заголовок блока папки ROM
        "btn_browse_folder": "Выбрать папку...",  # Кнопка выбора папки ROM
        "script_frame": "Сценарий прошивки и проверка модели",  # Заголовок блока скрипта
        "lbl_script": "Скрипт (.bat / .sh):",  # Подпись комбобокса скриптов
        "btn_browse_bat": "Выбрать скрипт...",  # Кнопка ручного выбора скрипта
        "prod_none": "Кодовое имя из скрипта: не определено",  # Кодовое имя ещё не задано
        "prod_no_bats": "Кодовое имя из скрипта: не найдено (.bat и .sh отсутствуют)",  # Нет скриптов
        "prod_found": "Кодовое имя из {bat}: {prod}",  # Найденное кодовое имя
        "prod_missing": "Кодовое имя из {bat}: не найдено в файле",  # Кодовое имя не найдено
        "opts_frame": "Проверки перед прошивкой",  # Заголовок блока опций
        "chk_anti": "Проверять antirollback",  # Чекбокс проверки antirollback
        "prog_idle": "Ожидание действия",  # Текст прогресса в покое
        "prog_prep": "Подготовка к прошивке...",  # Подготовка к прошивке
        "prog_no_dev": "Ошибка: устройство не найдено",  # Ошибка отсутствия устройства
        "prog_mismatch": "Ошибка: кодовые имена не совпадают",  # Ошибка несовпадения модели
        "prog_anti_err": "Ошибка: понижение antirollback заблокировано",  # Блокировка antirollback
        "prog_anti_cancel": "Отменено: предупреждение antirollback",  # Отмена после предупреждения
        "prog_empty_cmds": "Ошибка: пустой список команд",  # Пустой список команд fastboot
        "prog_missing_img": "Ошибка: нет файла {name}",  # Отсутствует образ
        "prog_step_err": "Ошибка на шаге [{idx}/{total}]: {label}",  # Ошибка на конкретном шаге
        "prog_step_run": "[{idx}/{total}] {label} ...",  # Выполнение шага
        "prog_done": "Прошивка завершена (100%)",  # Успешное завершение
        "log_frame": "Журнал Fastboot",  # Заголовок блока логов
        "log_file_created": "[INFO] Файл журнала: {path}",  # Путь к лог-файлу сессии
        "log_using_fb": "[INFO] Используется fastboot: {path}",  # Выбранный fastboot
        "log_no_fb": "[ОШИБКА] Бинарник fastboot не найден! Проверьте bin/windows/fastboot.exe, bin/linux/fastboot или bin/darwin/fastboot.",  # Нет fastboot
        "log_sel_dir": "[INFO] Выбрана папка прошивки: {path}",  # Выбранная папка ROM
        "log_no_bats": "[ВНИМАНИЕ] В папке прошивки не найдено .bat и .sh файлов.",  # Нет скриптов в папке
        "log_prod_detected": "[INFO] Из {bat} определено кодовое имя: {prod}",  # Лог найденного codename
        "log_prod_missing": "[ВНИМАНИЕ] В {bat} не найдено кодовое имя product.",  # Лог отсутствия codename
        "log_no_dev": "[ОШИБКА] Устройство в режиме fastboot не найдено.",  # Лог отсутствия устройства
        "log_dev_info": "[INFO] Устройство: {serial} | product: {product} | anti: {anti}",  # Инфо об устройстве
        "log_dev_info_bl": "[INFO] Устройство: {serial} | product: {product} | anti: {anti} | bootloader: {bl} ({bl_raw})",  # Инфо + BL
        "log_bl_locked_warn": "[ВНИМАНИЕ] Загрузчик устройства заблокирован ({bl}) — прошивка разделов через fastboot flash может быть отклонена!",  # Предупреждение о BL
        "log_prod_no_bat": "[ВНИМАНИЕ] Не удалось определить ожидаемое кодовое имя из скрипта прошивки.",  # Нет codename в скрипте
        "log_prod_mismatch": "[ОШИБКА] Кодовые имена не совпадают! Устройство: '{dev}', прошивка ({bat}): '{exp}'.",  # Несовпадение codename
        "log_prod_ok": "[OK] Кодовое имя совпадает ('{exp}').",  # Совпадение codename
        "log_anti_warn": "[ВНИМАНИЕ] Antirollback на устройстве ({dev}) выше версии в пакете ({pkg}, источник: {src})!",  # Предупреждение anti
        "log_anti_ok": "[OK] Проверка antirollback пройдена (устройство: {dev}, пакет: {pkg}, источник: {src}).",  # Успех anti
        "log_start": "[START] Скрипт: {bat} | Папка: {rom}",  # Старт прошивки
        "log_flash_cancel_mismatch": "[ОШИБКА] Кодовые имена не совпадают: устройство='{dev}', прошивка='{exp}'. Прошивка отменена.",  # Отмена по модели
        "log_flash_anti_err": "[ОШИБКА] Понижение antirollback заблокировано: устройство ({dev}) > пакет ({pkg}, источник: {src}).",  # Блок anti
        "log_flash_anti_cancel": "[ОТМЕНА] Пользователь отменил прошивку после предупреждения antirollback (устройство: {dev}, пакет: {pkg}, источник: {src}).",  # Отмена anti
        "log_flash_anti_override": "[ВНИМАНИЕ] Проверка antirollback была отключена; пользователь подтвердил продолжение прошивки (устройство: {dev}, пакет: {pkg}, источник: {src}).",  # Обход anti
        "log_empty_cmds": "[ОШИБКА] Не удалось извлечь команды fastboot из выбранного скрипта.",  # Нет команд
        "log_missing_img": "[ОШИБКА] Отсутствует обязательный файл образа: {path}",  # Нет обязательного образа
        "log_skip_opt": "[ПРОПУСК] Необязательный файл не найден, шаг пропущен: {name}",  # Пропуск опционального образа
        "log_skip_reboot_after_lock": "[INFO] Устройство уже перезагрузилось после блокировки загрузчика; шаг 'fastboot reboot' пропущен.",  # Пропуск reboot после lock
        "log_step_cmd": "[{idx}/{total}] {label}: fastboot {args}",  # Команда шага
        "log_step_fail": "[ОШИБКА] Команда завершилась с кодом {code} на шаге: {label}",  # Ошибка кода возврата
        "log_done": "[УСПЕХ] Прошивка полностью завершена!",  # Успех
        "log_no_logs_dir": "[INFO] Папка логов отсутствует, удалять нечего.",  # Нет папки logs
        "log_logs_cleared": "[OK] Удалено файлов логов: {count}.",  # Итог очистки логов
        "log_log_del_err": "[ВНИМАНИЕ] Не удалось удалить {name}: {err}",  # Ошибка удаления лога
        "dlg_err_title": "Ошибка",  # Заголовок диалога ошибки
        "dlg_no_fb": "Утилита fastboot не найдена.",  # Диалог отсутствия fastboot
        "dlg_no_images": "Не найдена папка с образами:\n{path}",  # Диалог отсутствия images/
        "dlg_no_bat": "Выберите корректный .bat или .sh скрипт прошивки.",  # Диалог отсутствия скрипта
        "dlg_model_err_title": "Ошибка проверки модели",  # Заголовок ошибки модели
        "dlg_no_prod_in_bat": "В файле {bat} не указано кодовое имя устройства (product).\nПрошивка заблокирована в целях безопасности.",  # Нет product в скрипте
        "dlg_anti_block_title": "Блокировка Antirollback",  # Заголовок блокировки anti
        "dlg_anti_block_body": "Прошивка заблокирована из-за понижения версии antirollback!\n\n• На устройстве: {dev}\n• В пакете прошивки ({src}): {pkg}\n\nПрошивка более старого antirollback способна привести к кирпичу.\nЧтобы продолжить на свой страх и риск, снимите галочку «Проверять antirollback».",  # Текст блокировки anti
        "dlg_anti_warn_title": "Предупреждение Antirollback",  # Заголовок предупреждения anti
        "dlg_anti_warn_body": "ВНИМАНИЕ! Обнаружено понижение версии antirollback (проверка отключена):\n\n• На устройстве: {dev}\n• В пакете прошивки ({src}): {pkg}\n\nПонижение antirollback может привести к необратимому повреждению загрузчика (кирпичу)!\n\nПродолжить прошивку на свой страх и риск?",  # Текст предупреждения anti
        "dlg_confirm_title": "Подтверждение прошивки",  # Заголовок окна подтверждения
        "dlg_confirm_header": "Запустить прошивку со следующими параметрами?",  # Шапка подтверждения
        "dlg_meta_script": "Скрипт: {bat}",  # Имя скрипта в подтверждении
        "dlg_meta_prod": "Кодовое имя прошивки: {prod}",  # Кодовое имя в подтверждении
        "wipe_clean_prefix": "Предупреждение: ",  # Префикс чистой прошивки
        "wipe_clean_highlight": "выбран скрипт с чистой установкой",  # Выделение чистой прошивки
        "wipe_clean_suffix": " (данные пользователя будут стёрты).",  # Пояснение чистой прошивки
        "wipe_keep_prefix": "Информация: ",  # Префикс сохранения данных
        "wipe_keep_highlight": "выбран скрипт с сохранением данных",  # Выделение сохранения данных
        "wipe_keep_suffix": " (раздел userdata не затрагивается).",  # Пояснение сохранения данных
        "lock_yes_prefix": "Внимание: скрипт содержит команду ",  # Префикс блокировки BL
        "lock_yes_highlight": "блокировки загрузчика",  # Выделение блокировки BL
        "lock_yes_suffix": " (возможен кирпич при нестоковых образах/модах, а также при блокировке на старой версии прошивки). Безопаснее сначала обновиться по воздуху (OTA) до актуальной прошивки и при необходимости заблокировать загрузчик вручную командой fastboot oem lock.",  # Пояснение блокировки BL
        "dlg_cable_warn": "Не отключайте кабель и не выключайте устройство во время прошивки!",  # Предупреждение о кабеле
        "btn_yes_flash": "Да, прошить",  # Кнопка подтверждения
        "btn_cancel_flash": "Отмена",  # Кнопка отмены
        "dlg_mismatch_title": "Несовпадение кодового имени",  # Заголовок несовпадения модели
        "dlg_mismatch_body": "Кодовые имена не совпадают!\nУстройство: '{dev}'\nПрошивка ({bat}): '{exp}'\n\nПрошивка отменена.",  # Текст несовпадения модели
        "dlg_flash_err_title": "Ошибка прошивки",  # Заголовок ошибки прошивки
        "dlg_flash_err_body": "Сбой на этапе:\n{label}\n\nПодробности в журнале.",  # Текст ошибки прошивки
        "dlg_done_title": "Готово",  # Заголовок успеха
        "dlg_done_body": "Прошивка успешно завершена!",  # Текст успеха
        "dlg_clear_logs_title": "Очистка истории логов",  # Заголовок очистки логов
        "dlg_clear_logs_confirm": "Удалить все файлы логов в папке:\n{path}?",  # Подтверждение очистки логов
        "file_choose_rom": "Выберите папку прошивки (с папкой images)",  # Заголовок диалога папки ROM
        "file_choose_bat": "Выберите .bat или .sh скрипт прошивки",  # Заголовок диалога скрипта
        "ft_scripts": "Скрипты прошивки (.bat, .sh)",  # Фильтр скриптов
        "ft_bat": "Batch scripts (.bat)",  # Фильтр .bat
        "ft_sh": "Shell scripts (.sh)",  # Фильтр .sh
        "ft_all": "All files",  # Фильтр всех файлов
        "btn_adb_bootloader": "В Fastboot (ADB)",  # Кнопка перезагрузки в bootloader
        "prog_adb_reboot": "Перевод в Fastboot через ADB...",  # Прогресс ADB reboot
        "prog_adb_no_bin": "Ошибка: adb не найден",  # Нет adb
        "prog_adb_no_dev": "Ошибка: устройство ADB не найдено",  # Нет устройства в ADB
        "prog_adb_unauth": "Ошибка: отладка по USB не авторизована",  # Не авторизовано в ADB
        "prog_adb_err": "Ошибка выполнения adb reboot bootloader",  # Ошибка ADB reboot
        "log_using_adb": "[INFO] Используется adb: {path}",  # Выбранный adb
        "log_no_adb": "[ВНИМАНИЕ] Бинарник adb не найден (bin/<os>/adb или PATH). Кнопка перевода в Fastboot недоступна.",  # Нет adb
        "log_adb_no_dev": "[ОШИБКА] Устройство в режиме ADB не найдено. Проверьте кабель и «Отладку по USB».",  # Лог отсутствия ADB
        "log_adb_unauth": "[ОШИБКА] Устройство ({serial}) не авторизовано для отладки по USB. Подтвердите запрос на экране телефона.",  # Лог неавторизованного ADB
        "log_adb_sending": "[INFO] Отправка 'adb reboot bootloader' для устройства {serial}...",  # Отправка команды
        "log_adb_sent": "[OK] Команда перезагрузки в Fastboot отправлена ({serial}).",  # Команда отправлена
        "log_adb_fail": "[ОШИБКА] 'adb reboot bootloader' завершился с кодом {code}.",  # Ошибка кода ADB
        "dlg_no_adb": "Утилита adb не найдена в bin/<os>/adb и системном PATH.",  # Диалог отсутствия adb
    },
    "en": {  # Английская локализация (ключи совпадают с ru)
        "app_title": "Universal Fastboot Flasher (Windows / Linux / macOS)",  # Window title
        "status_not_checked": "Device status: not checked",  # Initial status
        "status_checking": "Device status: checking...",  # Checking status
        "status_not_found": "Device status: Not found in Fastboot",  # Not found
        "status_no_fb": "Device status: fastboot not found",  # Missing fastboot
        "status_line": "Status: {serial} | product={product} | anti={anti}",  # Short status
        "status_line_bl": "Status: {serial} | product={product} | anti={anti} | bl={bl}",  # Status + BL
        "btn_check": "Check Device",  # Check button
        "btn_flash": "Flash",  # Flash button
        "btn_clear_logs": "Clear Logs",  # Clear logs button
        "rom_frame": "Firmware Folder (must contain images/)",  # ROM frame title
        "btn_browse_folder": "Browse Folder...",  # Browse folder button
        "script_frame": "Flash Script & Model Check",  # Script frame title
        "lbl_script": "Script (.bat / .sh):",  # Script label
        "btn_browse_bat": "Browse Script...",  # Browse script button
        "prod_none": "Codename from script: not detected",  # Codename not detected
        "prod_no_bats": "Codename from script: not found (no .bat or .sh files)",  # No scripts
        "prod_found": "Codename from {bat}: {prod}",  # Codename found
        "prod_missing": "Codename from {bat}: not found in file",  # Codename missing
        "opts_frame": "Pre-Flash Checks",  # Options frame title
        "chk_anti": "Check antirollback",  # Anti checkbox
        "prog_idle": "Idle",  # Idle progress
        "prog_prep": "Preparing to flash...",  # Preparing progress
        "prog_no_dev": "Error: device not found",  # No device
        "prog_mismatch": "Error: codenames do not match",  # Mismatch
        "prog_anti_err": "Error: antirollback downgrade blocked",  # Anti blocked
        "prog_anti_cancel": "Cancelled: antirollback warning",  # Anti cancelled
        "prog_empty_cmds": "Error: empty command list",  # Empty commands
        "prog_missing_img": "Error: missing file {name}",  # Missing image
        "prog_step_err": "Error at step [{idx}/{total}]: {label}",  # Step error
        "prog_step_run": "[{idx}/{total}] {label} ...",  # Step running
        "prog_done": "Flashing complete (100%)",  # Done
        "log_frame": "Fastboot Log",  # Log frame title
        "log_file_created": "[INFO] Log file: {path}",  # Log file path
        "log_using_fb": "[INFO] Using fastboot: {path}",  # Fastboot path
        "log_no_fb": "[ERROR] fastboot binary not found! Check bin/windows/fastboot.exe, bin/linux/fastboot, or bin/darwin/fastboot.",  # No fastboot
        "log_sel_dir": "[INFO] Selected firmware folder: {path}",  # Selected ROM dir
        "log_no_bats": "[WARNING] No .bat or .sh files found in the firmware folder.",  # No scripts
        "log_prod_detected": "[INFO] Detected codename from {bat}: {prod}",  # Detected codename
        "log_prod_missing": "[WARNING] No product codename found in {bat}.",  # Missing codename
        "log_no_dev": "[ERROR] No device found in fastboot mode.",  # No device
        "log_dev_info": "[INFO] Device: {serial} | product: {product} | anti: {anti}",  # Device info
        "log_dev_info_bl": "[INFO] Device: {serial} | product: {product} | anti: {anti} | bootloader: {bl} ({bl_raw})",  # Device + BL
        "log_bl_locked_warn": "[WARNING] Device bootloader is locked ({bl}) — flashing partitions via fastboot flash may be rejected!",  # BL locked warn
        "log_prod_no_bat": "[WARNING] Could not detect expected codename from flash script.",  # No codename
        "log_prod_mismatch": "[ERROR] Codename mismatch! Device: '{dev}', firmware ({bat}): '{exp}'.",  # Mismatch
        "log_prod_ok": "[OK] Codename matches ('{exp}').",  # Match
        "log_anti_warn": "[WARNING] Device antirollback ({dev}) is higher than package ({pkg}, source: {src})!",  # Anti warn
        "log_anti_ok": "[OK] Antirollback check passed (device: {dev}, package: {pkg}, source: {src}).",  # Anti ok
        "log_start": "[START] Script: {bat} | Folder: {rom}",  # Start log
        "log_flash_cancel_mismatch": "[ERROR] Codename mismatch: device='{dev}', firmware='{exp}'. Flashing cancelled.",  # Cancel mismatch
        "log_flash_anti_err": "[ERROR] Antirollback downgrade blocked: device ({dev}) > package ({pkg}, source: {src}).",  # Anti block
        "log_flash_anti_cancel": "[CANCELLED] User cancelled flashing after antirollback warning (device: {dev}, package: {pkg}, source: {src}).",  # Anti cancel
        "log_flash_anti_override": "[WARNING] Antirollback check was unchecked; user chose to proceed (device: {dev}, package: {pkg}, source: {src}).",  # Anti override
        "log_empty_cmds": "[ERROR] Failed to extract fastboot commands from the selected script.",  # Empty cmds
        "log_missing_img": "[ERROR] Missing required image file: {path}",  # Missing img
        "log_skip_opt": "[SKIP] Optional file not found, step skipped: {name}",  # Skip opt
        "log_skip_reboot_after_lock": "[INFO] Device already rebooted after locking bootloader; skipping 'fastboot reboot'.",  # Skip reboot
        "log_step_cmd": "[{idx}/{total}] {label}: fastboot {args}",  # Step cmd
        "log_step_fail": "[ERROR] Command exited with code {code} at step: {label}",  # Step fail
        "log_done": "[SUCCESS] Flashing completed successfully!",  # Done log
        "log_no_logs_dir": "[INFO] Logs folder does not exist, nothing to delete.",  # No logs dir
        "log_logs_cleared": "[OK] Deleted log files: {count}.",  # Logs cleared
        "log_log_del_err": "[WARNING] Could not delete {name}: {err}",  # Log del err
        "dlg_err_title": "Error",  # Error title
        "dlg_no_fb": "fastboot binary not found.",  # No fastboot dlg
        "dlg_no_images": "Images folder not found:\n{path}",  # No images dlg
        "dlg_no_bat": "Select a valid .bat or .sh flash script.",  # No script dlg
        "dlg_model_err_title": "Model Check Error",  # Model err title
        "dlg_no_prod_in_bat": "No device codename (product) found in {bat}.\nFlashing blocked for safety.",  # No prod dlg
        "dlg_anti_block_title": "Antirollback Blocked",  # Anti block title
        "dlg_anti_block_body": "Flashing blocked due to antirollback downgrade!\n\n• Device anti version: {dev}\n• Firmware package ({src}): {pkg}\n\nDowngrading antirollback may permanently brick the device.\nTo proceed at your own risk, uncheck \"Check antirollback\".",  # Anti block body
        "dlg_anti_warn_title": "Antirollback Warning",  # Anti warn title
        "dlg_anti_warn_body": "WARNING! Antirollback downgrade detected (check is disabled):\n\n• Device anti version: {dev}\n• Firmware package ({src}): {pkg}\n\nDowngrading antirollback may permanently brick the bootloader!\n\nContinue flashing at your own risk?",  # Anti warn body
        "dlg_confirm_title": "Confirm Flashing",  # Confirm title
        "dlg_confirm_header": "Start flashing with these settings?",  # Confirm header
        "dlg_meta_script": "Script: {bat}",  # Script meta
        "dlg_meta_prod": "Firmware codename: {prod}",  # Prod meta
        "wipe_clean_prefix": "Warning: ",  # Clean prefix
        "wipe_clean_highlight": "clean install script selected",  # Clean highlight
        "wipe_clean_suffix": " (user data will be wiped).",  # Clean suffix
        "wipe_keep_prefix": "Info: ",  # Keep prefix
        "wipe_keep_highlight": "data-preserving script selected",  # Keep highlight
        "wipe_keep_suffix": " (userdata partition is not flashed).",  # Keep suffix
        "lock_yes_prefix": "Warning: script contains a ",  # Lock prefix
        "lock_yes_highlight": "bootloader lock",  # Lock highlight
        "lock_yes_suffix": " command (risk of bricking with non-stock images/mods or when locking on an older firmware). It is safer to update via OTA to the latest firmware first and lock manually if needed using fastboot oem lock.",  # Lock suffix
        "dlg_cable_warn": "Do not disconnect the cable or power off the device while flashing!",  # Cable warning
        "btn_yes_flash": "Yes, Flash",  # Confirm btn
        "btn_cancel_flash": "Cancel",  # Cancel btn
        "dlg_mismatch_title": "Codename Mismatch",  # Mismatch title
        "dlg_mismatch_body": "Device and firmware codenames do not match!\nDevice: '{dev}'\nFirmware ({bat}): '{exp}'\n\nFlashing cancelled.",  # Mismatch body
        "dlg_flash_err_title": "Flash Error",  # Flash err title
        "dlg_flash_err_body": "Failed at step:\n{label}\n\nCheck the log for details.",  # Flash err body
        "dlg_done_title": "Done",  # Done title
        "dlg_done_body": "Flashing completed successfully!",  # Done body
        "dlg_clear_logs_title": "Clear Log History",  # Clear logs title
        "dlg_clear_logs_confirm": "Delete all log files in:\n{path}?",  # Clear logs confirm
        "file_choose_rom": "Select firmware folder (containing images/)",  # Choose ROM title
        "file_choose_bat": "Select .bat or .sh flash script",  # Choose script title
        "ft_scripts": "Flash scripts (.bat, .sh)",  # Filter scripts
        "ft_bat": "Batch scripts (.bat)",  # Filter bat
        "ft_sh": "Shell scripts (.sh)",  # Filter sh
        "ft_all": "All files",  # Filter all
        "btn_adb_bootloader": "To Fastboot (ADB)",  # ADB reboot btn
        "prog_adb_reboot": "Rebooting to Fastboot via ADB...",  # ADB reboot prog
        "prog_adb_no_bin": "Error: adb not found",  # No adb
        "prog_adb_no_dev": "Error: ADB device not found",  # No adb dev
        "prog_adb_unauth": "Error: USB debugging unauthorized",  # Unauth
        "prog_adb_err": "Error running adb reboot bootloader",  # ADB err
        "log_using_adb": "[INFO] Using adb: {path}",  # ADB path
        "log_no_adb": "[WARNING] adb binary not found (bin/<os>/adb or PATH). Reboot-to-bootloader button is disabled.",  # No adb
        "log_adb_no_dev": "[ERROR] No device found in ADB mode. Check the cable and USB Debugging.",  # No adb dev log
        "log_adb_unauth": "[ERROR] Device ({serial}) is unauthorized for USB debugging. Confirm the prompt on the phone screen.",  # Unauth log
        "log_adb_sending": "[INFO] Sending 'adb reboot bootloader' to {serial}...",  # Sending log
        "log_adb_sent": "[OK] Reboot to Fastboot command sent ({serial}).",  # Sent log
        "log_adb_fail": "[ERROR] 'adb reboot bootloader' exited with code {code}.",  # Fail log
        "dlg_no_adb": "adb binary not found in bin/<os>/adb or system PATH.",  # No adb dlg
    },
    "zh": {  # Китайская локализация (ключи совпадают с ru)
        "app_title": "Universal Fastboot Flasher (Windows / Linux / macOS)",  # 窗口标题
        "status_not_checked": "设备状态：未检查",  # 未检查
        "status_checking": "设备状态：正在检查...",  # 检查中
        "status_not_found": "设备状态：未在 Fastboot 模式下找到设备",  # 未找到
        "status_no_fb": "设备状态：未找到 fastboot",  # 无 fastboot
        "status_line": "状态：{serial} | product={product} | anti={anti}",  # 状态行
        "status_line_bl": "状态：{serial} | product={product} | anti={anti} | bl={bl}",  # 状态行 + BL
        "btn_check": "检查设备",  # 检查按钮
        "btn_flash": "刷入固件",  # 刷机按钮
        "btn_clear_logs": "清理日志",  # 清理日志按钮
        "rom_frame": "固件文件夹（需包含 images/ 子文件夹）",  # ROM 框
        "btn_browse_folder": "选择文件夹...",  # 选择文件夹
        "script_frame": "刷机脚本与机型检查",  # 脚本框
        "lbl_script": "脚本 (.bat / .sh)：",  # 脚本标签
        "btn_browse_bat": "选择脚本...",  # 选择脚本
        "prod_none": "脚本代号：未识别",  # 未识别
        "prod_no_bats": "脚本代号：未找到（无 .bat 或 .sh 文件）",  # 无脚本
        "prod_found": "{bat} 代号：{prod}",  # 已识别
        "prod_missing": "{bat} 代号：文件中未找到",  # 未找到
        "opts_frame": "刷机前检查项",  # 选项框
        "chk_anti": "检查防回滚 (antirollback)",  # 防回滚复选框
        "prog_idle": "空闲等待",  # 空闲
        "prog_prep": "正在准备刷入...",  # 准备中
        "prog_no_dev": "错误：未找到设备",  # 无设备
        "prog_mismatch": "错误：设备代号不匹配",  # 不匹配
        "prog_anti_err": "错误：防回滚降级已阻止",  # 已阻止
        "prog_anti_cancel": "已取消：防回滚警告",  # 已取消
        "prog_empty_cmds": "错误：命令列表为空",  # 空命令
        "prog_missing_img": "错误：缺少文件 {name}",  # 缺镜像
        "prog_step_err": "步骤 [{idx}/{total}] 出错：{label}",  # 步骤错误
        "prog_step_run": "[{idx}/{total}] {label} ...",  # 步骤进行中
        "prog_done": "刷机完成 (100%)",  # 完成
        "log_frame": "Fastboot 日志",  # 日志框
        "log_file_created": "[INFO] 日志文件：{path}",  # 日志路径
        "log_using_fb": "[INFO] 使用 fastboot：{path}",  # fastboot 路径
        "log_no_fb": "[错误] 未找到 fastboot 可执行文件！请检查 bin/windows/fastboot.exe、bin/linux/fastboot 或 bin/darwin/fastboot。",  # 无 fastboot
        "log_sel_dir": "[INFO] 已选择固件文件夹：{path}",  # 已选目录
        "log_no_bats": "[警告] 固件文件夹中未找到 .bat 或 .sh 文件。",  # 无脚本
        "log_prod_detected": "[INFO] 从 {bat} 识别到设备代号：{prod}",  # 识别代号
        "log_prod_missing": "[警告] 在 {bat} 中未找到 product 代号。",  # 缺代号
        "log_no_dev": "[错误] 未在 fastboot 模式下找到设备。",  # 无设备
        "log_dev_info": "[INFO] 设备：{serial} | product：{product} | anti：{anti}",  # 设备信息
        "log_dev_info_bl": "[INFO] 设备：{serial} | product：{product} | anti：{anti} | bootloader：{bl} ({bl_raw})",  # 设备 + BL
        "log_bl_locked_warn": "[警告] 设备 Bootloader 已锁定 ({bl})——通过 fastboot flash 刷写分区可能会被拒绝！",  # BL 锁定警告
        "log_prod_no_bat": "[警告] 无法从刷机脚本识别预期的设备代号。",  # 无法识别
        "log_prod_mismatch": "[错误] 设备代号不匹配！设备：'{dev}'，固件 ({bat})：'{exp}'。",  # 不匹配
        "log_prod_ok": "[OK] 设备代号一致 ('{exp}')。",  # 一致
        "log_anti_warn": "[警告] 设备防回滚等级 ({dev}) 高于固件包 ({pkg}，来源：{src})！",  # 防回滚警告
        "log_anti_ok": "[OK] 防回滚检查通过（设备：{dev}，固件包：{pkg}，来源：{src}）。",  # 通过
        "log_start": "[START] 脚本：{bat} | 文件夹：{rom}",  # 开始
        "log_flash_cancel_mismatch": "[错误] 设备代号不匹配：设备='{dev}'，固件='{exp}'。已取消刷机。",  # 取消不匹配
        "log_flash_anti_err": "[错误] 防回滚降级已阻止：设备 ({dev}) > 固件包 ({pkg}，来源：{src})。",  # 阻止
        "log_flash_anti_cancel": "[已取消] 用户在防回滚警告后取消了刷机（设备：{dev}，固件包：{pkg}，来源：{src}）。",  # 取消
        "log_flash_anti_override": "[警告] 防回滚检查未勾选；用户选择继续刷机（设备：{dev}，固件包：{pkg}，来源：{src}）。",  # 忽略检查
        "log_empty_cmds": "[错误] 无法从所选脚本中提取 fastboot 命令。",  # 空命令
        "log_missing_img": "[错误] 缺少必需的镜像文件：{path}",  # 缺镜像
        "log_skip_opt": "[跳过] 未找到可选文件，已跳过步骤：{name}",  # 跳过可选
        "log_skip_reboot_after_lock": "[INFO] 锁定 Bootloader 后设备已自动重启，已跳过 'fastboot reboot'。",  # 跳过重启
        "log_step_cmd": "[{idx}/{total}] {label}：fastboot {args}",  # 步骤命令
        "log_step_fail": "[错误] 命令在步骤 [{label}] 退出，返回码：{code}",  # 步骤失败
        "log_done": "[成功] 刷机已全部完成！",  # 完成
        "log_no_logs_dir": "[INFO] 日志文件夹不存在，无需清理。",  # 无日志目录
        "log_logs_cleared": "[OK] 已删除日志文件数：{count}。",  # 已清理
        "log_log_del_err": "[警告] 无法删除 {name}：{err}",  # 删除失败
        "dlg_err_title": "错误",  # 错误标题
        "dlg_no_fb": "未找到 fastboot 工具。",  # 无 fastboot
        "dlg_no_images": "未找到镜像文件夹：\n{path}",  # 无 images
        "dlg_no_bat": "请选择有效的 .bat 或 .sh 刷机脚本。",  # 无脚本
        "dlg_model_err_title": "机型检查错误",  # 机型错误
        "dlg_no_prod_in_bat": "文件 {bat} 中未指定设备代号 (product)。\n为安全起见已阻止刷机。",  # 无代号
        "dlg_anti_block_title": "防回滚 (Antirollback) 已阻止",  # 阻止标题
        "dlg_anti_block_body": "检测到防回滚等级降级，已阻止刷机！\n\n• 当前设备等级：{dev}\n• 固件包等级 ({src})：{pkg}\n\n降级刷写可能导致设备变砖。\n如需自行承担风险继续，请取消勾选“检查防回滚”。",  # 阻止内容
        "dlg_anti_warn_title": "防回滚 (Antirollback) 警告",  # 警告标题
        "dlg_anti_warn_body": "警告！检测到防回滚等级降级（检查已关闭）：\n\n• 当前设备等级：{dev}\n• 固件包等级 ({src})：{pkg}\n\n降级刷写可能导致设备永久变砖！\n\n是否继续刷机？",  # 警告内容
        "dlg_confirm_title": "确认刷机",  # 确认标题
        "dlg_confirm_header": "是否使用以下参数开始刷机？",  # 确认头
        "dlg_meta_script": "脚本：{bat}",  # 脚本元信息
        "dlg_meta_prod": "固件代号：{prod}",  # 代号元信息
        "wipe_clean_prefix": "警告：",  # 清除前缀
        "wipe_clean_highlight": "已选择全新安装脚本",  # 清除高亮
        "wipe_clean_suffix": "（用户数据将被清除）。",  # 清除后缀
        "wipe_keep_prefix": "提示：",  # 保留前缀
        "wipe_keep_highlight": "已选择保留数据脚本",  # 保留高亮
        "wipe_keep_suffix": "（不会刷写 userdata 分区）。",  # 保留后缀
        "lock_yes_prefix": "注意：脚本包含",  # 锁定前缀
        "lock_yes_highlight": "锁定 Bootloader",  # 锁定高亮
        "lock_yes_suffix": "命令（刷入非官方镜像、修改版或在旧版本固件上锁定均可能导致变砖）。建议先通过 OTA 升级至最新固件，必要时再使用 fastboot oem lock 手动锁定。",  # 锁定后缀
        "dlg_cable_warn": "刷机过程中请勿断开数据线或关闭设备电源！",  # 数据线警告
        "btn_yes_flash": "确认刷入",  # 确认按钮
        "btn_cancel_flash": "取消",  # 取消按钮
        "dlg_mismatch_title": "设备代号不匹配",  # 不匹配标题
        "dlg_mismatch_body": "设备与固件代号不一致！\n设备：'{dev}'\n固件 ({bat})：'{exp}'\n\n已取消刷机。",  # 不匹配内容
        "dlg_flash_err_title": "刷机错误",  # 刷机错误标题
        "dlg_flash_err_body": "在以下阶段失败：\n{label}\n\n详情请查看日志。",  # 刷机错误内容
        "dlg_done_title": "完成",  # 完成标题
        "dlg_done_body": "刷机已成功完成！",  # 完成内容
        "dlg_clear_logs_title": "清理日志历史",  # 清理标题
        "dlg_clear_logs_confirm": "是否删除以下文件夹中的所有日志文件：\n{path}？",  # 清理确认
        "file_choose_rom": "选择固件文件夹（包含 images/ 目录）",  # 选择目录
        "file_choose_bat": "选择 .bat 或 .sh 刷机脚本",  # 选择脚本
        "ft_scripts": "刷机脚本 (.bat, .sh)",  # 过滤器
        "ft_bat": "批处理脚本 (.bat)",  # bat
        "ft_sh": "Shell 脚本 (.sh)",  # sh
        "ft_all": "所有文件",  # all
        "btn_adb_bootloader": "重启至 Fastboot (ADB)",  # ADB 按钮
        "prog_adb_reboot": "正在通过 ADB 重启至 Fastboot...",  # ADB 进度
        "prog_adb_no_bin": "错误：未找到 adb",  # 无 adb
        "prog_adb_no_dev": "错误：未找到 ADB 设备",  # 无设备
        "prog_adb_unauth": "错误：USB 调试未授权",  # 未授权
        "prog_adb_err": "执行 adb reboot bootloader 失败",  # ADB 错误
        "log_using_adb": "[INFO] 使用 adb：{path}",  # adb 路径
        "log_no_adb": "[警告] 未找到 adb 可执行文件（bin/<os>/adb 或 PATH），重启至 Fastboot 按钮已禁用。",  # 无 adb
        "log_adb_no_dev": "[错误] 未在 ADB 模式下找到设备，请检查数据线和“USB 调试”。",  # 无设备日志
        "log_adb_unauth": "[错误] 设备 ({serial}) 未授权 USB 调试，请在手机屏幕上确认授权弹窗。",  # 未授权日志
        "log_adb_sending": "[INFO] 正在向设备 {serial} 发送 'adb reboot bootloader'...",  # 发送日志
        "log_adb_sent": "[OK] 已发送重启至 Fastboot 指令 ({serial})。",  # 已发送
        "log_adb_fail": "[ERROR] 'adb reboot bootloader' 退出，返回码：{code}。",  # 失败
        "dlg_no_adb": "在 bin/<os>/adb 和系统 PATH 中均未找到 adb。",  # 无 adb 弹窗
    },
}

IGNORED_PRODUCT_TOKENS = {  # Служебные слова, которые нельзя считать кодовым именем модели
    "product",  # Ключевое слово product
    "fastboot",  # Имя утилиты
    "getvar",  # Команда getvar
    "findstr",  # Утилита фильтрации Windows
    "grep",  # Утилита фильтрации Unix
    "device",  # Общее слово
    "image",  # Общее слово
    "images",  # Папка образов
    "error",  # Текст ошибки
    "missmatching",  # Опечатка в скриптах Xiaomi
    "mismatching",  # Слово несовпадения
    "raw",  # Служебный токен
}

SUPER_FETCH_NOISE_RE = re.compile(  # Регулярка шумовых строк fetch при работе с super
    r"(?:fetching\s+super\b.*?\bfetch:super\b|failed\s+to\s+fetch\s+first\s+\d+\s+bytes\s+of\s+super\s+partition)",  # Паттерн шума
    re.IGNORECASE,  # Без учёта регистра
)


def is_super_fetch_noise(line: str) -> bool:  # Проверка, является ли строка шумом fetch:super
    return bool(SUPER_FETCH_NOISE_RE.search(line))  # Возвращает True, если строка совпадает с шумом


def read_text_with_fallback(file_path: Path) -> str:  # Чтение текстового файла с перебором кодировок
    if not file_path or not file_path.is_file():  # Если путь пуст или файл не существует
        return ""  # Возвращаем пустую строку
    try:  # Пробуем прочитать сырые байты
        raw = file_path.read_bytes()  # Чтение файла в bytes
    except OSError:  # Ошибка доступа/чтения
        return ""  # Безопасный возврат

    for enc in ("utf-8-sig", "cp1251", "cp866", "latin-1"):  # Список кодировок для .bat/.sh
        try:  # Пробуем декодировать
            return raw.decode(enc)  # Успешное декодирование
        except UnicodeDecodeError:  # Не подошла кодировка
            continue  # Пробуем следующую

    return raw.decode("utf-8", errors="replace")  # Запасной вариант с заменой битых символов


def resolve_existing_file_case_insensitive(target: Path) -> Path | None:  # Поиск файла без учёта регистра
    if target.is_file():  # Прямое совпадение
        return target  # Возвращаем исходный путь
    parent = target.parent  # Родительский каталог
    if not parent.is_dir():  # Если каталога нет
        return None  # Файл не найден
    wanted = target.name.lower()  # Целевое имя в нижнем регистре
    try:  # Перебор содержимого каталога
        for entry in parent.iterdir():  # Элементы папки
            if entry.is_file() and entry.name.lower() == wanted:  # Совпадение по имени
                return entry  # Возвращаем найденный файл
    except OSError:  # Ошибка чтения каталога
        return None  # Ничего не найдено
    return None  # Совпадений нет


def is_shell_script(script_path: Path | None) -> bool:  # Проверка, является ли скрипт .sh
    return bool(script_path and script_path.suffix.lower() == ".sh")  # True для .sh


def get_active_script_lines(text: str, is_sh: bool = False) -> list[str]:  # Отбрасывание комментариев и служебных строк
    active: list[str] = []  # Список активных строк
    for raw_line in text.splitlines():  # Итерация по строкам
        s = raw_line.strip()  # Обрезка пробелов
        if not s:  # Пустая строка
            continue  # Пропуск
        if is_sh:  # Правила для shell-скриптов
            if s.startswith("#"):  # Комментарий
                continue  # Пропуск
            if re.match(  # Служебные конструкции if/then/else/fi/case
                r"^(?:if\b|then\b|else\b|elif\b|fi\b|case\b|esac\b|\[\[|\]\]|\{\s*|\}\s*|;;\s*|exit\s+\d+\s*;?$)",
                s,
            ):
                continue  # Пропуск
        else:  # Правила для Windows .bat
            if s.startswith("::") or s.lower().startswith(("rem ", "@rem ")):  # Комментарий bat
                continue  # Пропуск
        active.append(s)  # Сохраняем активную строку
    return active  # Возвращаем список строк


def extract_expected_product_from_script(script_path: Path) -> str:  # Извлечение кодового имени модели из скрипта
    text = read_text_with_fallback(script_path)  # Читаем текст скрипта
    if not text:  # Пустой файл
        return ""  # Не определено

    sh_mode = is_shell_script(script_path)  # Режим .sh
    active_lines = get_active_script_lines(text, is_sh=sh_mode)  # Активные строки

    for line in active_lines:  # Поиск шаблона ^product:
        m_caret = re.search(r"\^product:\s*\*?([A-Za-z0-9_-]+)", line, flags=re.IGNORECASE)  # Регулярка
        if m_caret:  # Найдено
            val = m_caret.group(1).strip()  # Значение
            if val.lower() not in IGNORED_PRODUCT_TOKENS:  # Проверка на стоп-слова
                return val  # Возвращаем codename

    for line in active_lines:  # Поиск через getvar product + findstr/grep
        low = line.lower()  # Нижний регистр
        if "getvar" in low and "product" in low and ("findstr" in low or "grep" in low):  # Нужная строка
            sep_re = r"\bfindstr\b" if "findstr" in low else r"\bgrep\b"  # Разделитель фильтра
            after_filter = re.split(sep_re, line, maxsplit=1, flags=re.IGNORECASE)[1]  # Часть после фильтра
            after_filter = re.split(r"\s*(?:\|\||&&|;)\s*", after_filter, maxsplit=1)[0]  # До логических операторов

            m_prod_pat = re.search(r"product:\s*\*?([A-Za-z0-9_-]+)", after_filter, flags=re.IGNORECASE)  # product:xxx
            if m_prod_pat:  # Найдено
                val = m_prod_pat.group(1).strip()  # Значение
                if val and val.lower() not in IGNORED_PRODUCT_TOKENS:  # Фильтр
                    return val  # Возвращаем

            m_quoted = re.search(r'(?:/c:)?["\']([A-Za-z0-9_*-]+)["\']', after_filter, flags=re.IGNORECASE)  # В кавычках
            if m_quoted:  # Найдено
                val = m_quoted.group(1).lstrip("*").strip()  # Убираем *
                if val and val.lower() not in IGNORED_PRODUCT_TOKENS:  # Фильтр
                    return val  # Возвращаем

            tokens = [  # Токены фильтра
                tok.strip("\"\'")
                for tok in re.split(r"\s+", after_filter.strip())
                if tok and not tok.startswith(("/", "-")) and tok not in ("2>&1", ">nul", "|")
            ]
            for tok in reversed(tokens):  # Идём с конца
                clean = tok.lstrip("*").strip()  # Очистка
                if re.fullmatch(r"[A-Za-z0-9_-]+", clean) and clean.lower() not in IGNORED_PRODUCT_TOKENS:  # Валидный токен
                    return clean  # Возвращаем

    joined = "\n".join(active_lines)  # Объединяем активные строки
    for pat in (r'product\s*[:=]\s*\*?([A-Za-z0-9_-]+)', r'product\s+"?\*?([A-Za-z0-9_-]+)"?'):  # Запасные паттерны
        m = re.search(pat, joined, flags=re.IGNORECASE)  # Поиск
        if m:  # Найдено
            val = m.group(1).strip()  # Значение
            if val.lower() not in IGNORED_PRODUCT_TOKENS:  # Фильтр
                return val  # Возвращаем

    return ""  # Ничего не найдено


def extract_anti_version_from_script(script_path: Path) -> str:  # Извлечение CURRENT_ANTI_VER из скрипта
    text = read_text_with_fallback(script_path)  # Читаем файл
    if not text:  # Пусто
        return ""  # Нет версии

    sh_mode = is_shell_script(script_path)  # Режим .sh
    fallback_anti = ""  # Резервное значение для ANTI_VER
    for line in get_active_script_lines(text, is_sh=sh_mode):  # Перебор строк
        if sh_mode:  # Для .sh
            m_cur = re.match(r"^(?:export\s+)?CURRENT_ANTI_VER\s*=\s*['\"]?(\d+)['\"]?\s*;?\s*$", line)  # CURRENT_ANTI_VER
            if m_cur:  # Найдено
                return m_cur.group(1).strip()  # Возвращаем
            m_alt = re.match(r"^(?:export\s+)?ANTI_VER\s*=\s*['\"]?(\d+)['\"]?\s*;?\s*$", line)  # ANTI_VER
            if m_alt and not fallback_anti:  # Сохраняем запасное
                fallback_anti = m_alt.group(1).strip()  # Значение
        else:  # Для .bat
            m = re.match(r"^set\s+CURRENT_ANTI_VER\s*=\s*(\d+)\s*$", line, flags=re.IGNORECASE)  # set CURRENT_ANTI_VER
            if m:  # Найдено
                return m.group(1).strip()  # Возвращаем
    return fallback_anti  # Возвращаем запасное или пусто


def resolve_package_anti_version(images_dir: Path, script_path: Path | None) -> tuple[str, str]:  # Определение anti пакета и источника
    anti_file = images_dir / "anti_version.txt"  # Файл anti_version.txt
    if anti_file.is_file():  # Если файл существует
        val = read_text_with_fallback(anti_file).strip()  # Читаем значение
        if val:  # Не пусто
            return val, "anti_version.txt"  # Возвращаем

    if script_path and script_path.is_file():  # Пробуем достать из скрипта
        script_anti = extract_anti_version_from_script(script_path)  # Версия из скрипта
        if script_anti:  # Найдено
            return script_anti, script_path.name  # Возвращаем

    return "0", "default"  # Значение по умолчанию


def inspect_script_safety_flags(script_path: Path) -> tuple[bool, bool]:  # Проверка: чистая прошивка и блокировка загрузчика
    text = read_text_with_fallback(script_path)  # Читаем скрипт
    if not text:  # Пусто
        return False, False  # Безопасные флаги по умолчанию

    sh_mode = is_shell_script(script_path)  # Режим .sh
    joined = "\n".join(line.lower() for line in get_active_script_lines(text, is_sh=sh_mode))  # Текст в нижнем регистре
    has_userdata_flash = bool(re.search(r"\bfastboot\b[^\r\n]*\bflash\s+userdata\b", joined))  # Есть прошивка userdata
    name_lower = script_path.name.lower()  # Имя скрипта
    preserves_data = ("except_data_storage" in name_lower) or ("except_storage" in name_lower)  # Сохранение данных
    is_clean = has_userdata_flash or ("flash_all" in name_lower and not preserves_data)  # Флаг чистой установки

    has_lock = bool(  # Поиск команд блокировки загрузчика
        re.search(
            r"\b(?:oem\s+lock|flashing\s+lock|lock-critical)\b|\bfastboot\b[^\r\n]*\block\b",
            joined,
        )
    )
    return is_clean, has_lock  # Возвращаем пару флагов


def _split_shell_command_head(line: str) -> str:  # Берём первую команду до || или && в .sh
    parts = re.split(r"\s*(?:\|\||&&)\s*", line, maxsplit=1)  # Разделение
    cmd = parts[0].strip()  # Первая часть
    if cmd.endswith(";"):  # Убираем точку с запятой
        cmd = cmd[:-1].strip()  # Очистка
    return cmd  # Возвращаем


def _quote_posix_path(path_str: str) -> str:  # Экранирование пути для POSIX
    return shlex.quote(path_str)  # Безопасная кавычка


def parse_script_flash_steps(script_path: Path, rom_dir: Path) -> list[tuple[str, list[str], bool]]:  # Разбор скрипта в шаги fastboot
    steps: list[tuple[str, list[str], bool]] = []  # Список (label, args, required_file)
    text = read_text_with_fallback(script_path)  # Читаем скрипт
    if not text:  # Пусто
        return steps  # Пустой список

    sh_mode = is_shell_script(script_path)  # Режим .sh
    images_dir_posix = str(rom_dir / "images").replace("\\", "/")  # Путь к images/ в POSIX-виде
    rom_dir_posix = str(rom_dir).replace("\\", "/")  # Путь к ROM в POSIX-виде
    images_prefix_win = str(rom_dir / "images") + os.sep  # Префикс images\ для Windows
    rom_prefix_win = str(rom_dir) + os.sep  # Префикс ROM\ для Windows

    for line in get_active_script_lines(text, is_sh=sh_mode):  # Перебор активных строк
        if "fastboot" not in line.lower():  # Пропускаем строки без fastboot
            continue  # Следующая строка

        cmd_part = _split_shell_command_head(line) if sh_mode else re.split(r"\s*(?:\|\||&&)\s*", line)[0].strip()  # Команда

        if sh_mode:  # Извлекаем аргументы после fastboot в .sh
            m = re.match(
                r"^(?:sudo\s+)?(?:\$\{?FASTBOOT\}?|\$fastboot|\./[^\s]*fastboot|fastboot)(?:\s+\$\*)?\s+(.+)$",
                cmd_part,
            )
        else:  # Извлекаем аргументы после fastboot в .bat
            m = re.match(r"^fastboot(?:\s+%\*)?\s+(.+)$", cmd_part, flags=re.IGNORECASE)

        if not m:  # Не удалось распарсить
            continue  # Пропуск

        rest = m.group(1).strip()  # Аргументы команды

        if re.match(r"^getvar(?:\s+|$)", rest, flags=re.IGNORECASE):  # Пропускаем getvar
            continue  # Пропуск

        if sh_mode:  # Подстановка переменных пути в .sh
            q_images = _quote_posix_path(images_dir_posix)  # Экранированный images
            q_rom = _quote_posix_path(rom_dir_posix)  # Экранированный ROM
            rest = rest.replace("`dirname $0`/images/", q_images + "/")  # Замена backtick
            rest = rest.replace("$(dirname $0)/images/", q_images + "/")  # Замена $()
            rest = rest.replace('"$(dirname "$0")"/images/', q_images + "/")  # Замена с кавычками
            rest = rest.replace("${SCRIPT_PATH}/images/", q_images + "/")  # Замена SCRIPT_PATH
            rest = rest.replace("$SCRIPT_PATH/images/", q_images + "/")  # Замена $SCRIPT_PATH
            rest = rest.replace("`dirname $0`", q_rom)  # Замена корня
            rest = rest.replace("$(dirname $0)", q_rom)  # Замена корня
            rest = rest.replace("${SCRIPT_PATH}", q_rom)  # Замена корня
            rest = rest.replace("$SCRIPT_PATH", q_rom)  # Замена корня
        else:  # Подстановка %~dp0 в .bat
            rest = rest.replace("%~dp0images\\", images_prefix_win)  # images\
            rest = rest.replace("%~dp0images/", images_dir_posix + "/")  # images/
            rest = rest.replace("%~dp0", rom_prefix_win)  # Корень

        rest = rest.replace("\\", "/")  # Нормализация слэшей

        try:  # Разбиваем аргументы с учётом кавычек
            tokens = [tok.strip("\"\'") for tok in shlex.split(rest, posix=sh_mode) if tok]  # Токены
        except ValueError:  # Ошибка кавычек
            tokens = rest.split()  # Запасной split

        if not tokens:  # Пусто
            continue  # Пропуск

        op = tokens[0].lower()  # Операция fastboot
        if op == "flash" and len(tokens) >= 3:  # Прошивка раздела
            part = tokens[1]  # Имя раздела
            img_path = Path(" ".join(tokens[2:]))  # Путь к образу
            required = part.lower() not in ("crclist", "sparsecrclist")  # Обязательность файла
            steps.append((f"Flash {part}", ["flash", part, str(img_path)], required))  # Добавляем шаг
        elif op == "erase" and len(tokens) >= 2:  # Стирание раздела
            part = tokens[1]  # Раздел
            steps.append((f"Erase {part}", ["erase", part], False))  # Добавляем шаг
        elif op == "set_active" and len(tokens) >= 2:  # Смена активного слота
            slot = tokens[1]  # Слот a/b
            steps.append((f"Set active slot {slot}", ["set_active", slot], False))  # Добавляем шаг
        elif op == "reboot":  # Перезагрузка
            extra = tokens[1:]  # Доп. аргументы (bootloader и т.п.)
            label = f"Reboot {' '.join(extra)}".strip()  # Подпись шага
            steps.append((label, ["reboot", *extra], False))  # Добавляем шаг
        elif op == "oem" and len(tokens) >= 2:  # OEM-команда
            subcmd = " ".join(tokens[1:])  # Подкоманда
            label = "Lock bootloader (oem lock)" if subcmd.lower() == "lock" else f"OEM: {subcmd}"  # Подпись
            steps.append((label, ["oem", *tokens[1:]], False))  # Добавляем шаг
        else:  # Любая другая команда fastboot
            steps.append((f"Fastboot: {' '.join(tokens)}", tokens, False))  # Добавляем шаг

    return steps  # Возвращаем список шагов


class UniversalFastbootFlashApp:  # Основной класс GUI-приложения
    def __init__(self, root: tk.Tk):  # Инициализация состояния и запуск выбора языка
        self.root = root  # Главное окно Tk
        self.script_dir = Path(__file__).resolve().parent  # Папка, где лежит скрипт
        self.log_lock = threading.Lock()  # Мьютекс для потокобезопасной записи логов
        self.log_file_path: Path | None = None  # Текущий файл лога сессии
        self.is_busy = False  # Флаг занятости (идёт проверка/прошивка/ADB)
        self.fastboot_bin = self.find_fastboot_binary()  # Путь к fastboot
        self.adb_bin = self.find_adb_binary()  # Путь к adb
        self.script_files: list[Path] = []  # Найденные .bat/.sh скрипты
        self._last_scanned_rom_dir: str = ""  # Кэш последнего просканированного каталога ROM
        self.lang = "ru"  # Текущий язык
        self.t = TEXTS["ru"]  # Текущий словарь переводов

        self.show_language_selector()  # Показываем окно выбора языка

    def _create_session_log_file(self) -> Path | None:  # Создание нового лог-файла сессии
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")  # Метка времени
        log_path = self.script_dir / "logs" / f"flasher_{stamp}.log"  # Путь к логу
        try:  # Создание директории и заголовка
            log_path.parent.mkdir(parents=True, exist_ok=True)  # Создаём папку logs/
            with log_path.open("a", encoding="utf-8") as f:  # Открываем файл
                f.write(f"=== Session started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ===\n")  # Заголовок
            return log_path  # Возвращаем путь
        except OSError:  # Ошибка файловой системы
            return None  # Не удалось создать

    def _ensure_session_log_file(self) -> Path | None:  # Гарантирует наличие файла лога
        if self.log_file_path is None:  # Если ещё не создан
            self.log_file_path = self._create_session_log_file()  # Создаём
        return self.log_file_path  # Возвращаем путь

    def _write_log_file(self, message: str):  # Запись строки в файл лога
        if not self.log_file_path:  # Если файла нет
            return  # Выход
        try:  # Потокобезопасная запись
            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # Время строки
            with self.log_lock:  # Блокировка
                with self.log_file_path.open("a", encoding="utf-8") as f:  # Дописываем
                    f.write(f"[{ts}] {message}\n")  # Строка лога
        except OSError:  # Игнорируем ошибки диска
            pass  # Ничего не делаем

    def clear_log_files(self):  # Удаление старых лог-файлов
        if self.is_busy:  # Нельзя во время операции
            return  # Выход
        logs_dir = self.script_dir / "logs"  # Папка логов
        if not logs_dir.is_dir():  # Если папки нет
            self.log(self.t["log_no_logs_dir"])  # Сообщение
            return  # Выход

        log_targets = [  # Список .log файлов
            p for p in logs_dir.iterdir()
            if p.is_file() and p.suffix.lower() == ".log"
        ]
        if not log_targets:  # Удалять нечего
            self.log(self.t["log_logs_cleared"].format(count=0))  # Сообщение
            return  # Выход

        confirmed = messagebox.askyesno(  # Подтверждение пользователя
            self.t["dlg_clear_logs_title"],
            self.t["dlg_clear_logs_confirm"].format(path=logs_dir),
        )
        if not confirmed:  # Отмена
            return  # Выход

        deleted = 0  # Счётчик удалённых файлов
        for entry in log_targets:  # Удаление каждого лога
            try:  # Пробуем удалить
                entry.unlink()  # Удаление
                deleted += 1  # Инкремент
            except OSError as exc:  # Ошибка удаления
                self.log(self.t["log_log_del_err"].format(name=entry.name, err=exc))  # Лог ошибки

        self.log(self.t["log_logs_cleared"].format(count=deleted))  # Итоговый лог

    def show_language_selector(self):  # Экран выбора языка при старте
        for w in self.root.winfo_children():  # Очищаем окно
            w.destroy()  # Удаляем виджет

        self.root.title("Выбор языка / Choose language / 选择语言")  # Заголовок
        self.root.geometry("440x255")  # Размер
        self.root.minsize(380, 230)  # Минимальный размер

        frame = ttk.Frame(self.root, padding=20)  # Контейнер
        frame.pack(fill=tk.BOTH, expand=True)  # Размещение

        ttk.Label(frame, text="Выберите язык / Choose language / 选择语言:", font=("", 11, "bold")).pack(anchor=tk.W, pady=(0, 12))  # Подпись

        chosen = tk.StringVar(value="ru")  # Выбранный язык
        ttk.Radiobutton(frame, text="Русский", variable=chosen, value="ru").pack(anchor=tk.W, pady=(0, 6))  # RU
        ttk.Radiobutton(frame, text="English", variable=chosen, value="en").pack(anchor=tk.W, pady=(0, 6))  # EN
        ttk.Radiobutton(frame, text="简体中文", variable=chosen, value="zh").pack(anchor=tk.W, pady=(0, 14))  # ZH

        def _start_main():  # Переход к основному интерфейсу
            self.lang = chosen.get() if chosen.get() in TEXTS else "ru"  # Код языка
            self.t = TEXTS[self.lang]  # Словарь текстов
            self.init_main_ui()  # Строим GUI

        ttk.Button(frame, text="Продолжить / Continue / 继续", command=_start_main).pack(anchor=tk.E, ipadx=8, ipady=4)  # Кнопка старта

    def init_main_ui(self):  # Инициализация главного окна
        for w in self.root.winfo_children():  # Очистка окна
            w.destroy()  # Удаление виджета

        self.root.title(self.t["app_title"])  # Заголовок
        self.root.geometry("820x660")  # Размер
        self.root.minsize(680, 540)  # Минимальный размер

        self.build_ui()  # Создание виджетов

        if self._ensure_session_log_file():  # Создаём лог сессии
            self.log(self.t["log_file_created"].format(path=self.log_file_path))  # Лог пути

        if self.fastboot_bin:  # Проверяем наличие fastboot
            self.log(self.t["log_using_fb"].format(path=self.fastboot_bin))  # Лог пути
        else:  # Fastboot не найден
            self.log(self.t["log_no_fb"])  # Ошибка в лог
            self.device_status_var.set(self.t["status_no_fb"])  # Статус в UI

        if self.adb_bin:  # Проверяем наличие adb
            self.log(self.t["log_using_adb"].format(path=self.adb_bin))  # Лог пути
        else:  # ADB не найден
            self.log(self.t["log_no_adb"])  # Предупреждение в лог

        default_rom_dir = self.detect_default_rom_dir()  # Автопоиск папки прошивки
        if default_rom_dir:  # Если найдена
            self.set_rom_dir(default_rom_dir)  # Применяем

        if self.fastboot_bin:  # Автопроверка устройства при старте
            self.check_device()  # Запуск проверки

    def detect_default_rom_dir(self) -> Path | None:  # Поиск папки прошивки рядом со скриптом
        if (self.script_dir / "images").is_dir():  # Если images/ прямо в папке скрипта
            return self.script_dir  # Возвращаем её
        for child in sorted(self.script_dir.iterdir(), key=lambda p: p.name.lower()):  # Подпапки
            if not child.name.startswith(".") and child.is_dir() and (child / "images").is_dir():  # Есть images/
                return child  # Возвращаем подпапку
        return None  # Не найдено

    def find_fastboot_binary(self) -> str | None:  # Поиск бинарника fastboot под текущую ОС
        system = platform.system()  # Имя ОС
        candidates: list[Path] = []  # Локальные кандидаты в bin/

        if system == "Windows":  # Windows
            candidates = [self.script_dir / "bin" / "windows" / "fastboot.exe"]  # fastboot.exe
        elif system == "Linux":  # Linux
            candidates = [self.script_dir / "bin" / "linux" / "fastboot"]  # fastboot
        elif system == "Darwin":  # macOS
            candidates = [self.script_dir / "bin" / "darwin" / "fastboot"]  # fastboot

        for path in candidates:  # Проверка локальных бинарников
            if path.is_file():  # Найден
                self.prepare_unix_binary(path)  # Выдаём права/подпись на Unix
                return str(path)  # Возвращаем путь

        sys_fb = shutil.which("fastboot")  # Поиск в системном PATH
        if sys_fb:  # Найден
            return sys_fb  # Возвращаем

        if system == "Linux":  # Типовые пути SDK на Linux
            fallback_linux = [
                Path.home() / "Android" / "Sdk" / "platform-tools" / "fastboot",
                Path("/opt/android-sdk/platform-tools/fastboot"),
                Path("/usr/lib/android-sdk/platform-tools/fastboot"),
                Path.home() / ".local" / "bin" / "fastboot",
            ]
            for fb_path in fallback_linux:  # Перебор путей
                if fb_path.is_file():  # Найден
                    self.prepare_unix_binary(fb_path)  # Права
                    return str(fb_path)  # Возвращаем

        if system == "Darwin":  # Типовые пути SDK/Homebrew на macOS
            fallback_macos = [
                Path("/opt/homebrew/bin/fastboot"),
                Path("/usr/local/bin/fastboot"),
                Path.home() / "Library" / "Android" / "sdk" / "platform-tools" / "fastboot",
            ]
            for fb_path in fallback_macos:  # Перебор путей
                if fb_path.is_file():  # Найден
                    self.prepare_unix_binary(fb_path)  # Права/подпись
                    return str(fb_path)  # Возвращаем

        return None  # Не найден

    def find_adb_binary(self) -> str | None:  # Поиск бинарника adb под текущую ОС
        system = platform.system()  # Имя ОС
        candidates: list[Path] = []  # Локальные кандидаты

        if system == "Windows":  # Windows
            candidates = [self.script_dir / "bin" / "windows" / "adb.exe"]  # adb.exe
        elif system == "Linux":  # Linux
            candidates = [self.script_dir / "bin" / "linux" / "adb"]  # adb
        elif system == "Darwin":  # macOS
            candidates = [self.script_dir / "bin" / "darwin" / "adb"]  # adb

        for path in candidates:  # Проверка локальных
            if path.is_file():  # Найден
                self.prepare_unix_binary(path)  # Права/подпись
                return str(path)  # Возвращаем

        sys_adb = shutil.which("adb")  # Поиск в PATH
        if sys_adb:  # Найден
            return sys_adb  # Возвращаем

        if system == "Linux":  # Запасные пути Linux
            fallback_linux = [
                Path.home() / "Android" / "Sdk" / "platform-tools" / "adb",
                Path("/opt/android-sdk/platform-tools/adb"),
                Path("/usr/lib/android-sdk/platform-tools/adb"),
                Path.home() / ".local" / "bin" / "adb",
            ]
            for adb_path in fallback_linux:  # Перебор
                if adb_path.is_file():  # Найден
                    self.prepare_unix_binary(adb_path)  # Права
                    return str(adb_path)  # Возвращаем

        if system == "Darwin":  # Запасные пути macOS
            fallback_macos = [
                Path("/opt/homebrew/bin/adb"),
                Path("/usr/local/bin/adb"),
                Path.home() / "Library" / "Android" / "sdk" / "platform-tools" / "adb",
            ]
            for adb_path in fallback_macos:  # Перебор
                if adb_path.is_file():  # Найден
                    self.prepare_unix_binary(adb_path)  # Права/подпись
                    return str(adb_path)  # Возвращаем

        return None  # Не найден

    def prepare_unix_binary(self, bin_path: Path):  # Подготовка бинарника на Linux/macOS
        if platform.system() in ("Linux", "Darwin"):  # Только Unix
            try:  # Выдача прав на выполнение
                mode = bin_path.stat().st_mode  # Текущие права
                if not (mode & stat.S_IXUSR):  # Если нет +x
                    bin_path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)  # Ставим +x
            except OSError:  # Игнорируем ошибку прав
                pass  # Ничего не делаем

            if platform.system() == "Darwin":  # Снятие карантина и ad-hoc подпись на macOS
                subprocess.run(
                    ["xattr", "-cr", str(bin_path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=10,
                    check=False,
                )
                subprocess.run(
                    ["codesign", "--force", "--sign", "-", str(bin_path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=15,
                    check=False,
                )

    def build_ui(self):  # Построение всех элементов главного окна
        main_frame = ttk.Frame(self.root, padding=12)  # Корневой отступ
        main_frame.pack(fill=tk.BOTH, expand=True)  # Размещение

        top_frame = ttk.Frame(main_frame)  # Верхняя панель статуса и кнопок
        top_frame.pack(fill=tk.X, pady=(0, 8))  # Размещение

        self.device_status_var = tk.StringVar(value=self.t["status_not_checked"])  # Переменная статуса
        ttk.Label(top_frame, textvariable=self.device_status_var, font=("", 10, "bold")).pack(side=tk.LEFT)  # Метка статуса

        btn_box = ttk.Frame(top_frame)  # Контейнер кнопок действий
        btn_box.pack(side=tk.RIGHT)  # Справа

        self.check_btn = ttk.Button(btn_box, text=self.t["btn_check"], command=self.check_device)  # Кнопка проверки
        self.check_btn.pack(side=tk.LEFT, padx=(0, 8))  # Размещение

        self.adb_boot_btn = ttk.Button(btn_box, text=self.t["btn_adb_bootloader"], command=self.reboot_to_bootloader_adb)  # Кнопка ADB -> Fastboot
        self.adb_boot_btn.pack(side=tk.LEFT, padx=(0, 8))  # Размещение
        if not self.adb_bin:  # Отключаем, если нет adb
            self.adb_boot_btn.config(state=tk.DISABLED)  # Неактивна

        self.flash_btn = ttk.Button(btn_box, text=self.t["btn_flash"], command=self.confirm_and_flash)  # Кнопка прошивки
        self.flash_btn.pack(side=tk.LEFT)  # Размещение

        rom_frame = ttk.LabelFrame(main_frame, text=self.t["rom_frame"], padding=8)  # Блок выбора папки ROM
        rom_frame.pack(fill=tk.X, pady=(0, 8))  # Размещение

        self.rom_dir_var = tk.StringVar(value="")  # Путь к папке ROM
        self.rom_dir_entry = ttk.Entry(rom_frame, textvariable=self.rom_dir_var)  # Поле ввода пути
        self.rom_dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))  # Размещение

        def _on_rom_entry_commit(_event=None):  # Применение пути из поля ввода по Enter/потере фокуса
            if self.is_busy:  # Занято
                return  # Выход
            raw = self.rom_dir_var.get().strip().strip('"')  # Очистка кавычек и пробелов
            if raw != self.rom_dir_var.get():  # Обновляем поле при изменении
                self.rom_dir_var.set(raw)  # Новое значение
            if not raw or raw == self._last_scanned_rom_dir:  # Уже сканировали
                return  # Выход
            p = Path(raw)  # Путь
            if p.is_dir():  # Если папка существует
                self.set_rom_dir(p)  # Сканируем

        self.rom_dir_entry.bind("<Return>", _on_rom_entry_commit)  # Enter
        self.rom_dir_entry.bind("<FocusOut>", _on_rom_entry_commit)  # Потеря фокуса

        self.browse_folder_btn = ttk.Button(rom_frame, text=self.t["btn_browse_folder"], command=self.choose_rom_dir)  # Кнопка обзора папки
        self.browse_folder_btn.pack(side=tk.LEFT)  # Размещение

        script_frame = ttk.LabelFrame(main_frame, text=self.t["script_frame"], padding=8)  # Блок скрипта прошивки
        script_frame.pack(fill=tk.X, pady=(0, 8))  # Размещение

        row1 = ttk.Frame(script_frame)  # Строка выбора скрипта
        row1.pack(fill=tk.X, pady=(0, 6))  # Размещение

        ttk.Label(row1, text=self.t["lbl_script"]).pack(side=tk.LEFT, padx=(0, 6))  # Подпись
        self.bat_var = tk.StringVar(value="")  # Выбранный скрипт
        self.bat_combo = ttk.Combobox(row1, textvariable=self.bat_var, state="readonly")  # Выпадающий список
        self.bat_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))  # Размещение
        self.bat_combo.bind("<<ComboboxSelected>>", self.on_bat_selected)  # Событие выбора

        self.browse_bat_btn = ttk.Button(row1, text=self.t["btn_browse_bat"], command=self.choose_bat_file)  # Кнопка выбора файла
        self.browse_bat_btn.pack(side=tk.LEFT)  # Размещение

        row2 = ttk.Frame(script_frame)  # Строка с определённым кодовым именем
        row2.pack(fill=tk.X)  # Размещение

        self.detected_product_var = tk.StringVar(value=self.t["prod_none"])  # Текст codename
        ttk.Label(row2, textvariable=self.detected_product_var, font=("", 9, "bold")).pack(side=tk.LEFT)  # Метка

        opts_frame = ttk.LabelFrame(main_frame, text=self.t["opts_frame"], padding=8)  # Блок проверок
        opts_frame.pack(fill=tk.X, pady=(0, 8))  # Размещение

        self.check_anti_var = tk.BooleanVar(value=True)  # Флаг проверки antirollback
        self.anti_chk = ttk.Checkbutton(opts_frame, text=self.t["chk_anti"], variable=self.check_anti_var)  # Чекбокс
        self.anti_chk.pack(side=tk.LEFT)  # Размещение

        prog_row = ttk.Frame(main_frame)  # Строка прогрессбара и процентов
        prog_row.pack(fill=tk.X, pady=(0, 4))  # Размещение

        self.progress_bar = ttk.Progressbar(prog_row, mode="determinate", maximum=100)  # Шкала прогресса
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))  # Размещение

        self.percent_var = tk.StringVar(value="0%")  # Проценты
        ttk.Label(prog_row, textvariable=self.percent_var, width=6, anchor="e", font=("", 9, "bold")).pack(side=tk.RIGHT)  # Метка %

        self.progress_var = tk.StringVar(value=self.t["prog_idle"])  # Текст текущего шага/чанка
        ttk.Label(main_frame, textvariable=self.progress_var).pack(fill=tk.X, pady=(0, 8))  # Метка статуса

        log_frame = ttk.LabelFrame(main_frame, text=self.t["log_frame"], padding=6)  # Блок лога
        log_frame.pack(fill=tk.BOTH, expand=True)  # Размещение

        log_top = ttk.Frame(log_frame)  # Панель над логом
        log_top.pack(fill=tk.X, pady=(0, 4))  # Размещение

        self.clear_logs_btn = ttk.Button(log_top, text=self.t["btn_clear_logs"], command=self.clear_log_files)  # Кнопка очистки логов
        self.clear_logs_btn.pack(side=tk.RIGHT)  # Справа

        log_body = ttk.Frame(log_frame)  # Контейнер текста и скроллбара
        log_body.pack(fill=tk.BOTH, expand=True)  # Размещение

        log_scroll = ttk.Scrollbar(log_body)  # Вертикальный скроллбар
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)  # Справа

        self.log_text = tk.Text(log_body, height=13, state=tk.DISABLED, yscrollcommand=log_scroll.set)  # Текстовое поле лога
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)  # Размещение
        log_scroll.config(command=self.log_text.yview)  # Привязка скролла

    def set_rom_dir(self, rom_dir: Path):  # Установка папки ROM и сканирование скриптов
        clean_path = str(rom_dir)  # Строковый путь
        self._last_scanned_rom_dir = clean_path  # Запоминаем путь
        self.rom_dir_var.set(clean_path)  # Обновляем поле
        self.log(self.t["log_sel_dir"].format(path=rom_dir))  # Лог
        self.scan_flash_scripts(rom_dir)  # Поиск .bat/.sh

    def scan_flash_scripts(self, rom_dir: Path):  # Поиск скриптов прошивки в папке ROM
        unix_host = platform.system() in ("Linux", "Darwin")  # Приоритет ОС
        patterns = ("*.sh", "*.bat") if unix_host else ("*.bat", "*.sh")  # Порядок поиска

        found_map: dict[str, Path] = {}  # Дедупликация по имени
        for pat in patterns:  # По шаблонам
            for p in sorted(rom_dir.glob(pat), key=lambda item: item.name.lower()):  # Сортировка
                found_map.setdefault(p.name.lower(), p)  # Сохраняем

        found = sorted(found_map.values(), key=lambda p: p.name.lower())  # Итоговый список
        self.script_files = found  # Сохраняем в состоянии
        names = [p.name for p in found]  # Имена для комбобокса
        self.bat_combo["values"] = names  # Заполняем список

        if not found:  # Скриптов нет
            self.bat_var.set("")  # Очищаем выбор
            self.detected_product_var.set(self.t["prod_no_bats"])  # Статус
            self.log(self.t["log_no_bats"])  # Лог
            return  # Выход

        preferred_names = ("flash_all.sh", "flash_all.bat") if unix_host else ("flash_all.bat", "flash_all.sh")  # Предпочтительный скрипт
        preferred = next((p for pref in preferred_names for p in found if p.name.lower() == pref), found[0])  # Выбор по умолчанию
        self.bat_var.set(preferred.name)  # Устанавливаем в комбобокс
        self.sync_product_from_script(preferred)  # Определяем codename

    def sync_product_from_script(self, script_path: Path):  # Обновление метки codename по выбранному скрипту
        detected = extract_expected_product_from_script(script_path)  # Парсим codename
        if detected:  # Найден
            self.detected_product_var.set(self.t["prod_found"].format(bat=script_path.name, prod=detected))  # UI
            self.log(self.t["log_prod_detected"].format(bat=script_path.name, prod=detected))  # Лог
        else:  # Не найден
            self.detected_product_var.set(self.t["prod_missing"].format(bat=script_path.name))  # UI
            self.log(self.t["log_prod_missing"].format(bat=script_path.name))  # Лог

    def on_bat_selected(self, _event=None):  # Обработчик выбора скрипта в комбобоксе
        script = self.get_selected_script_path()  # Получаем Path
        if script:  # Если найден
            self.sync_product_from_script(script)  # Обновляем codename

    def choose_bat_file(self):  # Диалог ручного выбора .bat/.sh
        start_dir = self.rom_dir_var.get().strip().strip('"') or str(self.script_dir)  # Стартовая папка
        selected = filedialog.askopenfilename(  # Открываем диалог
            title=self.t["file_choose_bat"],
            initialdir=start_dir,
            filetypes=[
                (self.t["ft_scripts"], "*.bat *.sh"),
                (self.t["ft_bat"], "*.bat"),
                (self.t["ft_sh"], "*.sh"),
                (self.t["ft_all"], "*.*"),
            ],
        )
        if selected:  # Если файл выбран
            p = Path(selected)  # Path
            if p not in self.script_files:  # Добавляем в список при необходимости
                self.script_files.append(p)  # Список
                current_vals = list(self.bat_combo["values"])  # Текущие значения
                current_vals.append(p.name)  # Добавляем имя
                self.bat_combo["values"] = current_vals  # Обновляем комбобокс
            self.bat_var.set(p.name)  # Выбираем
            self.sync_product_from_script(p)  # Синхронизируем codename

    def get_selected_script_path(self) -> Path | None:  # Получение Path текущего выбранного скрипта
        chosen_name = self.bat_var.get().strip()  # Имя
        if not chosen_name:  # Пусто
            return None  # Нет скрипта
        for p in self.script_files:  # Ищем в найденных
            if p.name == chosen_name:  # Совпадение
                return p  # Возвращаем
        rom_dir = Path(self.rom_dir_var.get().strip().strip('"'))  # Запасной путь в ROM
        candidate = rom_dir / chosen_name  # Кандидат
        return candidate if candidate.is_file() else None  # Проверка существования

    def choose_rom_dir(self):  # Диалог выбора папки прошивки
        start_dir = self.rom_dir_var.get().strip().strip('"') or str(self.script_dir)  # Стартовая папка
        selected = filedialog.askdirectory(title=self.t["file_choose_rom"], initialdir=start_dir)  # Диалог
        if selected:  # Если выбрано
            self.set_rom_dir(Path(selected))  # Применяем

    def log(self, message: str):  # Потокобезопасный вывод в файл и текстовое поле лога
        self._write_log_file(message)  # Пишем в файл

        def _append():  # Обновление UI в главном потоке
            self.log_text.config(state=tk.NORMAL)  # Разрешаем редактирование
            self.log_text.insert(tk.END, message + "\n")  # Добавляем строку
            self.log_text.see(tk.END)  # Автопрокрутка вниз
            self.log_text.config(state=tk.DISABLED)  # Блокируем редактирование

        self.root.after(0, _append)  # Планируем в Tk

    def set_progress(self, text: str, percent: float | None = None):  # Обновление строки статуса и шкалы прогресса
        def _update():  # Выполнение в главном потоке
            self.progress_var.set(text)  # Текст
            if percent is not None:  # Если задан процент
                clamped = max(0.0, min(100.0, percent))  # Ограничение 0..100
                self.progress_bar["value"] = clamped  # Значение шкалы
                self.percent_var.set(f"{int(round(clamped))}%")  # Текст %

        self.root.after(0, _update)  # Планируем в Tk

    def set_busy(self, busy: bool):  # Включение/отключение контролов во время операций
        def _apply():  # Выполнение в главном потоке
            self.is_busy = busy  # Флаг
            state = tk.DISABLED if busy else tk.NORMAL  # Состояние
            self.check_btn.config(state=state)  # Кнопка проверки
            self.adb_boot_btn.config(state=(tk.DISABLED if (busy or not self.adb_bin) else tk.NORMAL))  # Кнопка ADB
            self.flash_btn.config(state=state)  # Кнопка прошивки
            if hasattr(self, "clear_logs_btn"):  # Очистка логов
                self.clear_logs_btn.config(state=state)  # Состояние
            if hasattr(self, "rom_dir_entry"):  # Поле ROM
                self.rom_dir_entry.config(state=state)  # Состояние
            self.browse_folder_btn.config(state=state)  # Обзор папки
            self.browse_bat_btn.config(state=state)  # Обзор скрипта
            if hasattr(self, "bat_combo"):  # Комбобокс скрипта
                self.bat_combo.config(state=(tk.DISABLED if busy else "readonly"))  # Состояние
            if hasattr(self, "anti_chk"):  # Чекбокс antirollback
                self.anti_chk.config(state=state)  # Состояние

        self.root.after(0, _apply)  # Планируем в Tk

    def _startupinfo(self):  # Скрытие консольного окна subprocess на Windows
        if platform.system() == "Windows":  # Только Windows
            si = subprocess.STARTUPINFO()  # Структура запуска
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW  # Скрыть окно
            return si  # Возвращаем
        return None  # На Unix не нужно

    def run_fastboot(  # Запуск fastboot с опциональным потоковым чтением строк
        self,
        args: list[str],
        timeout: int | None = None,
        on_line=None,
    ) -> subprocess.CompletedProcess:
        if on_line is None:  # Обычный режим без стриминга
            return subprocess.run(
                [self.fastboot_bin, *args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                startupinfo=self._startupinfo(),
            )

        proc = subprocess.Popen(  # Потоковый запуск
            [self.fastboot_bin, *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            startupinfo=self._startupinfo(),
        )

        collected: list[str] = []  # Собранные строки вывода
        timed_out = False  # Флаг таймаута

        def _watch_timeout():  # Убивает процесс при превышении timeout
            nonlocal timed_out  # Доступ к флагу
            timed_out = True  # Отмечаем таймаут
            try:  # Завершение процесса
                proc.kill()  # Убить
            except OSError:  # Игнорируем ошибку
                pass  # Ничего не делаем

        timer = None  # Таймер таймаута
        if timeout is not None and timeout > 0:  # Запускаем таймер
            timer = threading.Timer(timeout, _watch_timeout)  # Поток таймера
            timer.daemon = True  # Фоновый
            timer.start()  # Старт

        try:  # Чтение stdout построчно
            if proc.stdout is not None:  # Поток открыт
                for raw_line in proc.stdout:  # Итерация по строкам
                    clean_line = raw_line.rstrip("\r\n")  # Убираем переводы строк
                    if clean_line.strip():  # Непустая строка
                        collected.append(clean_line)  # Сохраняем
                        on_line(clean_line)  # Передаём колбэку
            proc.wait()  # Ждём завершения
        finally:  # Всегда отменяем таймер
            if timer is not None:  # Если был создан
                timer.cancel()  # Отмена

        if timed_out:  # Если сработал таймаут
            raise subprocess.TimeoutExpired([self.fastboot_bin, *args], timeout=timeout or 0)  # Исключение

        joined_out = "\n".join(collected)  # Склеенный вывод
        return subprocess.CompletedProcess(  # Имитация CompletedProcess
            [self.fastboot_bin, *args],
            returncode=proc.returncode if proc.returncode is not None else 1,
            stdout=joined_out,
            stderr="",
        )

    def get_bootloader_status(self) -> tuple[str, str]:  # Определение состояния загрузчика (unlocked/locked/unknown)
        raw_parts: list[str] = []  # Сырые значения переменных
        for var_name in ("unlocked", "secure"):  # Проверяем unlocked и secure
            val = self.get_fastboot_var(var_name)  # Запрос переменной
            if val:  # Если не пусто
                raw_parts.append(f"{var_name}={val}")  # Сохраняем
            low = val.strip().lower()  # Нормализация
            if var_name == "unlocked":  # Проверка unlocked
                if low in ("yes", "true", "1"):  # Разблокирован
                    return "unlocked", ", ".join(raw_parts)  # Возвращаем
                if low in ("no", "false", "0"):  # Заблокирован
                    return "locked", ", ".join(raw_parts)  # Возвращаем
            elif var_name == "secure":  # Проверка secure
                if low in ("yes", "true", "1"):  # Заблокирован
                    return "locked", ", ".join(raw_parts)  # Возвращаем
                if low in ("no", "false", "0"):  # Разблокирован
                    return "unlocked", ", ".join(raw_parts)  # Возвращаем
        return "unknown", (", ".join(raw_parts) if raw_parts else "none")  # Неизвестно

    def get_fastboot_var(self, var_name: str) -> str:  # Запрос одной переменной fastboot getvar
        res = self.run_fastboot(["getvar", var_name], timeout=10)  # Запуск команды
        combined = (res.stdout or "") + "\n" + (res.stderr or "")  # Объединяем потоки
        pattern = re.compile(rf"^{re.escape(var_name)}:\s*(.+)$", re.IGNORECASE | re.MULTILINE)  # Регулярка
        for line in combined.splitlines():  # Перебор строк
            m = pattern.match(line.strip())  # Совпадение
            if m:  # Найдено
                val = m.group(1).strip()  # Значение
                if val.lower() != "finished":  # Игнорируем finished
                    return val  # Возвращаем
        return ""  # Не найдено

    def get_connected_fastboot_devices(self) -> list[str]:  # Список серийников в режиме fastboot
        dev_res = self.run_fastboot(["devices"], timeout=10)  # Запуск fastboot devices
        return [  # Фильтрация строк
            line.split()[0]
            for line in dev_res.stdout.splitlines()
            if line.strip() and ("\tfastboot" in line or (len(line.split()) >= 2 and line.split()[1] == "fastboot"))
        ]

    def run_adb(self, args: list[str], timeout: int = 15) -> subprocess.CompletedProcess:  # Запуск команды adb
        return subprocess.run(  # Синхронный запуск
            [self.adb_bin, *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            startupinfo=self._startupinfo(),
        )

    def get_connected_adb_devices(self) -> list[tuple[str, str]]:  # Список (serial, state) из adb devices
        res = self.run_adb(["devices"], timeout=10)  # Запуск
        out = (res.stdout or "") + "\n" + (res.stderr or "")  # Вывод
        devices: list[tuple[str, str]] = []  # Результат
        for raw in out.splitlines():  # Строки
            line = raw.strip()  # Очистка
            if not line or line.lower().startswith("list of devices attached"):  # Заголовок/пусто
                continue  # Пропуск
            parts = line.split()  # Токены
            if len(parts) >= 2:  # Серийник и статус
                devices.append((parts[0], parts[1].lower()))  # Добавляем
        return devices  # Возвращаем

    def reboot_to_bootloader_adb(self):  # Запуск перевода телефона в fastboot через ADB
        if self.is_busy:  # Занято
            return  # Выход
        if not self.adb_bin:  # Нет adb
            messagebox.showerror(self.t["dlg_err_title"], self.t["dlg_no_adb"])  # Ошибка
            return  # Выход

        self.set_busy(True)  # Блокируем UI
        self.set_progress(self.t["prog_adb_reboot"])  # Статус
        threading.Thread(target=self._adb_reboot_bootloader_worker, daemon=True).start()  # Фоновый поток

    def _adb_reboot_bootloader_worker(self):  # Рабочий поток перезагрузки в bootloader через ADB
        try:  # Выполнение с гарантированным снятием busy
            devices = self.get_connected_adb_devices()  # Список ADB-устройств
            if not devices:  # Нет устройств
                self.log(self.t["log_adb_no_dev"])  # Лог
                self.set_progress(self.t["prog_adb_no_dev"])  # Прогресс
                return  # Выход

            serial, state = devices[0]  # Берём первое устройство
            if state == "unauthorized":  # Не авторизовано
                self.log(self.t["log_adb_unauth"].format(serial=serial))  # Лог
                self.set_progress(self.t["prog_adb_unauth"])  # Прогресс
                return  # Выход

            if state != "device":  # Другое состояние (offline и т.д.)
                self.log(f"[ОШИБКА] Устройство ({serial}) в состоянии '{state}', команда 'adb reboot bootloader' не выполнена.")  # Лог
                self.set_progress(self.t["prog_adb_err"])  # Прогресс
                return  # Выход

            self.log(self.t["log_adb_sending"].format(serial=serial))  # Лог отправки
            res = self.run_adb(["-s", serial, "reboot", "bootloader"], timeout=20)  # Команда
            combined = ((res.stdout or "") + "\n" + (res.stderr or "")).strip()  # Вывод
            for line in combined.splitlines():  # Печатаем вывод в лог
                if line.strip():  # Непусто
                    self.log(f"    {line.strip()}")  # Строка

            if res.returncode != 0:  # Ошибка команды
                self.log(self.t["log_adb_fail"].format(code=res.returncode))  # Лог
                self.set_progress(self.t["prog_adb_err"])  # Прогресс
                return  # Выход

            self.log(self.t["log_adb_sent"].format(serial=serial))  # Успех
            self.set_progress(self.t["prog_idle"])  # Возврат в ожидание
        except subprocess.TimeoutExpired:  # Таймаут
            self.log("[ОШИБКА] Таймаут при выполнении 'adb reboot bootloader'.")  # Лог
            self.set_progress(self.t["prog_adb_err"])  # Прогресс
        except OSError as exc:  # Ошибка запуска adb
            self.log(f"[ОШИБКА] Не удалось запустить adb: {exc}")  # Лог
            self.set_progress(self.t["prog_adb_err"])  # Прогресс
        finally:  # Снимаем busy
            self.set_busy(False)  # Разблокировка

    def check_device(self):  # Запуск проверки подключённого устройства
        if not self.fastboot_bin or self.is_busy:  # Не готово
            return  # Выход
        self.set_busy(True)  # Блокируем UI
        self.device_status_var.set(self.t["status_checking"])  # Статус проверки
        threading.Thread(target=self._check_worker, daemon=True).start()  # Фоновый поток

    def _check_worker(self):  # Рабочий поток проверки устройства и совместимости
        try:  # Гарантия разблокировки UI
            devices = self.get_connected_fastboot_devices()  # Список устройств
            if not devices:  # Не найдено
                self.root.after(0, lambda: self.device_status_var.set(self.t["status_not_found"]))  # Статус
                self.log(self.t["log_no_dev"])  # Лог
                return  # Выход

            serial = devices[0]  # Серийный номер
            product = self.get_fastboot_var("product")  # Кодовое имя устройства
            anti = self.get_fastboot_var("anti") or "0"  # Antirollback устройства
            bl_status, bl_raw = self.get_bootloader_status()  # Статус загрузчика

            status_text = self.t["status_line_bl"].format(  # Строка статуса
                serial=serial,
                product=product or "?",
                anti=anti,
                bl=bl_status,
            )
            self.root.after(0, lambda: self.device_status_var.set(status_text))  # Обновляем UI
            self.log(  # Подробный лог
                self.t["log_dev_info_bl"].format(
                    serial=serial,
                    product=product,
                    anti=anti,
                    bl=bl_status,
                    bl_raw=bl_raw,
                )
            )
            if bl_status == "locked":  # Предупреждение о заблокированном BL
                self.log(self.t["log_bl_locked_warn"].format(bl=bl_status))  # Лог

            script_path = self.get_selected_script_path()  # Выбранный скрипт
            expected_prod = extract_expected_product_from_script(script_path) if script_path else ""  # Ожидаемый codename

            if script_path:  # Сверка модели
                if not expected_prod:  # Не определён
                    self.log(self.t["log_prod_no_bat"])  # Лог
                elif product.strip().lower() != expected_prod.lower():  # Не совпадает
                    self.log(self.t["log_prod_mismatch"].format(dev=product, bat=script_path.name, exp=expected_prod))  # Лог
                else:  # Совпадает
                    self.log(self.t["log_prod_ok"].format(exp=expected_prod))  # Лог

            rom_dir = Path(self.rom_dir_var.get().strip().strip('"'))  # Папка ROM
            images_dir = rom_dir / "images"  # Папка images

            pkg_anti, anti_src = resolve_package_anti_version(images_dir, script_path)  # Anti пакета
            has_package_anti = anti_src != "default"  # Есть ли явный источник anti
            if has_package_anti and pkg_anti.isdigit() and anti.isdigit() and int(anti) > int(pkg_anti):  # Понижение
                self.log(self.t["log_anti_warn"].format(dev=anti, pkg=pkg_anti, src=anti_src))  # Предупреждение
            elif has_package_anti and self.check_anti_var.get():  # Проверка пройдена
                self.log(self.t["log_anti_ok"].format(dev=anti, pkg=pkg_anti, src=anti_src))  # ОК
        finally:  # Снимаем busy
            self.set_busy(False)  # Разблокировка

    def _ask_anti_override_sync(self, dev_anti: str, pkg_anti: str, anti_src: str) -> bool:  # Синхронный запрос обхода antirollback из потока
        done = threading.Event()  # Событие ожидания ответа
        holder = {"proceed": False}  # Ответ пользователя

        def _prompt():  # Показ диалога в главном потоке
            try:  # Гарантия установки done
                holder["proceed"] = messagebox.askyesno(
                    self.t["dlg_anti_warn_title"],
                    self.t["dlg_anti_warn_body"].format(dev=dev_anti, pkg=pkg_anti, src=anti_src),
                    icon=messagebox.WARNING,
                    default=messagebox.NO,
                )
            finally:  # Сигнал завершения
                done.set()  # Разбудить рабочий поток

        self.root.after(0, _prompt)  # Вызов в Tk
        done.wait()  # Ожидание
        return holder["proceed"]  # Результат

    def show_flash_confirmation_dialog(self, bat_name: str, expected_prod: str, is_clean: bool, has_lock: bool) -> bool:  # Модальное окно подтверждения прошивки
        result = {"confirmed": False}  # Флаг подтверждения

        dlg = tk.Toplevel(self.root)  # Дочернее окно
        dlg.title(self.t["dlg_confirm_title"])  # Заголовок
        dlg.geometry("580x330")  # Размер
        dlg.minsize(500, 280)  # Минимум
        dlg.transient(self.root)  # Поверх родителя
        dlg.grab_set()  # Модальность

        outer = ttk.Frame(dlg, padding=14)  # Контейнер
        outer.pack(fill=tk.BOTH, expand=True)  # Размещение

        ttk.Label(outer, text=self.t["dlg_confirm_header"], font=("", 11, "bold")).pack(anchor=tk.W, pady=(0, 8))  # Заголовок

        box = tk.Text(  # Текстовое поле с цветными предупреждениями
            outer,
            height=9,
            wrap=tk.WORD,
            relief=tk.SOLID,
            borderwidth=1,
            padx=10,
            pady=8,
            font=("", 10),
        )
        box.pack(fill=tk.BOTH, expand=True, pady=(0, 12))  # Размещение

        box.tag_configure("meta", foreground="#222222", font=("", 10))  # Обычный текст
        box.tag_configure("warn_orange", foreground="#E65100", font=("", 10, "bold"))  # Оранжевое предупреждение
        box.tag_configure("info_blue", foreground="#1565C0", font=("", 10, "bold"))  # Синяя подсказка
        box.tag_configure("danger_red", foreground="#D32F2F", font=("", 10, "bold"))  # Красная опасность

        box.insert(tk.END, self.t["dlg_meta_script"].format(bat=bat_name) + "\n", "meta")  # Скрипт
        box.insert(tk.END, self.t["dlg_meta_prod"].format(prod=expected_prod) + "\n\n", "meta")  # Модель

        if is_clean:  # Чистая прошивка
            box.insert(tk.END, self.t["wipe_clean_prefix"], "warn_orange")  # Префикс
            box.insert(tk.END, self.t["wipe_clean_highlight"], "warn_orange")  # Выделение
            box.insert(tk.END, self.t["wipe_clean_suffix"] + "\n\n", "meta")  # Пояснение
        else:  # Сохранение данных
            box.insert(tk.END, self.t["wipe_keep_prefix"], "info_blue")  # Префикс
            box.insert(tk.END, self.t["wipe_keep_highlight"], "info_blue")  # Выделение
            box.insert(tk.END, self.t["wipe_keep_suffix"] + "\n\n", "meta")  # Пояснение

        if has_lock:  # Есть блокировка загрузчика
            box.insert(tk.END, self.t["lock_yes_prefix"], "danger_red")  # Префикс
            box.insert(tk.END, self.t["lock_yes_highlight"], "danger_red")  # Выделение
            box.insert(tk.END, self.t["lock_yes_suffix"] + "\n\n", "danger_red")  # Пояснение

        box.insert(tk.END, self.t["dlg_cable_warn"], "danger_red")  # Предупреждение о кабеле
        box.config(state=tk.DISABLED)  # Только чтение

        btn_row = ttk.Frame(outer)  # Панель кнопок
        btn_row.pack(fill=tk.X)  # Размещение

        def _on_yes():  # Подтверждено
            result["confirmed"] = True  # Флаг
            dlg.destroy()  # Закрыть

        def _on_no():  # Отменено
            result["confirmed"] = False  # Флаг
            dlg.destroy()  # Закрыть

        dlg.protocol("WM_DELETE_WINDOW", _on_no)  # Закрытие крестиком = отмена
        ttk.Button(btn_row, text=self.t["btn_cancel_flash"], command=_on_no).pack(side=tk.RIGHT)  # Отмена
        ttk.Button(btn_row, text=self.t["btn_yes_flash"], command=_on_yes).pack(side=tk.RIGHT, padx=(0, 8))  # Да

        dlg.update_idletasks()  # Пересчёт размеров
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - dlg.winfo_width()) // 2)  # Центрирование X
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - dlg.winfo_height()) // 2)  # Центрирование Y
        dlg.geometry(f"+{x}+{y}")  # Позиция окна

        self.root.wait_window(dlg)  # Ожидание закрытия
        return result["confirmed"]  # Возвращаем выбор

    def confirm_and_flash(self):  # Валидация перед прошивкой и запуск потока прошивки
        if self.is_busy:  # Занято
            return  # Выход
        if not self.fastboot_bin:  # Нет fastboot
            messagebox.showerror(self.t["dlg_err_title"], self.t["dlg_no_fb"])  # Ошибка
            return  # Выход

        rom_dir = Path(self.rom_dir_var.get().strip().strip('"'))  # Папка ROM
        images_dir = rom_dir / "images"  # Папка images
        if not images_dir.is_dir():  # Не найдена
            messagebox.showerror(self.t["dlg_err_title"], self.t["dlg_no_images"].format(path=images_dir))  # Ошибка
            return  # Выход

        script_path = self.get_selected_script_path()  # Скрипт
        if not script_path or not script_path.is_file():  # Не выбран
            messagebox.showerror(self.t["dlg_err_title"], self.t["dlg_no_bat"])  # Ошибка
            return  # Выход

        expected_prod = extract_expected_product_from_script(script_path)  # Ожидаемая модель
        if not expected_prod:  # Не найдена
            messagebox.showerror(
                self.t["dlg_model_err_title"],
                self.t["dlg_no_prod_in_bat"].format(bat=script_path.name),
            )
            return  # Выход

        is_clean, has_lock = inspect_script_safety_flags(script_path)  # Флаги безопасности
        ok = self.show_flash_confirmation_dialog(script_path.name, expected_prod, is_clean, has_lock)  # Подтверждение
        if not ok:  # Отмена
            return  # Выход

        self.set_busy(True)  # Блокируем UI
        self.set_progress(self.t["prog_prep"], percent=0)  # Сброс прогресса
        threading.Thread(  # Запуск прошивки в фоне
            target=self._flash_worker,
            args=(rom_dir, images_dir, script_path, expected_prod),
            daemon=True,
        ).start()

    @staticmethod
    def _is_lock_step(args: list[str]) -> bool:  # Проверка, является ли шаг блокировкой загрузчика
        low = [a.lower() for a in args]  # Нижний регистр
        return low[:2] == ["oem", "lock"] or low[:2] == ["flashing", "lock"]  # Сравнение

    def _flash_worker(self, rom_dir: Path, images_dir: Path, script_path: Path, expected_prod: str):  # Основной цикл прошивки
        if not self._ensure_session_log_file():  # Гарантируем файл лога
            self.log_file_path = self._create_session_log_file()  # Повторная попытка
        try:  # Гарантия снятия busy
            self.log("=================================================================")  # Разделитель
            self.log(self.t["log_start"].format(bat=script_path.name, rom=rom_dir))  # Старт

            if not self.get_connected_fastboot_devices():  # Проверка устройства
                self.log(self.t["log_no_dev"])  # Лог
                self.set_progress(self.t["prog_no_dev"], percent=0)  # Прогресс
                return  # Выход

            product = self.get_fastboot_var("product")  # Модель устройства
            if product.strip().lower() != expected_prod.lower():  # Сверка модели
                self.log(self.t["log_flash_cancel_mismatch"].format(dev=product, exp=expected_prod))  # Лог
                self.set_progress(self.t["prog_mismatch"], percent=0)  # Прогресс
                self.root.after(  # Диалог ошибки
                    0,
                    lambda: messagebox.showerror(
                        self.t["dlg_mismatch_title"],
                        self.t["dlg_mismatch_body"].format(dev=product or "?", bat=script_path.name, exp=expected_prod),
                    ),
                )
                return  # Выход

            anti = self.get_fastboot_var("anti") or "0"  # Anti устройства
            pkg_anti_str, anti_src = resolve_package_anti_version(images_dir, script_path)  # Anti пакета
            if anti.isdigit() and pkg_anti_str.isdigit() and int(anti) > int(pkg_anti_str):  # Обнаружен даунгрейд anti
                if self.check_anti_var.get():  # Строгая блокировка
                    self.log(self.t["log_flash_anti_err"].format(dev=anti, pkg=pkg_anti_str, src=anti_src))  # Лог
                    self.set_progress(self.t["prog_anti_err"], percent=0)  # Прогресс
                    self.root.after(  # Диалог блокировки
                        0,
                        lambda d=anti, p=pkg_anti_str, s=anti_src: messagebox.showerror(
                            self.t["dlg_anti_block_title"],
                            self.t["dlg_anti_block_body"].format(dev=d, pkg=p, src=s),
                        ),
                    )
                    return  # Выход

                self.log(self.t["log_anti_warn"].format(dev=anti, pkg=pkg_anti_str, src=anti_src))  # Предупреждение
                if not self._ask_anti_override_sync(anti, pkg_anti_str, anti_src):  # Запрос обхода
                    self.log(self.t["log_flash_anti_cancel"].format(dev=anti, pkg=pkg_anti_str, src=anti_src))  # Отмена
                    self.set_progress(self.t["prog_anti_cancel"], percent=0)  # Прогресс
                    return  # Выход
                self.log(self.t["log_flash_anti_override"].format(dev=anti, pkg=pkg_anti_str, src=anti_src))  # Подтверждён обход

            steps = parse_script_flash_steps(script_path, rom_dir)  # Парсим команды скрипта
            if not steps:  # Пусто
                self.log(self.t["log_empty_cmds"])  # Лог
                self.set_progress(self.t["prog_empty_cmds"], percent=0)  # Прогресс
                return  # Выход

            total = len(steps)  # Общее число шагов

            for idx, (label, args, required_file) in enumerate(steps, start=1):  # Выполнение шагов
                if args[0] == "flash" and len(args) >= 3:  # Проверка наличия образа перед flash
                    raw_img_path = Path(args[2])  # Путь из скрипта
                    resolved_img = resolve_existing_file_case_insensitive(raw_img_path)  # Поиск файла
                    if resolved_img is None:  # Не найден
                        if required_file:  # Обязательный файл
                            self.log(self.t["log_missing_img"].format(path=raw_img_path))  # Лог
                            self.set_progress(
                                self.t["prog_missing_img"].format(name=raw_img_path.name),
                                percent=((idx - 1) / total) * 100,
                            )
                            return  # Прерываем прошивку
                        self.log(self.t["log_skip_opt"].format(name=raw_img_path.name))  # Пропуск опционального
                        continue  # Следующий шаг
                    args = [args[0], args[1], str(resolved_img)]  # Подставляем найденный путь

                prev_was_lock = idx > 1 and self._is_lock_step(steps[idx - 2][1])  # Был ли предыдущий шаг блокировкой
                if args and args[0].lower() == "reboot" and prev_was_lock:  # Умный пропуск reboot после lock
                    time.sleep(2.5)  # Ждём реакцию устройства
                    still_in_fastboot = False  # Флаг удержания в fastboot
                    for _ in range(6):  # Опрос до ~7 сек
                        if self.get_connected_fastboot_devices():  # Ещё в fastboot
                            still_in_fastboot = True  # Да
                            break  # Выход
                        time.sleep(1.2)  # Пауза

                    if not still_in_fastboot:  # Уже перезагрузился сам
                        pct_done = (idx / total) * 100.0  # Процент шага
                        self.log(self.t["log_skip_reboot_after_lock"])  # Лог
                        self.set_progress(self.t["prog_step_run"].format(idx=idx, total=total, label=label), percent=pct_done)  # Прогресс
                        continue  # Пропускаем reboot

                pct = ((idx - 1) / total) * 100.0  # Базовый процент шага
                self.set_progress(self.t["prog_step_run"].format(idx=idx, total=total, label=label), percent=pct)  # Статус шага
                self.log(self.t["log_step_cmd"].format(idx=idx, total=total, label=label, args=" ".join(args)))  # Лог команды

                step_start = ((idx - 1) / total) * 100.0  # Начало шага в %
                step_span = 100.0 / total  # Ширина шага в %
                last_step_pct = step_start  # Текущий % внутри шага
                current_chunk = ""  # Текущий чанк вида "cur/total"
                current_chunk_size = ""  # Форматированный размер текущего чанка
                total_chunk_kb = 0.0  # Накопленный объём чанков в KB
                seen_chunks: set[str] = set()  # Учтённые номера чанков (защита от дублей)
                chunk_re = re.compile(r"\b(\d+)\s*/\s*(\d+)\b")  # Регулярка номера чанка
                size_re = re.compile(r"\(\s*(\d+(?:\.\d+)?)\s*(B|KB|MB|GB)\s*\)", re.IGNORECASE)  # Регулярка размера чанка

                def _fmt_kb(kb: float) -> str:  # Форматирование KB в GB / MB / KB
                    if kb >= 1024 * 1024:  # Гигабайты
                        return f"{kb / (1024 * 1024):.2f} GB"  # Строка GB
                    if kb >= 1024:  # Мегабайты
                        return f"{kb / 1024:.1f} MB"  # Строка MB
                    return f"{kb:.0f} KB"  # Строка KB

                def _on_stream_line(  # Обработчик каждой строки вывода fastboot
                    line: str,
                    _idx=idx,
                    _total=total,
                    _label=label,
                    _start=step_start,
                    _span=step_span,
                ):
                    nonlocal last_step_pct, current_chunk, current_chunk_size, total_chunk_kb  # Переменные шага
                    clean = line.strip()  # Очищенная строка
                    low = clean.lower()  # Нижний регистр
                    is_fetch = is_super_fetch_noise(clean) or bool(re.search(r"\bfetch\b", low))  # Фильтр шума fetch

                    if is_fetch:  # Пропускаем шум fetch
                        return  # Выход

                    self.log(f"    {line}")  # Пишем строку fastboot в лог

                    m_chunk = chunk_re.search(clean)  # Ищем номер чанка
                    if m_chunk:  # Найден
                        cur = int(m_chunk.group(1))  # Текущий чанк
                        chunks = int(m_chunk.group(2))  # Всего чанков
                        if chunks > 0 and 1 <= cur <= chunks:  # Валидный диапазон
                            current_chunk = f"{cur}/{chunks}"  # Формируем тег
                            phase_offset = 0.5 if "sending" in low else 1.0  # Половина шага при отправке
                            frac = ((cur - 1) + phase_offset) / chunks  # Доля шага
                            cur_pct = max(last_step_pct, _start + _span * min(1.0, frac))  # Монотонный рост %
                            last_step_pct = cur_pct  # Сохраняем

                    m_size = size_re.search(clean)  # Ищем размер чанка в скобках
                    if m_size and "sending" in low:  # Только при отправке чанка
                        val = float(m_size.group(1))  # Число
                        unit = m_size.group(2).upper()  # Единица измерения
                        mult = {"B": 1 / 1024, "KB": 1.0, "MB": 1024.0, "GB": 1024.0 * 1024.0}[unit]  # Перевод в KB
                        kb = val * mult  # Объём в KB
                        current_chunk_size = _fmt_kb(kb)  # Строка размера
                        if current_chunk and current_chunk not in seen_chunks:  # Учитываем чанк один раз
                            seen_chunks.add(current_chunk)  # Отмечаем
                            total_chunk_kb += kb  # Суммируем

                    if "sending" in low or "writing" in low or "erasing" in low:  # Обновляем прогресс на ключевых строках
                        parts = [p for p in (current_chunk, current_chunk_size) if p]  # Части тега
                        chunk_tag = f" [{', '.join(parts)}]" if parts else ""  # Итоговый тег
                        self.set_progress(
                            f"[{_idx}/{_total}] {_label}{chunk_tag}: {clean}",
                            percent=last_step_pct,
                        )

                op = args[0].lower() if args else ""  # Операция
                part = args[1].lower() if len(args) > 1 else ""  # Раздел
                if op == "reboot":  # Таймаут перезагрузки
                    step_timeout = 20  # 20 сек
                elif op == "flash" and part == "super":  # Таймаут для super
                    step_timeout = 1200  # 20 мин
                else:  # Обычный таймаут
                    step_timeout = 600  # 10 мин

                res = self.run_fastboot(args, timeout=step_timeout, on_line=_on_stream_line)  # Выполняем шаг

                if seen_chunks and total_chunk_kb > 0:  # Итоговая статистика по чанкам шага
                    self.log(
                        f"    [INFO] Передано чанков: {len(seen_chunks)}, суммарный объём: {_fmt_kb(total_chunk_kb)}"
                    )

                if res.returncode != 0:  # Ошибка выполнения команды
                    self.log(self.t["log_step_fail"].format(code=res.returncode, label=label))  # Лог
                    self.set_progress(self.t["prog_step_err"].format(idx=idx, total=total, label=label), percent=pct)  # Прогресс
                    self.root.after(  # Диалог ошибки
                        0,
                        lambda lbl=label: messagebox.showerror(
                            self.t["dlg_flash_err_title"],
                            self.t["dlg_flash_err_body"].format(label=lbl),
                        ),
                    )
                    return  # Выход

                if [a.lower() for a in args[:2]] == ["oem", "cdms"]:  # Ожидание возврата после oem cdms
                    time.sleep(1.0)  # Пауза
                    if not self.get_connected_fastboot_devices():  # Если устройство отвалилось
                        self.log("[INFO] Устройство отвалилось после oem cdms — ожидание возврата в fastboot...")  # Лог
                        recovered = False  # Флаг восстановления
                        for _ in range(10):  # До 10 сек
                            time.sleep(1.0)  # Пауза
                            if self.get_connected_fastboot_devices():  # Вернулось
                                recovered = True  # Да
                                break  # Выход
                        if recovered:  # Восстановлено
                            self.log("[OK] Устройство снова в fastboot, продолжаем.")  # Лог
                        else:  # Не вернулось
                            self.log("[ВНИМАНИЕ] Устройство не вернулось в fastboot после oem cdms.")  # Лог

            self.set_progress(self.t["prog_done"], percent=100)  # 100%
            self.log(self.t["log_done"])  # Успех в лог
            self.root.after(0, self.root.bell)  # Звуковой сигнал
            self.root.after(0, lambda: messagebox.showinfo(self.t["dlg_done_title"], self.t["dlg_done_body"]))  # Итоговый диалог
        finally:  # Снимаем busy
            self.set_busy(False)  # Разблокировка UI


if __name__ == "__main__":  # Точка входа при прямом запуске
    root = tk.Tk()  # Создаём главное окно
    app = UniversalFastbootFlashApp(root)  # Инициализируем приложение
    root.mainloop()  # Запускаем цикл событий GUI
