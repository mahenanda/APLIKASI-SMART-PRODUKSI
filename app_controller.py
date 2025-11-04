# controllers/app_controller.py

import tkinter as tk
import sys  # Modul sys ditambahkan untuk mendeteksi sistem operasi
from pages.login_page import LoginPage
from pages.registrasi_page import RegisterPage
from pages.monitor_page import MonitorPage

class AppController(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Indoprima Smart Production System")

        # --- PERBAIKAN CROSS-PLATFORM ---
        # Blok ini akan otomatis menyesuaikan cara memaksimalkan jendela
        # baik saat dijalankan di Windows, Linux, atau OS lainnya.
        try:
            if sys.platform.startswith('win'):
                # Metode untuk Windows
                self.state('zoomed')
            else:
                # Metode untuk Linux/Raspberry Pi
                self.attributes('-zoomed', True)
        except tk.TclError:
            # Jika kedua metode di atas gagal, gunakan cara manual
            # sebagai cadangan (misalnya untuk macOS).
            width = self.winfo_screenwidth()
            height = self.winfo_screenheight()
            self.geometry(f"{width}x{height}+0+0")
        
        container = tk.Frame(self)
        container.pack(fill="both", expand=True)

        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames: dict[str, tk.Frame] = {}
        for PageClass, name in [
            (LoginPage,      "LoginPage"),
            (RegisterPage,   "RegisterPage"),
            (MonitorPage,    "MonitorPage"),
        ]:
            frame = PageClass(parent=container, controller=self) 
            self.frames[name] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("LoginPage")
        
    def show_frame(self, page_name: str):
        frame = self.frames.get(page_name)
        if not frame:
            raise KeyError(f"Page '{page_name}' not found.")
        frame.tkraise()
        # Panggil method on_show jika ada untuk me-refresh data halaman
        if hasattr(frame, "on_show"):
            frame.on_show()

# Bagian di bawah ini biasanya ada di file terpisah (misal: main.py)
# untuk menjalankan controller.
if __name__ == "__main__":
    app = AppController()
    app.mainloop()