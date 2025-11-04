#!/bin/bash

# ==============================================================================
# SKRIP FINAL UNTUK BUILD, INSTALL, DAN AUTOSTART APLIKASI SMART MONITORING
# ==============================================================================
# Versi ini mencakup semua perbaikan:
# - Penanganan hidden import untuk Pillow/Tkinter.
# - Penambahan aset gambar dan suara.
# - Konfigurasi untuk menjalankan aplikasi secara otomatis saat startup.
# ==============================================================================

# Hentikan skrip jika ada perintah yang gagal
set -e

# --- Konfigurasi ---
APP_NAME="SmartMonitoring"
PROJECT_DIR="/home/rasberrypi/Documents/APP 3 USER"
INSTALL_DIR="/home/rasberrypi/apps/${APP_NAME}App"
VENV_DIR="${PROJECT_DIR}/venv"
DESKTOP_PATH="/home/rasberrypi/Desktop"

# --- Mulai Proses ---
echo "✅ Memulai proses build dan instalasi untuk ${APP_NAME}..."
cd "$PROJECT_DIR"

# 1. Menyiapkan Virtual Environment
if [ ! -d "$VENV_DIR" ]; then
    echo "   -> Membuat virtual environment baru..."
    python3 -m venv "$VENV_DIR"
else
    echo "   -> Virtual environment sudah ada."
fi
echo "   -> Mengaktifkan virtual environment..."
source "${VENV_DIR}/bin/activate"

# 2. Menginstal/Update Library
echo "✅ Menginstal library dari requirements.txt..."
# Menggunakan timeout untuk koneksi yang lebih stabil
pip install --timeout=100 -r requirements.txt
pip install pyinstaller # Memastikan pyinstaller terinstal di venv

# 3. Menjalankan PyInstaller dengan semua flag yang dibutuhkan
echo "✅ Mem-package aplikasi dengan PyInstaller (ini mungkin butuh beberapa menit)..."
pyinstaller --name "$APP_NAME" \
            --onefile \
            --windowed \
            --add-data "assets:assets" \
            --hidden-import="PIL._tkinter_finder" \
            --clean \
            main.py

# 4. Menginstal Aplikasi
echo "✅ Menginstal aplikasi ke ${INSTALL_DIR}..."
mkdir -p "$INSTALL_DIR"
# Hapus instalasi lama jika ada untuk memastikan file selalu baru
rm -f "${INSTALL_DIR}/${APP_NAME}"
mv "dist/${APP_NAME}" "${INSTALL_DIR}/${APP_NAME}"
echo "   -> Membersihkan file sementara..."
rm -rf build dist "${APP_NAME}.spec"

# 5. Membuat Shortcut di Desktop
SHORTCUT_FILE="${DESKTOP_PATH}/${APP_NAME}.desktop"
echo "✅ Membuat shortcut di Desktop: ${SHORTCUT_FILE}"
cat > "$SHORTCUT_FILE" <<EOF
[Desktop Entry]
Version=1.0
Name=Smart Monitoring System
Comment=Aplikasi Monitoring Produksi Cerdas
Exec=${INSTALL_DIR}/${APP_NAME}
Icon=${PROJECT_DIR}/assets/logo.png
Terminal=false
Type=Application
Categories=Utility;Application;
EOF
chmod +x "$SHORTCUT_FILE"

# 6. Mengonfigurasi Autostart
AUTOSTART_DIR="${DESKTOP_PATH%/*}/.config/autostart"
echo "✅ Mengonfigurasi aplikasi untuk berjalan saat startup..."
mkdir -p "$AUTOSTART_DIR"
cp "$SHORTCUT_FILE" "$AUTOSTART_DIR/"
echo "   -> Aplikasi akan berjalan otomatis saat desktop dimulai."

# --- Selesai ---
echo ""
echo "🎉 SELURUH PROSES SELESAI! 🎉"
echo "Aplikasi Anda telah terinstal di: ${INSTALL_DIR}"
echo "Shortcut telah dibuat di Desktop dan dikonfigurasi untuk autostart."
echo ""
deactivate