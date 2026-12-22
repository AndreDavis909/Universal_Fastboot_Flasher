# Universal Fastboot Flasher (Windows / Linux / macOS)

A cross-platform graphical utility built with Python (Tkinter) for flashing Xiaomi, Redmi, and POCO devices in Fastboot mode using stock `.bat` and `.sh` scripts.
A tool for flashing official Fastboot firmware onto Xiaomi, Redmi, and POCO smartphones.

> **Changelog (2.0):** Minor fix — hid `fetch:super` noise in the log (caused by a newer Platform-Tools version)
>
> **Note:** Instructions inside the archive are also available in RU, EN, and CN (`Instructions.txt`, `Инструкция.txt`, `操作说明.txt`)

## Key Features

- **Safer default script selection:** Always looks for `flash_all.bat` or `flash_all.sh` first (a clean flash without locking the bootloader), reducing the risk of accidentally locking the bootloader and bricking the device compared to tools that default to lock scripts
- **Pre-flash checks & confirmation:** Checks the device codename (`product`), `antirollback` version, and bootloader status before flashing, then shows a confirmation dialog indicating wipe vs. data-preserving scripts and any bootloader lock commands
- **Cross-platform support:** Works with stock `.bat` and `.sh` scripts and `fastboot` / `adb` binaries from `bin/<os>/` or system `PATH`
- **Convenience & logging:** Includes a **To Fastboot (ADB)** button (when USB Debugging is enabled) and session logging to `logs/` with a log cleanup option
