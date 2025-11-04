# login_page.py

import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk, ImageDraw
import os
import subprocess
import models.data_store as store
import requests
import io
import threading
import sys

def asset_path(relative_path):
    """ Dapatkan path absolut ke aset, berfungsi untuk dev dan PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, "assets", relative_path)

class LoginPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.active_entry = None
        self.bg_photo = None
        self.bg_image_id = None
        self.last_fetched_photo = None
        self.caps_on = False
        self.keyboard_buttons = {}

        self.SERVER = "192.168.5.4"
        self.PORT   = "1433"
        self.USER   = "Nganjuk"
        self.PASS   = "Excited2020"
        self.DB     = "KUJNAGN"

        self.background_canvas = tk.Canvas(self, bg="white", highlightthickness=0)
        self.background_canvas.pack(fill="both", expand=True)
        self.background_canvas.bind("<Configure>", self._draw_background)

        self.login_card = tk.Frame(self.background_canvas, bg="white")
        # --- MODIFIKASI: Nomor baris grid disesuaikan setelah menghapus 'Line' ---
        self.login_card.grid_rowconfigure(10, weight=1) 
        self.login_card.grid_columnconfigure(0, weight=1)

        self.supervisor_photo_placeholder = self.create_placeholder_photo(w=80, h=80)
        self.lbl_photo = tk.Label(self.login_card, image=self.supervisor_photo_placeholder, bg="white")
        self.lbl_photo.grid(row=0, column=0, pady=(15, 4))
        self.lbl_photo.image = self.supervisor_photo_placeholder

        tk.Label(self.login_card, text="LOGIN", font=("Helvetica", 18, "bold"), bg="white").grid(row=1, column=0)
        tk.Label(self.login_card, text="INDOPRIMA SMART PRODUCTION SYSTEM", font=("Helvetica", 8), bg="white").grid(row=2, column=0, pady=(0, 10))

        tk.Label(self.login_card, text="NoReg Supervisor", font=("Helvetica", 10), bg="white", anchor="w").grid(row=3, column=0, sticky="w", padx=20)
        self.pin_entry = tk.Entry(self.login_card, font=("Helvetica", 11), bd=1, relief="solid")
        self.pin_entry.grid(row=4, column=0, sticky="ew", padx=20, pady=(2, 8))
        self.pin_entry.bind("<FocusIn>", lambda e: self.set_active(self.pin_entry))
        self.pin_entry.bind("<FocusOut>", self._on_noreg_entered)

        tk.Label(self.login_card, text="Target Output", font=("Helvetica", 10), bg="white", anchor="w").grid(row=5, column=0, sticky="w", padx=20)
        self.tgt_entry = tk.Entry(self.login_card, font=("Helvetica", 11), bd=1, relief="solid")
        self.tgt_entry.grid(row=6, column=0, sticky="ew", padx=20, pady=(2, 8))
        self.tgt_entry.bind("<FocusIn>", lambda e: self.set_active(self.tgt_entry))

        # --- DIHAPUS: Input field untuk "Line" telah dihapus dari sini ---

        # --- MODIFIKASI: Nomor baris grid disesuaikan ---
        tk.Label(self.login_card, text="Pilih Operator Aktif", font=("Helvetica", 10), bg="white", anchor="w").grid(row=7, column=0, sticky="w", padx=20)
        
        self.sub_assy_active = tk.BooleanVar(value=True)
        self.assembly_active = tk.BooleanVar(value=True)
        self.visual_check_active = tk.BooleanVar(value=True)
        
        self.operator_menubutton = ttk.Menubutton(self.login_card, text="", style="TMenubutton")
        # --- MODIFIKASI: Nomor baris grid disesuaikan ---
        self.operator_menubutton.grid(row=8, column=0, sticky="ew", padx=20, pady=(2, 8))
        
        operator_menu = tk.Menu(self.operator_menubutton, tearoff=False)
        self.operator_menubutton["menu"] = operator_menu
        
        operator_menu.add_checkbutton(label="Sub Assy", variable=self.sub_assy_active, command=self._update_operator_selection_text)
        operator_menu.add_checkbutton(label="Assembly", variable=self.assembly_active, command=self._update_operator_selection_text)
        operator_menu.add_checkbutton(label="Visual Check", variable=self.visual_check_active, command=self._update_operator_selection_text)

        self._update_operator_selection_text()

        self.pin_entry.focus_set()
        self.active_entry = self.pin_entry

        action_btn_frame = tk.Frame(self.login_card, bg="white")
        # --- MODIFIKASI: Nomor baris grid disesuaikan ---
        action_btn_frame.grid(row=9, column=0, sticky="ew", padx=20, pady=(0, 10))
        action_btn_frame.grid_columnconfigure(0, weight=1)
        action_btn_frame.grid_columnconfigure(1, weight=1)

        tk.Button(action_btn_frame, text="NEXT", font=("Helvetica", 11, "bold"), bg="#FFA500", fg="white", activebackground="#e68a00", relief="flat", command=self.on_next).grid(row=0, column=0, sticky="ew", padx=(0, 5), ipady=5)
        tk.Button(action_btn_frame, text="CLOSE", font=("Helvetica", 11, "bold"), bg="#D3D3D3", fg="black", activebackground="#B0B0B0", relief="flat", command=self.controller.destroy).grid(row=0, column=1, sticky="ew", padx=(5, 0), ipady=5)
        
        self.keyboard_frame = tk.Frame(self.login_card, bg="white")
        # --- MODIFIKASI: Nomor baris grid disesuaikan ---
        self.keyboard_frame.grid(row=10, column=0, sticky="nsew")
        keys = [['1','2','3','4','5','6','7','8','9','0'], ['q','w','e','r','t','y','u','i','o','p'], ['a','s','d','f','g','h','j','k','l'], ['z','x','c','v','b','n','m']]
        for r, row_keys in enumerate(keys):
            row_frame = tk.Frame(self.keyboard_frame, bg="white")
            row_frame.pack(fill="x", expand=True, padx=10, pady=0)
            for k in row_keys:
                btn = tk.Button(row_frame, text=k, font=("Helvetica", 11), width=3, height=1, bd=1, relief="solid", takefocus=False, command=lambda char=k: self.insert_char(char))
                btn.pack(side="left", fill="x", expand=True, padx=1, pady=1)
                self.keyboard_buttons[k] = btn

        control_frame = tk.Frame(self.keyboard_frame, bg="white")
        control_frame.pack(fill="x", expand=True, padx=10, pady=(1,0))
        control_frame.columnconfigure(0, weight=4)
        control_frame.columnconfigure(1, weight=2)
        control_frame.columnconfigure(2, weight=1)
        tk.Button(control_frame, text="Space", font=("Helvetica", 11), height=1, takefocus=False, command=lambda: self.insert_char(" ")).grid(row=0, column=0, sticky="ew", padx=1, pady=1)
        tk.Button(control_frame, text="Backspace", font=("Helvetica", 11), height=1, takefocus=False, command=self.backspace).grid(row=0, column=1, sticky="ew", padx=1, pady=1)
        tk.Button(control_frame, text="Clear", font=("Helvetica", 11), height=1, takefocus=False, command=self.clear_active_entry).grid(row=0, column=2, sticky="ew", padx=1, pady=1)

        self.caps_button = tk.Button(control_frame, text="CAPS", font=("Helvetica", 11), height=1, takefocus=False, command=self.toggle_caps, bg="#B0B0B0", fg="black")
        self.caps_button.grid(row=0, column=3, sticky="ew", padx=1, pady=1)

    def _update_operator_selection_text(self):
        """Memperbarui teks pada Menubutton berdasarkan pilihan."""
        selected_options = []
        if self.sub_assy_active.get(): selected_options.append("Sub Assy")
        if self.assembly_active.get(): selected_options.append("Assembly")
        if self.visual_check_active.get(): selected_options.append("Visual Check")
        
        display_text = ", ".join(selected_options)
        if not display_text:
            display_text = "Pilih Operator..."
        
        self.operator_menubutton.config(text=display_text)

    def _on_noreg_entered(self, event):
        noreg = self.pin_entry.get().strip()
        if noreg and noreg != "55555": 
            threading.Thread(target=self._load_supervisor_photo, args=(noreg,), daemon=True).start()

    def _load_supervisor_photo(self, noreg):
        base_url = "http://192.168.5.7:8080/indoprima_gemilang/public/img/"
        extensions = ['.jpg', '.png', '.jpeg', '.jfif', '.tiff', '.bmp']
        
        for ext in extensions:
            url = f"{base_url}{noreg}{ext}"
            try:
                response = requests.get(url, timeout=3)
                if response.status_code == 200:
                    image = Image.open(io.BytesIO(response.content))
                    image = image.resize((80, 80), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(image)
                    self.last_fetched_photo = photo
                    self.after(0, self._update_photo_widget, photo)
                    return
            except requests.exceptions.RequestException:
                continue
        
        self.last_fetched_photo = None
        self.after(0, self._update_photo_widget, self.supervisor_photo_placeholder)

    def _update_photo_widget(self, photo):
        self.lbl_photo.config(image=photo)
        self.lbl_photo.image = photo

    def create_placeholder_photo(self, w, h):
        img = Image.new("RGB", (w, h), color="#e0e0e0")
        draw = ImageDraw.Draw(img)
        draw.rectangle((0, 0, w-1, h-1), outline="#ced4da", width=2)
        return ImageTk.PhotoImage(img)

    def get_pegawai_by_noreg(self, noreg: str):
        try:
            query = f"SELECT noreg, nama FROM db_pegawai WHERE noreg = '{noreg}'"
            cmd = ["tsql", "-H", self.SERVER, "-p", self.PORT, "-U", self.USER, "-P", self.PASS]
            proc = subprocess.run(cmd, input=f"use {self.DB}\ngo\n{query}\ngo\nexit\ngo\n", text=True, capture_output=True)
            if proc.returncode != 0: raise Exception(proc.stderr if proc.stderr else proc.stdout)
            for line in proc.stdout.splitlines():
                if noreg in line and "\t" in line:
                    parts = line.split("\t")
                    if len(parts) >= 2: return parts[1].strip()
            return None
        except Exception as err:
            messagebox.showerror("Database Error", f"Gagal mengambil data pegawai:\n{err}")
            return None

    def _draw_background(self, event):
        width, height = event.width, event.height
        if width <= 1 or height <= 1: return
        try:
            image_path = asset_path("background.png")
            if not os.path.exists(image_path):
                self.background_canvas.config(bg="lightgrey")
                if self.bg_image_id: self.background_canvas.delete(self.bg_image_id)
                self.bg_photo = None
            else:
                original_img = Image.open(image_path)
                scale = max(width / original_img.width, height / original_img.height)
                new_size = (int(original_img.width * scale), int(original_img.height * scale))
                resized_img = original_img.resize(new_size, Image.Resampling.LANCZOS)
                crop_x = (resized_img.width - width) / 2
                crop_y = (resized_img.height - height) / 2
                cropped_img = resized_img.crop((crop_x, crop_y, crop_x + width, crop_y + height))
                self.bg_photo = ImageTk.PhotoImage(cropped_img)
                if self.bg_image_id: self.background_canvas.delete(self.bg_image_id)
                self.bg_image_id = self.background_canvas.create_image(0, 0, anchor="nw", image=self.bg_photo)
            
            self.background_canvas.create_window(width / 2, height / 2, window=self.login_card)
        except Exception as e:
            print(f"Error drawing background: {e}")
            self.background_canvas.config(bg="lightgrey")
            self.background_canvas.create_window(width / 2, height / 2, window=self.login_card)

    def _show_login_success_popup(self, name, photo):
        popup = tk.Toplevel(self)
        popup.title("Login Berhasil")
        popup.configure(bg="white")
        popup.resizable(False, False)
        popup.transient(self.controller)
        popup.grab_set()

        main_frame = tk.Frame(popup, bg="white", padx=20, pady=20)
        main_frame.pack(expand=True, fill="both")

        lbl_img = tk.Label(main_frame, image=photo, bg="white")
        lbl_img.image = photo
        lbl_img.pack(pady=(0, 15))

        tk.Label(main_frame, text=f"Selamat datang,", font=("Helvetica", 12), bg="white").pack()
        tk.Label(main_frame, text=name, font=("Helvetica", 14, "bold"), bg="white").pack(pady=(0, 15))

        def on_ok():
            popup.destroy()
            self.controller.show_frame("RegisterPage")

        btn_ok = tk.Button(main_frame, text="OK", font=("Helvetica", 11, "bold"), bg="#28a745", fg="white", relief="flat", width=15, command=on_ok)
        btn_ok.pack(pady=5)

        self.controller.update_idletasks()
        x = self.controller.winfo_x() + (self.controller.winfo_width() // 2) - (popup.winfo_reqwidth() // 2)
        y = self.controller.winfo_y() + (self.controller.winfo_height() // 2) - (popup.winfo_reqheight() // 2)
        popup.geometry(f"+{x}+{y}")

    def on_next(self):
        noreg = self.pin_entry.get().strip()
        tgt = self.tgt_entry.get().strip()
        # --- DIHAPUS: Pengambilan nilai dari line_entry dihapus ---
        
        active_roles = [
            self.sub_assy_active.get(),
            self.assembly_active.get(),
            self.visual_check_active.get()
        ]

        # --- MODIFIKASI: Validasi untuk 'line' dihapus ---
        if not noreg or not tgt:
            messagebox.showerror("Input Kosong", "NoReg dan Target Output harus diisi.")
            return

        if not any(active_roles):
            messagebox.showerror("Input Kosong", "Minimal harus ada satu operator yang aktif.")
            return
            
        store.active_operator_roles = active_roles

        nama_pegawai = None
        
        if noreg == "55555":
            nama_pegawai = "Developer"
        else:
            nama_pegawai = self.get_pegawai_by_noreg(noreg)
            if not nama_pegawai:
                messagebox.showerror("Error", "NoReg Pegawai tidak ditemukan.")
                self.pin_entry.delete(0, "end")
                self.pin_entry.focus_set()
                return

        try:
            target_output = int(tgt)
            if target_output <= 0:
                messagebox.showerror("Input Invalid", "Target Output harus angka positif.")
                return
        except ValueError:
            messagebox.showerror("Input Invalid", "Target Output harus berupa angka.")
            return

        # --- DIHAPUS: Penyimpanan data line ke data_store dihapus ---
        store.target_output = target_output
        store.sNoreg = noreg
        store.sSpv = noreg 

        photo_to_show = self.last_fetched_photo if self.last_fetched_photo and noreg != "55555" else self.supervisor_photo_placeholder
        self._show_login_success_popup(nama_pegawai, photo_to_show)

    def set_active(self, entry):
        self.active_entry = entry

    def insert_char(self, ch):
        if self.active_entry: 
            if self.caps_on:
                ch = ch.upper()
            self.active_entry.insert(tk.INSERT, ch)

    def backspace(self):
        if self.active_entry and len(self.active_entry.get()) > 0:
            self.active_entry.delete(self.active_entry.index(tk.INSERT) - 1)

    def clear_active_entry(self):
        if self.active_entry: self.active_entry.delete(0, tk.END)

    def on_show(self):
        # --- DIHAPUS: Kode untuk membersihkan line_entry dihapus ---
        self.pin_entry.delete(0, tk.END)
        self.tgt_entry.delete(0, tk.END)
        self.sub_assy_active.set(True)
        self.assembly_active.set(True)
        self.visual_check_active.set(True)
        self._update_operator_selection_text()
        self.pin_entry.focus_set()
        self.active_entry = self.pin_entry
        self.last_fetched_photo = None
        self._update_photo_widget(self.supervisor_photo_placeholder)
    
    def toggle_caps(self):
        self.caps_on = not self.caps_on
        for char, button in self.keyboard_buttons.items():
            if char.isalpha():
                new_text = char.upper() if self.caps_on else char.lower()
                button.config(text=new_text)
        
        new_bg = "#5DADE2" if self.caps_on else "#B0B0B0"
        new_fg = "white" if self.caps_on else "black"
        self.caps_button.config(bg=new_bg, fg=new_fg)