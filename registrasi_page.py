import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk, ImageDraw
import os
import subprocess
import requests
import threading
import models.data_store as store
import sys


def asset_path(relative_path):
    """ Dapatkan path absolut ke aset, berfungsi untuk dev dan PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, "assets", relative_path)

class RegisterPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="white")
        self.controller = controller
        self.active_entry = None
        self.bg_photo = None
        self.bg_image_id = None
        self.validated_noregs = {}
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
        self.register_card = tk.Frame(self.background_canvas, bg="white")
        self.register_card.grid_rowconfigure(7, weight=1)
        self.register_card.grid_columnconfigure(0, weight=1)

        # --- MODIFIKASI: Ukuran font judul dan padding dikurangi ---
        tk.Label(self.register_card, text="REGISTRASI OPERATOR", font=("Helvetica", 18, "bold"), bg="white").grid(row=0, column=0, pady=(15, 10))

        def make_field_with_search(parent_frame, label_text):
            # --- MODIFIKASI: Padding vertikal antar field dikurangi ---
            main_wrapper = tk.Frame(parent_frame, bg="white")
            main_wrapper.pack(fill="x", pady=(0, 10))
            main_wrapper.grid_columnconfigure(1, weight=1)
            
            placeholder = self.create_placeholder_photo(80, 80)
            photo_label = tk.Label(main_wrapper, image=placeholder, bg='white')
            photo_label.image = placeholder
            # --- MODIFIKASI: Padding horizontal dikurangi ---
            photo_label.grid(row=0, column=0, padx=(0, 10), sticky="ns")
            
            input_wrapper = tk.Frame(main_wrapper, bg="white")
            input_wrapper.grid(row=0, column=1, sticky="nsew")
            
            # --- MODIFIKASI: Ukuran font label dikurangi ---
            tk.Label(input_wrapper, text=label_text, font=("Helvetica", 10), bg="white").pack(anchor="w")
            
            field_frame = tk.Frame(input_wrapper, bg="white")
            field_frame.pack(fill="x", pady=(3, 0))
            field_frame.columnconfigure(0, weight=1)
            
            # --- MODIFIKASI: Ukuran font entry dikurangi ---
            ent = ttk.Entry(field_frame, font=("Helvetica", 11))
            ent.grid(row=0, column=0, sticky="ew")
            ent.bind("<FocusIn>", lambda e: self.set_active(ent))
            
            search_btn = tk.Button(field_frame, text="Cari", font=("Helvetica", 9), relief="solid", bd=1,
                                   command=lambda e=ent, pl=photo_label: self.lookup_noreg(e, pl))
            search_btn.grid(row=0, column=1, sticky="e", padx=(5, 0))
            return ent, photo_label, search_btn

        form_frame = tk.Frame(self.register_card, bg="white")
        form_frame.grid(row=1, column=0, sticky="ew", padx=20)
        form_frame.grid_columnconfigure(0, weight=1)

        self.entry1, self.photo_label1, self.search_btn1 = make_field_with_search(form_frame, "NOREG SUB ASSY (USER 1)")
        self.entry2, self.photo_label2, self.search_btn2 = make_field_with_search(form_frame, "NOREG ASSEMBLY (USER 2)")
        self.entry3, self.photo_label3, self.search_btn3 = make_field_with_search(form_frame, "NOREG VISUAL CHECK (USER 3)")

        self.entries = [self.entry1, self.entry2, self.entry3]
        self.search_buttons = [self.search_btn1, self.search_btn2, self.search_btn3]
        
        # --- MODIFIKASI: Padding wrapper dikurangi ---
        line_wrapper = tk.Frame(form_frame, bg="white")
        line_wrapper.pack(fill="x", pady=(0, 8))
        # --- MODIFIKASI: Ukuran font label dikurangi ---
        tk.Label(line_wrapper, text="Pilih Line:", font=("Helvetica", 10), bg="white", anchor="w").pack(anchor="w")
        # --- MODIFIKASI: Ukuran font combobox dikurangi ---
        self.line_combobox = ttk.Combobox(line_wrapper, values=[f"Line {i}" for i in range(1, 6)], state="readonly", font=("Helvetica", 11))
        self.line_combobox.pack(fill="x", pady=(3, 0))
        self.line_combobox.set("Pilih Line")

        self.active_entry = self.entry1

        btn_frame = tk.Frame(self.register_card, bg="white")
        # --- MODIFIKASI: Padding frame tombol dikurangi ---
        btn_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(5, 15))
        btn_frame.grid_columnconfigure(0, weight=1)
        btn_frame.grid_columnconfigure(1, weight=1)
        btn_frame.grid_columnconfigure(2, weight=1)
        
        # --- MODIFIKASI: Ukuran font tombol dan padding internal (ipady) dikurangi ---
        tk.Button(btn_frame, text="START MONITOR", font=("Helvetica", 11, "bold"), bg="#FFA500", fg="white", activebackground="#e68a00", relief="flat", bd=0, command=self.on_start_monitor).grid(row=0, column=0, sticky="ew", padx=(0, 5), ipady=5)
        tk.Button(btn_frame, text="KEMBALI", font=("Helvetica", 11, "bold"), bg="#B0B0B0", fg="black", activebackground="#999999", relief="flat", bd=0, command=lambda: controller.show_frame("LoginPage")).grid(row=0, column=1, sticky="ew", padx=(5, 5), ipady=5)
        tk.Button(btn_frame, text="CLOSE", font=("Helvetica", 11, "bold"), bg="#D3D3D3", fg="black", activebackground="#B0B0B0", relief="flat", command=self.controller.destroy).grid(row=0, column=2, sticky="ew", padx=(5, 0), ipady=5)

        # --- MODIFIKASI: Keyboard virtual dibuat lebih kecil ---
        self.keyboard_frame = tk.Frame(self.register_card, bg="white")
        self.keyboard_frame.grid(row=7, column=0, sticky="nsew")
        keys = [['1','2','3','4','5','6','7','8','9','0'], ['q','w','e','r','t','y','u','i','o','p'], ['a','s','d','f','g','h','j','k','l'], ['z','x','c','v','b','n','m']]
        for r, row_keys in enumerate(keys):
            row_frame = tk.Frame(self.keyboard_frame, bg="white")
            row_frame.pack(fill="x", expand=True, padx=10, pady=0)
            for k in row_keys:
                # --- MODIFIKASI: Ukuran tombol keyboard (font, width, height, padding) dikurangi ---
                btn = tk.Button(row_frame, text=k, font=("Helvetica", 11), width=3, height=1, bd=1, relief="solid", takefocus=False, command=lambda char=k: self.insert_char(char))
                btn.pack(side="left", fill="x", expand=True, padx=1, pady=1)
                self.keyboard_buttons[k] = btn 

        control_frame = tk.Frame(self.keyboard_frame, bg="white")
        control_frame.pack(fill="x", expand=True, padx=10, pady=(1,0))
        control_frame.columnconfigure(0, weight=4)
        control_frame.columnconfigure(1, weight=2)
        control_frame.columnconfigure(2, weight=1)
        # --- MODIFIKASI: Ukuran tombol kontrol keyboard (font, height) dikurangi ---
        tk.Button(control_frame, text="Space", font=("Helvetica", 11), height=1, takefocus=False, command=lambda: self.insert_char(" ")).grid(row=0, column=0, sticky="ew", padx=1, pady=1)
        tk.Button(control_frame, text="Backspace", font=("Helvetica", 11), height=1, takefocus=False, command=self.backspace).grid(row=0, column=1, sticky="ew", padx=1, pady=1)
        tk.Button(control_frame, text="Clear", font=("Helvetica", 11), height=1, takefocus=False, command=self.clear_active_entry).grid(row=0, column=2, sticky="ew", padx=1, pady=1)
        self.caps_button = tk.Button(control_frame, text="CAPS", font=("Helvetica", 11), height=1, takefocus=False, command=self.toggle_caps, bg="#B0B0B0", fg="black")
        self.caps_button.grid(row=0, column=3, sticky="ew", padx=1, pady=1)

    def create_placeholder_photo(self, w, h):
        img = Image.new("RGB", (w, h), color="#e0e0e0")
        draw = ImageDraw.Draw(img)
        draw.rectangle((0, 0, w-1, h-1), outline="#ced4da", width=2)
        return ImageTk.PhotoImage(img)

    def _load_photo_thread(self, noreg, target_label, size, placeholder):
        base_url = "http://192.168.5.7:8080/indoprima_gemilang/public/img/"
        extensions = ['.jpg', '.png', '.jpeg', '.jfif', '.tiff', '.bmp']
        
        local_path = None
        for ext in extensions:
            check_path = asset_path(f"{noreg}{ext}")
            if os.path.exists(check_path):
                local_path = check_path
                break

        if local_path is None:
            for ext in extensions:
                url = f"{base_url}{noreg}{ext}"
                try:
                    response = requests.get(url, timeout=3)
                    if response.status_code == 200:
                        image_data = response.content
                        local_path = asset_path(f"{noreg}{ext}")
                        with open(local_path, 'wb') as f: f.write(image_data)
                        break
                except requests.exceptions.RequestException: continue
        
        if local_path and os.path.exists(local_path):
            try:
                from PIL import Image as PilImage
                image = PilImage.open(local_path)
                image = image.resize(size, PilImage.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(image)
                self.after(0, self._update_photo_widget, target_label, photo)
                return
            except Exception: pass
        
        self.after(0, self._update_photo_widget, target_label, placeholder)

    def _update_photo_widget(self, label, photo):
        if label and label.winfo_exists():
            label.config(image=photo)
            label.image = photo

    def fetch_employee_name(self, noreg):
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

    def lookup_noreg(self, entry_widget, photo_label_widget):
        noreg = entry_widget.get().strip()
        if not noreg:
            messagebox.showwarning("Input Kosong", "Silakan masukkan Noreg terlebih dahulu.")
            return
        if noreg == "55555":
            entry_widget.delete(0, tk.END)
            entry_widget.insert(0, "Developer Mode")
            self.validated_noregs[entry_widget] = "55555"
            placeholder = self.create_placeholder_photo(80, 80)
            self._update_photo_widget(photo_label_widget, placeholder)
            messagebox.showinfo("Developer Mode", f"Slot ini sekarang diatur ke mode developer (nonaktif).")
            return
        
        employee_name = self.fetch_employee_name(noreg)
        if employee_name:
            if messagebox.askyesno("Konfirmasi Nama", f"Apakah nama pegawai ini benar?\nNAMA: {employee_name.upper()}"):
                entry_widget.delete(0, tk.END)
                entry_widget.insert(0, employee_name)
                self.validated_noregs[entry_widget] = noreg
                placeholder = self.create_placeholder_photo(80, 80)
                threading.Thread(target=self._load_photo_thread, args=(noreg, photo_label_widget, (80, 80), placeholder), daemon=True).start()
        else:
            messagebox.showerror("Tidak Ditemukan", f"Noreg '{noreg}' tidak ditemukan di database.")
            self.validated_noregs.pop(entry_widget, None)
            placeholder = self.create_placeholder_photo(80, 80)
            self._update_photo_widget(photo_label_widget, placeholder)

    def on_start_monitor(self):
        active_roles = getattr(store, 'active_operator_roles', [True, True, True])
        selected_line = self.line_combobox.get()
        
        if selected_line == "Pilih Line":
            messagebox.showerror("Error", "Line harus dipilih.")
            return

        validated_noregs_list = []
        user_names_list = []

        for i in range(3):
            if active_roles[i]:
                entry_widget = self.entries[i]
                noreg = self.validated_noregs.get(entry_widget)
                if not noreg:
                    messagebox.showerror("Error", f"NoReg untuk Operator {i+1} harus divalidasi (di-'Cari').")
                    return
                validated_noregs_list.append(noreg)
                user_names_list.append(entry_widget.get().strip())
            else:
                validated_noregs_list.append(None)
                user_names_list.append(None)
        
        store.set_user_names(user_names_list)
        store.set_registered_line(selected_line)
        store.set_operator_noregs(validated_noregs_list)
        self.controller.show_frame("MonitorPage")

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
                from PIL import Image as PilImage
                original_img = PilImage.open(image_path)
                scale = max(width / original_img.width, height / original_img.height)
                new_size = (int(original_img.width * scale), int(original_img.height * scale))
                resized_img = original_img.resize(new_size, PilImage.Resampling.LANCZOS)
                crop_x = (resized_img.width - width) / 2
                crop_y = (resized_img.height - height) / 2
                cropped_img = resized_img.crop((crop_x, crop_y, crop_x + width, crop_y + height))
                self.bg_photo = ImageTk.PhotoImage(cropped_img)
                if self.bg_image_id: self.background_canvas.delete(self.bg_image_id)
                self.bg_image_id = self.background_canvas.create_image(0, 0, anchor="nw", image=self.bg_photo)
            
            self.background_canvas.create_window(width / 2, height / 2, window=self.register_card)
        except Exception:
            self.background_canvas.config(bg="lightgrey")
            self.background_canvas.create_window(width / 2, height / 2, window=self.register_card)

    def set_active(self, widget): self.active_entry = widget
    def insert_char(self, char):
        if self.active_entry:
            if self.caps_on: char = char.upper()
            self.active_entry.insert(tk.INSERT, char)
    def backspace(self):
        if self.active_entry and len(self.active_entry.get()) > 0: 
            self.active_entry.delete(self.active_entry.index(tk.INSERT) - 1)
    def clear_active_entry(self):
        if self.active_entry: self.active_entry.delete(0, tk.END)
    def toggle_caps(self):
        self.caps_on = not self.caps_on
        for char, button in self.keyboard_buttons.items():
            if char.isalpha():
                new_text = char.upper() if self.caps_on else char.lower()
                button.config(text=new_text)
        new_bg = "#5DADE2" if self.caps_on else "#B0B0B0"
        new_fg = "white" if self.caps_on else "black"
        self.caps_button.config(bg=new_bg, fg=new_fg)

    def _update_user_fields_state(self):
        active_roles = getattr(store, 'active_operator_roles', [True, True, True])
        
        first_active_entry = None

        for i, (entry, button) in enumerate(zip(self.entries, self.search_buttons)):
            if active_roles[i]:
                entry.config(state="normal")
                button.config(state="normal")
                if first_active_entry is None:
                    first_active_entry = entry
            else:
                entry.delete(0, tk.END)
                entry.insert(0, "NON-AKTIF")
                entry.config(state="disabled")
                button.config(state="disabled")
        
        if first_active_entry:
            first_active_entry.focus_set()
            self.active_entry = first_active_entry

    def on_show(self):
        self._update_user_fields_state()
        
        for i, entry in enumerate(self.entries):
            if entry['state'] == 'normal':
                entry.delete(0, tk.END)

        self.line_combobox.set("Pilih Line")
        self.validated_noregs.clear()
        
        placeholder = self.create_placeholder_photo(80, 80)
        self._update_photo_widget(self.photo_label1, placeholder)
        self._update_photo_widget(self.photo_label2, placeholder)
        self._update_photo_widget(self.photo_label3, placeholder)