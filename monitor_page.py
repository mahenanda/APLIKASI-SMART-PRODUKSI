import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk, ImageDraw
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import threading
import time
import serial
from serial.tools import list_ports
import csv
import os
import subprocess
import re
import pygame
import models.data_store as store
import sys


def asset_path(relative_path):
    """ Dapatkan path absolut ke aset, berfungsi untuk dev dan PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, "assets", relative_path)

PADDING = {
    "outer": 8,
    "inner": 4,
    "card": 2,
}

COLORS = {
    "font_color": "#2E3A46",
    "text": "#2E3A46",
    "subtitle_text": "#6c757d",
    "accent": "#007bff",
    "status_bar": {
        "good": "#28a745",
        "bad": "#dc3545",
        "warning": "#ffc107",
    },
    "button": {
        "PAUSE": "#ffc107",
        "OK": "#2294e0",
        "NG": "#dc3545",
        "FINISH": "#dc3545",
    },
    "card_bg_ng_finish": "#ff6b6b",
    "photo_bg": "#f8f9fa",
    "key_value_highlight": {
        "TOTAL": "#ffd84d",
        "OK": "#2294e0",
        "TARGET": "#ffd84d",
    },
    "bg_start": "#e0f0ff",
    "bg_end": "#ffffff",
    "panel_border": "#ced4da",
    "chart_frame_bg": "#ffffff",
    "panel_bg": {
        "user1": "#ffffff",
        "user2": "#f8f9fa",
        "user3": "#ffffff",
        "pace": "#f8f9fa",
    },
    "card_bg": {
        "primary": "#ffffff",
        "secondary": "#f0f2f5",
    },
    "chart_line": {
        "user1": "#007bff",
        "user2": "#6f42c1",
        "user3": "#28a745",
    },
    "chart_grid": "#e9ecef",
    "chart_text": "#2E3A46",
    "pace_bar": {
        "ahead": "#28a745",
        "behind": "#ffc107",
        "danger": "#dc3545",
        "trough": "#e9ecef",
        "marker": "#6c757d",
    },
    "pace_status_bg": {
        "ahead": "#d4edda",
        "on_target": "#fff3cd",
        "behind": "#f8d7da",
    },
    "pace_status_fg": {
        "ahead": "#155724",
        "on_target": "#856404",
        "behind": "#721c24",
    },
}

FONTS = {
    "label": ("Segoe UI Semibold", 8),
    "value": ("Segoe UI Semibold", 9),
    "value_large": ("Segoe UI Semibold", 16),
    "title": ("Segoe UI Semibold", 14),
    "status_emoji": ("Segoe UI Emoji", 25),
    "status_main": ("Segoe UI Semibold", 9),
    "status_sub": ("Segoe UI", 7),
    "treeview_header": ("Segoe UI Semibold", 10),
    "treeview_row": ("Segoe UI", 10),
    "cts_prominent": ("Segoe UI Semibold", 9),
    "bottom_status": ("Segoe UI", 10),
    "user_name": ("Segoe UI Semibold", 12),
    "user_info": ("Segoe UI", 10),
    "pace_title": ("Segoe UI Semibold", 13),
    "pace_user": ("Segoe UI Semibold", 10),
    "pace_label": ("Segoe UI Semibold", 7),
    "pace_value_large": ("Segoe UI Semibold", 14),
    "pace_value": ("Segoe UI Semibold", 8),
    "pace_status": ("Segoe UI Semibold", 8),
    "placeholder_title": ("Segoe UI Semibold", 24),
    "app_title": ("Segoe UI Black", 22),
    "app_subtitle": ("Segoe UI", 10),
}


class MonitorPage(tk.Frame):
    SERVER = "192.168.5.4"
    PORT = "1433"
    USER = "Nganjuk"
    PASS = "Excited2020"
    DB_RECAP = "production_recap"
    DEVELOPER_MODE = True

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.datetime_job_id = None
        self.update_chart_timer = None
        self.pace_update_job_id = None
        self.user_photo_labels = []
        self.user_name_labels = []
        self.user_line_labels_refs = []
        self.user_panel_overlays = [None, None, None]
        self.active_roles = [True, True, True]
        self.hourly_distribution = [0.10, 0.125, 0.15, 0.175, 0.175, 0.125, 0.10, 0.05]
        self.user_hourly_target = [0, 0, 0]
        self.user_remaining_target = [0, 0, 0]
        self.user_current_hour = [-1, -1, -1]
        self.production_at_hour_start = [[0], [0], [0]]
        self.user_pause_states = [False, False, False]
        self.user_total_work_duration = [timedelta(0), timedelta(0), timedelta(0)]
        self.user_total_pause_duration = [timedelta(0), timedelta(0), timedelta(0)]
        self.last_update_time = None
        self.pace_name_labels = []
        self.pace_hour_labels = []
        self.pace_actual_labels = []
        self.pace_target_labels = []
        self.pace_bar_canvas_refs = []
        self.pace_delta_labels = []
        self.pace_pause_labels = []
        self.pace_status_labels = []
        self.total_labels_ref = []
        self.audio_engine = None
        try:
            pygame.mixer.init()
            self.audio_engine = pygame.mixer
            print("✅ pygame.mixer engine initialized.")
        except Exception as e:
            print(f"❌ Failed to initialize pygame.mixer engine: {e}")
            self.audio_engine = None

        def draw_rounded_rectangle(canvas, x1, y1, x2, y2, radius=15, **kwargs):
            points = [x1 + radius, y1, x2 - radius, y1, x2, y1, x2, y1 + radius, x2, y2 - radius, x2, y2, x2 - radius, y2, x1 + radius, y2, x1, y2, x1, y2 - radius, x1, y1 + radius, x1, y1]
            canvas.create_polygon(points, smooth=True, **kwargs)

        def draw_sharp_rectangle(canvas, x1, y1, x2, y2, **kwargs):
            canvas.create_rectangle(x1, y1, x2, y2, **kwargs)

        self.draw_rounded_rectangle = draw_rounded_rectangle
        self.draw_sharp_rectangle = draw_sharp_rectangle

        class MockEvent:
            def __init__(self, widget, width, height):
                self.widget = widget
                self.width = width
                self.height = height

        def create_gradient_photo(w, h, c1, c2):
            c1_rgb = tuple(int(c1.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
            c2_rgb = tuple(int(c2.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
            img = Image.new("RGB", (w,h), c1_rgb)
            draw = ImageDraw.Draw(img)
            denom = (h-1) or 1
            for y in range(h):
                t = y/denom
                r = int(c1_rgb[0] + (c2_rgb[0]-c1_rgb[0])*t)
                g = int(c1_rgb[1] + (c2_rgb[1]-c1_rgb[1])*t)
                b = int(c1_rgb[2] + (c2_rgb[2]-c1_rgb[2])*t)
                draw.line([(0,y),(w,y)], fill=(r,g,b))
            return ImageTk.PhotoImage(img)

        self.update_idletasks()
        W = self.winfo_width() or 1366
        H = self.winfo_height() or 768
        bg_img = create_gradient_photo(W, H, COLORS["bg_start"], COLORS["bg_end"])
        bg_label = tk.Label(self, image=bg_img)
        bg_label.image = bg_img
        bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        uniform_group = "main_panels"
        self.grid_columnconfigure(0, weight=1, uniform=uniform_group)
        self.grid_columnconfigure(1, weight=1, uniform=uniform_group)
        self.grid_columnconfigure(2, weight=1, uniform=uniform_group)
        self.grid_columnconfigure(3, weight=1, uniform=uniform_group)
        self.grid_rowconfigure(0, weight=16) 
        self.grid_rowconfigure(1, weight=5)  
        self.grid_rowconfigure(2, weight=1)

        self.baud_rate = 9600
        self._stop_serial = False
        self.last_known_port = None  # <-- Menyimpan port terakhir
        self.daily_target_labels = []
        self.cts_labels = []
        self.avg_ct_labels = []

        def add_hover_effect(button, bg_color, hover_color):
            def on_enter(e): button['background'] = hover_color
            def on_leave(e): button['background'] = bg_color
            button.bind("<Enter>", on_enter)
            button.bind("<Leave>", on_leave)
        
        def create_info_card_widget(parent_frame, title_text, value_text, font_title, font_value, bg_color, fg_color, border_color, border_width, radius=8, min_height=40):
            card_canvas = tk.Canvas(parent_frame, bg=parent_frame["bg"], highlightthickness=0, bd=0)
            shadow_offset = 3
            card_canvas.create_oval(shadow_offset, shadow_offset, 85 + shadow_offset, min_height + shadow_offset, fill="#d1d9e6", outline="")
            title_label = tk.Label(card_canvas, text=title_text, font=font_title, bg=bg_color, fg=fg_color)
            value_label = tk.Label(card_canvas, text=value_text, font=font_value, bg=bg_color, fg=fg_color)
            def _on_resize_card(event):
                card_canvas.delete("card_bg")
                self.draw_rounded_rectangle(card_canvas, 0, 0, event.width, max(event.height, min_height), radius=radius, fill=bg_color, outline=border_color, width=border_width, tags="card_bg")
                current_width = event.width
                current_height = max(event.height, min_height)
                card_canvas.create_window(current_width/2, current_height*0.38, window=title_label)
                card_canvas.create_window(current_width/2, current_height*0.72, window=value_label)
            card_canvas.bind("<Configure>", _on_resize_card)
            card_canvas.config(height=min_height, width=85)
            card_canvas.update_idletasks()
            _on_resize_card(MockEvent(card_canvas, card_canvas.winfo_width(), card_canvas.winfo_height()))
            card_canvas.value_label = value_label
            return card_canvas

        def create_user_panel(parent, operator_name, status_good, status_bad, user_idx, user_id, registration_no, initial_line_text):
            state = {"prod_count": 0, "last_time": None, "total_time": 0.0, "last_speech_time": datetime.min, "last_warning_state": "below", "timing_start_time": None, "is_timing": False}
            paused = {"flag": False, "overlay": None, "finished": False}
            reasons = ["Istirahat", "Masalah Mesin", "Masalah Jig", "Masalah Sensor", "WIP Habis", "Kamar mandi"]
            panel_bg = COLORS["panel_bg"].get(f"user{user_idx}", "#FFFFFF")
            short_name = ' '.join(operator_name.split()[:2]) if operator_name else f"User {user_idx}"
            panel_canvas = tk.Canvas(parent, bg=self["bg"], highlightthickness=0, width=520, height=300)
            panel_content_frame = tk.Frame(panel_canvas, bg=panel_bg)
            def on_panel_resize(event):
                panel_canvas.delete("all")
                shadow_offset = 4
                self.draw_rounded_rectangle(panel_canvas, shadow_offset, shadow_offset, event.width, event.height, radius=12, fill="#d1d9e6", outline="")
                self.draw_rounded_rectangle(panel_canvas, 0, 0, event.width - shadow_offset, event.height - shadow_offset, radius=12, fill=panel_bg, outline=COLORS["panel_border"], width=1)
                panel_canvas.create_window(10, 10, window=panel_content_frame, anchor="nw", width=event.width - 20 - shadow_offset, height=event.height - 20 - shadow_offset)
                panel_content_frame.config(width=event.width - 20 - shadow_offset, height=event.height - 20 - shadow_offset)
            panel_canvas.bind("<Configure>", on_panel_resize)
            panel_content_frame.grid_columnconfigure(0, weight=1)
            panel_content_frame.grid_rowconfigure(3, weight=1)
            user_info_frame = tk.Frame(panel_content_frame, bg=panel_bg)
            user_info_frame.grid(row=0, column=0, sticky="ew", padx=PADDING["outer"], pady=(PADDING["outer"], 0))
            user_info_frame.grid_columnconfigure(1, weight=1)
            ph_user = self.create_placeholder_photo_user(w=70, h=70)
            lbl_ph_user = tk.Label(user_info_frame, image=ph_user, bg=panel_bg)
            lbl_ph_user.image = ph_user
            lbl_ph_user.grid(row=0, column=0, rowspan=3, padx=(0, PADDING["outer"]), sticky="n")
            self.user_photo_labels.append(lbl_ph_user)
            user_name_label = tk.Label(user_info_frame, text=operator_name, font=FONTS["user_name"], fg=COLORS["text"], bg=panel_bg, wraplength=180, justify="left", anchor="w")
            user_name_label.grid(row=0, column=1, sticky="ew")
            self.user_name_labels.append(user_name_label)
            sub_info_frame = tk.Frame(user_info_frame, bg=panel_bg)
            sub_info_frame.grid(row=1, column=1, sticky="ew", pady=(PADDING["inner"], 0))
            sub_info_frame.grid_columnconfigure(1, weight=1)
            tk.Label(sub_info_frame, text="Line:", font=FONTS["label"], fg=COLORS["text"], bg=panel_bg).grid(row=0, column=0, sticky="w", padx=(0, PADDING["inner"]))
            user_line_label = tk.Label(sub_info_frame, text=initial_line_text, font=FONTS["user_info"], fg=COLORS["text"], bg=panel_bg)
            user_line_label.grid(row=0, column=1, sticky="w")
            self.user_line_labels_refs.append(user_line_label)
            roles = {1: "Sub Assy", 2: "Assembly", 3: "Visual Check"}
            role_text = roles.get(user_idx, "")
            tk.Label(sub_info_frame, text="Role:", font=FONTS["label"], fg=COLORS["text"], bg=panel_bg).grid(row=1, column=0, sticky="w", padx=(0, PADDING["inner"]))
            user_role_label = tk.Label(sub_info_frame, text=role_text, font=FONTS["user_info"], fg=COLORS["text"], bg=panel_bg, wraplength=180, justify="left")
            user_role_label.grid(row=1, column=1, sticky="w")
            sep1 = ttk.Separator(panel_content_frame, orient='horizontal')
            sep1.grid(row=1, column=0, sticky='ew', padx=PADDING["outer"], pady=PADDING["inner"])
            vals = {}
            info_frame = tk.Frame(panel_content_frame, bg=panel_bg)
            info_frame.grid(row=2, column=0, sticky="ew", pady=0, padx=PADDING["outer"])
            items_order = ["TOTAL", "TARGET", "OK", "NG WIRE", "NG LOKASI", "NG TIMER"] if user_idx == 1 else ["TOTAL", "TARGET"]
            num_columns = 3 if user_idx == 1 else 2
            for c in range(num_columns): info_frame.grid_columnconfigure(c, weight=1, uniform="grp")
            for idx, it in enumerate(items_order):
                r, c = divmod(idx, num_columns)
                bgc = COLORS["card_bg"]["primary"]
                if it.startswith("NG"): bgc = COLORS["card_bg_ng_finish"]
                elif it in COLORS["key_value_highlight"]: bgc = COLORS["key_value_highlight"][it]
                card_min_height = 40
                card_widget = create_info_card_widget(info_frame, it, "0", FONTS["label"], FONTS["value"], bgc, COLORS["text"], COLORS["panel_border"], 1, min_height=card_min_height)
                card_widget.grid(row=r, column=c, padx=1, pady=1, sticky="nsew")
                vals[it] = card_widget.value_label
                if it == "TARGET": self.daily_target_labels.append(card_widget.value_label)
                if it == "TOTAL": self.total_labels_ref.append(card_widget.value_label)
                
            status_display_frame = tk.Frame(panel_content_frame, bg=panel_bg)
            status_display_frame.grid(row=3, column=0, sticky="nsew", padx=PADDING["outer"], pady=PADDING["inner"])
            status_display_frame.grid_columnconfigure(0, weight=1)
            status_display_frame.grid_rowconfigure(0, weight=1)
            status_bar_canvas = tk.Canvas(status_display_frame, bg=panel_bg, highlightthickness=0)
            status_bar_canvas.grid(row=0, column=0, sticky="nsew")
            status_content_frame = tk.Frame(status_bar_canvas, bg=COLORS["card_bg"]["primary"])
            def on_status_resize(event):
                status_bar_canvas.delete("all")
                self.draw_sharp_rectangle(status_bar_canvas, 0, 0, event.width, event.height, fill=COLORS["card_bg"]["primary"], outline=COLORS["panel_border"], width=1)
                status_bar_canvas.create_window(event.width/2, event.height/2, window=status_content_frame, width=event.width-2, height=event.height-2)
                if 'main_label' in locals() and main_label.winfo_exists():
                     main_label.config(wraplength=event.width - 20) 
            status_bar_canvas.bind("<Configure>", on_status_resize)
            
            main_status_frame = tk.Frame(status_content_frame, bg=COLORS["card_bg"]["primary"])
            main_status_frame.pack(expand=True, fill="both", padx=PADDING["inner"], pady=2) 
            main_status_frame.grid_columnconfigure(0, weight=1)
            
            main_status_frame.grid_rowconfigure(0, weight=0) 
            main_status_frame.grid_rowconfigure(1, weight=1) 

            ct_stats_frame = tk.Frame(main_status_frame, bg=COLORS["card_bg"]["primary"])
            ct_stats_frame.grid(row=0, column=0, sticky="ew", pady=(0, 2)) 
            ct_stats_frame.grid_columnconfigure(0, weight=1); ct_stats_frame.grid_columnconfigure(1, weight=1)

            ct_std_row = tk.Frame(ct_stats_frame, bg=COLORS["card_bg"]["primary"])
            ct_std_row.grid(row=0, column=0, sticky="w")
            tk.Label(ct_std_row, text="CT Std:", font=FONTS["label"], fg=COLORS["text"], bg=COLORS["card_bg"]["primary"]).pack(side="left")
            cts_lbl = tk.Label(ct_std_row, text="0.00s", font=FONTS["cts_prominent"], fg=COLORS["status_bar"]["bad"], bg=COLORS["card_bg"]["primary"], relief="solid", bd=1, padx=3, pady=1)
            cts_lbl.pack(side="left", padx=(PADDING["inner"], 0))
            self.cts_labels.append(cts_lbl)

            ct_avg_row = tk.Frame(ct_stats_frame, bg=COLORS["card_bg"]["primary"])
            ct_avg_row.grid(row=0, column=1, sticky="e")
            tk.Label(ct_avg_row, text="Avg CT:", font=FONTS["label"], fg=COLORS["text"], bg=COLORS["card_bg"]["primary"]).pack(side="left")
            avg_lbl = tk.Label(ct_avg_row, text="0.00s", font=FONTS["cts_prominent"], fg=COLORS["text"], bg=COLORS["card_bg"]["primary"], relief="solid", bd=1, padx=3, pady=1)
            avg_lbl.pack(side="left", padx=(PADDING["inner"], 0))
            self.avg_ct_labels.append(avg_lbl)
            
            message_frame = tk.Frame(main_status_frame, bg=COLORS["card_bg"]["primary"])
            message_frame.grid(row=1, column=0, sticky="nsew") 
            message_frame.grid_columnconfigure(0, weight=1) 
            message_frame.grid_rowconfigure(0, weight=0) 
            message_frame.grid_rowconfigure(1, weight=0) 
            message_frame.grid_rowconfigure(2, weight=0) 

            icon_label = tk.Label(message_frame, font=FONTS["status_emoji"], bg=COLORS["card_bg"]["primary"])
            icon_label.grid(row=0, column=0, sticky="ew", pady=(2, 0)) 

            main_label = tk.Label(message_frame, font=FONTS["status_main"], bg=COLORS["card_bg"]["primary"], justify="center")
            main_label.grid(row=1, column=0, sticky="ew") 

            sub_label = tk.Label(message_frame, font=FONTS["status_sub"], bg=COLORS["card_bg"]["primary"], justify="center")
            sub_label.grid(row=2, column=0, sticky="ew", pady=(0, 2)) 
            
            log_frame = tk.Frame(main_status_frame, bg=COLORS["card_bg"]["primary"])
            log_frame.grid(row=2, column=0, sticky="nsew", pady=(PADDING["inner"], 0), padx=2)
            log_frame.grid_columnconfigure(0, weight=1)
            log_frame.grid_rowconfigure(0, weight=1)

            main_status_frame.grid_rowconfigure(0, weight=0) 
            main_status_frame.grid_rowconfigure(1, weight=0) 
            main_status_frame.grid_rowconfigure(2, weight=1) 

            style = ttk.Style(self)
            style.configure("ActivityLog.Treeview", 
                            font=FONTS["status_sub"], 
                            rowheight=int(FONTS["status_sub"][1] * 2.0),
                            fieldbackground=COLORS["card_bg"]["primary"],
                            background=COLORS["card_bg"]["primary"],
                            foreground=COLORS["text"])
            style.configure("ActivityLog.Treeview.Heading", 
                            font=FONTS["label"],
                            background=COLORS["card_bg"]["secondary"],
                            foreground=COLORS["text"])
            style.map("ActivityLog.Treeview",
                      background=[('selected', COLORS["accent"])],
                      foreground=[('selected', 'white')])

            log_tree = ttk.Treeview(log_frame, 
                                    columns=("Waktu", "Input"), 
                                    show="headings", 
                                    style="ActivityLog.Treeview",
                                    height=3) 
            
            log_tree.heading("Waktu", text="Waktu")
            log_tree.heading("Input", text="Input")
            log_tree.column("Waktu", width=65, stretch=False, anchor="w")
            log_tree.column("Input", width=100, stretch=True, anchor="w")

            log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=log_tree.yview)
            log_tree.configure(yscrollcommand=log_scroll.set)
            
            log_scroll.grid(row=0, column=1, sticky="ns")
            log_tree.grid(row=0, column=0, sticky="nsew")

            def add_to_log(input_type, timestamp):
                """Menambahkan entri baru ke tabel log aktivitas."""
                try:
                    time_str = timestamp.strftime('%H:%M:%S')
                    log_tree.insert("", 0, values=(time_str, input_type)) 
                    if len(log_tree.get_children()) > 50:
                        log_tree.delete(log_tree.get_children()[-1]) 
                except Exception as e:
                    print(f"Error adding to log: {e}")

            def blink_label(label, colors, delay=500, count=6):
                def _blink(i=0):
                    if i >= count: label.config(fg=colors[0]); return
                    label.config(fg=colors[i % len(colors)])
                    label.after(delay, _blink, i+1)
                _blink()
            def set_below():
                icon_label.config(text="👍", fg=status_good)
                main_label.config(text="Kecepatan kerja di bawah standar", fg=status_good)
                sub_label.config(text="Pertahankan kualitas", fg=COLORS["text"])
                state["last_warning_state"] = "below"
            def set_above():
                icon_label.config(text="🔥", fg=status_bad)
                main_label.config(text="Kecepatan kerja melebihi standar", fg=status_bad)
                sub_label.config(text="Utamakan keselamatan", fg=COLORS["text"])
                blink_label(main_label, [status_bad, "#ff6b6b"])
                current_time = datetime.now()
                if state.get("last_warning_state") != "above" or (current_time - state.get("last_speech_time", datetime.min)).total_seconds() > 30:
                    if user_idx == 1: self._play_audio_async([asset_path("open.mp3"), asset_path("peringatan user 1.mp3")])
                    elif user_idx == 2: self._play_audio_async([asset_path("open.mp3"), asset_path("peringatan user 2.mp3")])
                    elif user_idx == 3: self._play_audio_async([asset_path("open.mp3"), asset_path("peringatan user 3.mp3")])
                    state["last_speech_time"] = current_time
                    state["last_warning_state"] = "above"
            set_below()
            def update_output(key):
                if paused["flag"] or paused["finished"]: return
                
                now = datetime.now()
                add_to_log(key, now) 
                
                state["prod_count"] += 1
                vals["TOTAL"].config(text=str(int(vals["TOTAL"].cget("text"))+1))
                k_mapped = {"OK": "OK", "MISSWIRE": "NG WIRE", "MISSLOCATION": "NG LOKASI", "TIMER": "NG TIMER"}.get(key)
                if k_mapped in vals: vals[k_mapped].config(text=str(int(vals[k_mapped].cget("text"))+1))
                
                sp = 0.0 if state["last_time"] is None else (now-state["last_time"]).total_seconds()
                state["last_time"], state["total_time"] = now, state["total_time"]+sp
                avg = state["total_time"]/state["prod_count"] if state["prod_count"] > 0 else 0.0
                avg_lbl.config(text=f"{avg:.2f} s")
                (set_below if avg <= self.CTS else set_above)()
                if user_idx == 1: self.x1.append(state["prod_count"]); self.y1.append(sp)
                elif user_idx == 2: self.x2.append(state["prod_count"]); self.y2.append(sp)
                elif user_idx == 3: self.x3.append(state["prod_count"]); self.y3.append(sp)
                if self.update_chart_timer: self.after_cancel(self.update_chart_timer)
                self.update_chart_timer = self.after(250, self.update_chart)
            def start_timing():
                if paused["flag"] or paused["finished"] or state["is_timing"]: return
                state["is_timing"] = True
                state["timing_start_time"] = datetime.now()
                main_label.config(text="Proses produksi...", fg=COLORS["text"])
                sub_label.config(text="Menghitung Cycle Time", fg=COLORS["text"])
                icon_label.config(text="⏱️", fg=COLORS["text"])
            def stop_timing():
                if paused["flag"] or paused["finished"] or not state["is_timing"]: return
                now = datetime.now()
                
                add_to_log("OK", now)

                sp = (now - state["timing_start_time"]).total_seconds()
                state["prod_count"] += 1; state["total_time"] += sp
                avg = state["total_time"] / state["prod_count"] if state["prod_count"] > 0 else 0.0
                vals["TOTAL"].config(text=str(state["prod_count"]))
                avg_lbl.config(text=f"{avg:.2f} s")
                (set_below if avg <= self.CTS else set_above)()
                if user_idx == 2: self.x2.append(state["prod_count"]); self.y2.append(sp)
                elif user_idx == 3: self.x3.append(state["prod_count"]); self.y3.append(sp)
                if self.update_chart_timer: self.after_cancel(self.update_chart_timer)
                self.update_chart_timer = self.after(250, self.update_chart)
                state["is_timing"] = False; state["timing_start_time"] = None
            def panel_pause():
                if paused["finished"]: return
                paused["flag"] = True; self.user_pause_states[user_idx - 1] = True
                dlg = tk.Toplevel(self); dlg.title("Alasan Pause"); dlg.grab_set(); dlg.transient(self.controller); dlg.resizable(False, False)
                x = self.controller.winfo_x() + (self.controller.winfo_width()//2) - (dlg.winfo_reqwidth()//2)
                y = self.controller.winfo_y() + (self.controller.winfo_height()//2) - (dlg.winfo_reqheight()//2)
                dlg.geometry(f"+{x}+{y}")
                choice = tk.StringVar(value=reasons[0])
                tk.Label(dlg, text="Pilih Alasan Pause:", font=FONTS["label"], padx=10, pady=5).pack(pady=5, padx=10)
                for r in reasons: tk.Radiobutton(dlg, text=r, variable=choice, value=r, font=FONTS["status_sub"]).pack(anchor="w", padx=20)
                def ok_():
                    dlg.destroy()
                    ov = tk.Frame(panel_content_frame, bg="#CCCCCC", bd=2, relief="solid")
                    ov.place(relx=0, rely=0, relwidth=1, relheight=1)
                    tk.Label(ov, text=f"{short_name}\nPAUSE\n{choice.get()}", font=FONTS["status_main"], fg=COLORS["text"], bg="#CCCCCC", justify="center").pack(expand=True, pady=10)
                    tk.Button(ov, text="Lanjut", font=FONTS["label"], bg=COLORS["button"]["OK"], fg="#FFFFFF", relief="flat", command=lambda o=ov: resume(o)).pack(pady=10)
                    paused["overlay"] = ov
                tk.Button(dlg, text="OK", command=ok_, font=FONTS["label"], bg=COLORS["button"]["OK"], fg="#FFFFFF", relief="flat").pack(pady=10)
            def resume(ov):
                ov.destroy(); paused["flag"] = False; state["last_time"] = datetime.now()
                self.user_pause_states[user_idx - 1] = False
            def send_production_data_to_db(user_id, data):
                registration_no = f"REG-{user_id:03d}-{datetime.now().strftime('%H%M%S')}"
                production_date = datetime.now().strftime('%Y-%m-%d')
                tsql_query = f"""
                INSERT INTO dbo.production_recap (user_id, registration_no, production_date, line, daily_target, total_output, output_ok, ng_misswire, ng_misslocation, ng_timer, nilai)
                VALUES ({user_id}, '{registration_no}', '{production_date}', '{store.registered_line}', {data['daily_target']}, {data['total_output']}, {data['output_ok']}, {data['ng_misswire']}, {data['ng_misslocation']}, {data['ng_timer']}, '{data['grade']}')"""
                _, error = self._execute_tsql_query(tsql_query, self.DB_RECAP)
                if error: 
                    print(f"DB Error: Gagal kirim data: {error}")
                    return False
                else: 
                    print(f"Data {data['operator_name']} berhasil dikirim.")
                    return True
            def send_data_to_sps(user_id, data):
                filename = "produksi_sps.csv"
                file_exists = os.path.isfile(filename)
                try:
                    with open(filename, mode='a', newline='', encoding='utf-8') as f:
                        fieldnames = ['timestamp', 'user_id', 'operator_name', 'line', 'total_output', 'output_ok', 'ng_misswire', 'ng_misslocation', 'ng_timer', 'daily_target', 'avg_ct', 'grade']
                        writer = csv.DictWriter(f, fieldnames=fieldnames)
                        if not file_exists: writer.writeheader()
                        row_data = {**data, 'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'user_id': user_id, 'line': store.registered_line, 'avg_ct': f"{data['avg_ct']:.2f}"}
                        writer.writerow(row_data)
                    return True
                except Exception as e:
                    print(f"File Error: Gagal simpan CSV: {e}")
                    return False
            def panel_finish():
                if paused["finished"] or not messagebox.askyesno("Konfirmasi", f"Yakin akhiri sesi {operator_name}?"): return
                current_operator_name = operator_name
                get_val = lambda k: int(vals.get(k).cget("text")) if vals.get(k) else 0
                total, okc, ngmw, ngml, ngtm, tgt = get_val("TOTAL"), get_val("OK"), get_val("NG WIRE"), get_val("NG LOKASI"), get_val("NG TIMER"), get_val("TARGET")
                avg_ct = (state["total_time"]/state["prod_count"]) if state["prod_count"]>0 else 0.0
                ngtot = ngmw + ngtm + ngml
                if user_idx > 1 and okc == 0: okc = total - ngtot
                grade = "C"
                if tgt > 0 and ngtot == 0:
                    perc = (okc / tgt) * 100
                    if perc >= 91: grade = "A"
                    elif 80 <= perc <= 90: grade = "B"
                elif tgt == 0 and ngtot == 0 and okc > 0: grade = "A"
                production_data = {"operator_name": current_operator_name, "total_output": total, "output_ok": okc, "ng_misswire": ngmw, "ng_misslocation": ngml, "ng_timer": ngtm, "daily_target": tgt, "cts": self.CTS, "avg_ct": avg_ct, "grade": grade}
                threading.Thread(target=send_production_data_to_db, args=(user_id, production_data), daemon=True).start()
                threading.Thread(target=send_data_to_sps, args=(user_id, production_data), daemon=True).start()
                paused["finished"]=True
                btn_p.config(state="disabled"); btn_f.config(state="disabled")
                pop = tk.Toplevel(self); pop.title(f"Rangkuman {current_operator_name}"); pop.configure(bg=COLORS["chart_frame_bg"]); pop.resizable(False, False); pop.grab_set(); pop.transient(self.controller)
                pop.geometry(f"+{self.controller.winfo_x() + (self.controller.winfo_width()//2) - (pop.winfo_reqwidth()//2)}+{self.controller.winfo_y() + (self.controller.winfo_height()//2) - (pop.winfo_reqheight()//2)}")
                tk.Label(pop, text=f"Rangkuman Kinerja\n{current_operator_name}", font=FONTS["title"], bg=COLORS["chart_frame_bg"], fg=COLORS["text"]).pack(pady=(10,5))
                tbl = tk.Frame(pop, bg="white", bd=2, relief="solid"); tbl.pack(padx=20,pady=10,fill="both", expand=True); tbl.grid_columnconfigure(0, weight=1); tbl.grid_columnconfigure(1, weight=1)
                summary_all = [("TOTAL OUTPUT", total), ("OUTPUT OK", okc), ("NG MISSWIRE", ngmw), ("NG MISSLOCATION", ngml), ("NG TIMER", ngtm), ("DAILY TARGET", tgt), ("CTS (s)", f"{self.CTS:.2f}"), ("Avg CT (s)", f"{avg_ct:.2f}"), ("Nilai Akhir", grade)]
                summary = summary_all if user_idx == 1 else [item for item in summary_all if "NG " not in item[0] and "OUTPUT OK" not in item[0]]
                tk.Label(tbl, text="Parameter", font=FONTS["label"], bg="white", anchor="w").grid(row=0,column=0,sticky="ew",padx=8,pady=4)
                tk.Label(tbl, text="Nilai", font=FONTS["label"], bg="white", anchor="e").grid(row=0,column=1,sticky="ew",padx=8,pady=4)
                for i,(p,v) in enumerate(summary,1):
                    bgc = "#F7F7F7" if i%2==0 else "white"
                    tk.Label(tbl, text=p, font=FONTS["value"], bg=bgc, anchor="w").grid(row=i,column=0,sticky="ew",padx=8,pady=2)
                    tk.Label(tbl, text=str(v), font=FONTS["value"], bg=bgc, anchor="e").grid(row=i,column=1,sticky="ew",padx=8,pady=2)
                tk.Button(pop, text="Tutup", font=FONTS["label"], bg=COLORS["button"]["FINISH"], fg="#FFFFFF", command=pop.destroy, relief="flat").pack(pady=(0,10))
            button_frame = tk.Frame(panel_content_frame, bg=panel_bg)
            button_frame.grid(row=4, column=0, pady=(0, PADDING["outer"]), padx=PADDING["outer"], sticky="ew")
            button_frame.grid_columnconfigure(0, weight=1, uniform="button_pair")
            button_frame.grid_columnconfigure(1, weight=1, uniform="button_pair")
            btn_p = tk.Button(button_frame, text="PAUSE", bg=COLORS["button"]["PAUSE"], fg=COLORS["text"], font=FONTS["label"], relief="flat", command=panel_pause, bd=0, highlightthickness=0)
            btn_p.grid(row=0, column=0, padx=(0, PADDING["inner"]), pady=PADDING["inner"], sticky="ew", ipady=2)
            add_hover_effect(btn_p, COLORS["button"]["PAUSE"], "#e0a800")
            btn_f = tk.Button(button_frame, text="FINISH", bg=COLORS["button"]["FINISH"], fg="#FFFFFF", font=FONTS["label"], relief="flat", command=panel_finish, bd=0, highlightthickness=0)
            btn_f.grid(row=0, column=1, padx=(PADDING["inner"], 0), pady=PADDING["inner"], sticky="ew", ipady=2)
            add_hover_effect(btn_f, COLORS["button"]["FINISH"], "#cc0000")
            panel_canvas._update_output = update_output; panel_canvas._start_timing = start_timing; panel_canvas._stop_timing = stop_timing
            return panel_canvas

        def create_pace_panel(parent):
            panel_bg = COLORS["panel_bg"].get("pace", "#FFFFFF")
            panel_canvas = tk.Canvas(parent, bg=self["bg"], highlightthickness=0)
            panel_content_frame = tk.Frame(panel_canvas, bg=panel_bg)
            
            def on_panel_resize(event):
                panel_canvas.delete("all")
                shadow_offset = 4
                self.draw_rounded_rectangle(panel_canvas, shadow_offset, shadow_offset, event.width, event.height, radius=12, fill="#d1d9e6", outline="")
                self.draw_rounded_rectangle(panel_canvas, 0, 0, event.width - shadow_offset, event.height - shadow_offset, radius=12, fill=panel_bg, outline=COLORS["panel_border"], width=1)
                panel_canvas.create_window(10, 10, window=panel_content_frame, anchor="nw", width=event.width - 20 - shadow_offset, height=event.height - 20 - shadow_offset)
                panel_content_frame.config(width=event.width - 20 - shadow_offset, height=event.height - 20 - shadow_offset)
            
            panel_canvas.bind("<Configure>", on_panel_resize)
            panel_content_frame.pack(fill="both", expand=True, padx=PADDING["inner"], pady=PADDING["inner"])
            
            tk.Label(panel_content_frame, text="Pace Produksi", font=FONTS["pace_title"], fg=COLORS["text"], bg=panel_bg).pack(pady=(PADDING["inner"], PADDING["inner"]))
            
            main_content_frame = tk.Frame(panel_content_frame, bg=panel_bg)
            main_content_frame.pack(fill="both", expand=True, pady=0) 
            main_content_frame.grid_columnconfigure(0, weight=1)
            
            self.pace_cards = []
            for i in range(3):
                main_content_frame.grid_rowconfigure(i, weight=1)
                self.pace_cards.append(_create_pace_card(main_content_frame, i))
            return panel_canvas

        def _create_pace_card(parent, user_index):
            card = tk.Frame(parent, bg=COLORS["card_bg"]["primary"])
            card.grid(row=user_index, column=0, sticky="nsew", pady=(0, PADDING["inner"]), padx=2)
            card.grid_columnconfigure(0, weight=1)

            header_frame = tk.Frame(card, bg=COLORS["card_bg"]["primary"])
            header_frame.grid(row=0, column=0, sticky="ew", padx=PADDING["outer"], pady=(PADDING["inner"], 0))
            
            name_label = tk.Label(header_frame, text=f"User {user_index+1}", font=FONTS["pace_user"], fg=COLORS["text"], bg=COLORS["card_bg"]["primary"])
            name_label.pack(side="left")
            self.pace_name_labels.append(name_label)
            
            hour_lbl = tk.Label(header_frame, text="Jam ke-1", font=FONTS["pace_label"], fg=COLORS["text"], bg=COLORS["card_bg"]["primary"])
            hour_lbl.pack(side="right")
            self.pace_hour_labels.append(hour_lbl)

            data_frame = tk.Frame(card, bg=COLORS["card_bg"]["primary"])
            data_frame.grid(row=1, column=0, sticky="ew", padx=PADDING["outer"], pady=(2, 0))
            data_frame.grid_columnconfigure(0, weight=1) 
            data_frame.grid_columnconfigure(1, weight=0) 
            
            metric_frame = tk.Frame(data_frame, bg=COLORS["card_bg"]["primary"])
            metric_frame.grid(row=0, column=0, sticky="w")

            actual_lbl = tk.Label(metric_frame, text="0", font=FONTS["pace_value_large"], fg=COLORS["status_bar"]["good"], bg=COLORS["card_bg"]["primary"])
            actual_lbl.pack(side="left", anchor="s") 
            self.pace_actual_labels.append(actual_lbl)
            
            target_lbl = tk.Label(metric_frame, text="/ 0", font=FONTS["pace_value"], fg=COLORS["text"], bg=COLORS["card_bg"]["primary"])
            target_lbl.pack(side="left", anchor="s", pady=(0, 2)) 
            self.pace_target_labels.append(target_lbl)

            pause_frame = tk.Frame(data_frame, bg=COLORS["card_bg"]["primary"])
            pause_frame.grid(row=0, column=1, sticky="se") 
            
            tk.Label(pause_frame, text="Pause:", font=FONTS["pace_label"], fg=COLORS["text"], bg=COLORS["card_bg"]["primary"]).pack(side="left")
            pause_label = tk.Label(pause_frame, text="0 min", font=FONTS["pace_label"], fg=COLORS["text"], bg=COLORS["card_bg"]["primary"])
            pause_label.pack(side="left", padx=(PADDING["inner"], 0))
            self.pace_pause_labels.append(pause_label)

            bar_height = 8
            pace_bar_canvas = tk.Canvas(card, bg=COLORS["card_bg"]["primary"], height=bar_height, highlightthickness=0)
            pace_bar_canvas.grid(row=2, column=0, sticky="ew", padx=PADDING["outer"], pady=PADDING["inner"])
            pace_bar_canvas.create_rectangle(0, 0, 1, bar_height, fill=COLORS["pace_bar"]["trough"], outline="", tags="trough")
            pace_bar_canvas.create_rectangle(0, 0, 1, bar_height, fill=COLORS["pace_bar"]["ahead"], outline="", tags="progress")
            pace_bar_canvas.create_rectangle(0, 0, 1, bar_height, fill=COLORS["pace_bar"]["marker"], outline="", tags="marker")
            self.pace_bar_canvas_refs.append(pace_bar_canvas)

            status_frame = tk.Frame(card, bg=COLORS["card_bg"]["primary"])
            status_frame.grid(row=3, column=0, sticky="ew", padx=PADDING["outer"], pady=(0, PADDING["inner"]))
            status_frame.grid_columnconfigure(0, weight=1) 
            status_frame.grid_columnconfigure(1, weight=0) 
            
            delta_lbl = tk.Label(status_frame, text="-", font=FONTS["pace_status"], bg=COLORS["card_bg"]["primary"])
            delta_lbl.grid(row=0, column=0, sticky="w")
            self.pace_delta_labels.append(delta_lbl)
            
            status_label = tk.Label(status_frame, text="...", font=FONTS["pace_label"], fg="#555", bg="#f0f0f0", padx=4, pady=1, relief="solid", bd=1)
            status_label.grid(row=0, column=1, sticky="e")
            self.pace_status_labels.append(status_label)
            
            return card

        panel_padx, panel_pady = PADDING["inner"], PADDING["inner"]
        self.panel1 = create_user_panel(self, store.user_names[0] or "User 1", COLORS["status_bar"]["good"], COLORS["status_bar"]["bad"], 1, 1, "REG-001", store.registered_line)
        self.panel1.grid(row=0, column=0, padx=(panel_padx*2, panel_padx), pady=(PADDING["outer"], panel_pady), sticky="nsew")
        self.panel2 = create_user_panel(self, store.user_names[1] or "User 2", COLORS["status_bar"]["good"], COLORS["status_bar"]["bad"], 2, 2, "REG-002", store.registered_line)
        self.panel2.grid(row=0, column=1, padx=panel_padx, pady=(PADDING["outer"], panel_pady), sticky="nsew")
        self.panel3 = create_user_panel(self, store.user_names[2] or "User 3", COLORS["status_bar"]["good"], COLORS["status_bar"]["bad"], 3, 3, "REG-003", store.registered_line)
        self.panel3.grid(row=0, column=2, padx=panel_padx, pady=(PADDING["outer"], panel_pady), sticky="nsew")
        self.pace_panel = create_pace_panel(self)
        self.pace_panel.grid(row=0, column=3, padx=(panel_padx, panel_padx*2), pady=(PADDING["outer"], panel_pady), sticky="nsew")
        self.user_panels = [self.panel1, self.panel2, self.panel3]

        grafik_container = tk.Frame(self, bg=self["bg"])
        grafik_container.grid(row=1, column=0, columnspan=4, sticky="nsew", padx=PADDING["outer"], pady=PADDING["inner"])
        grafik_canvas = tk.Canvas(grafik_container, bg=self["bg"], highlightthickness=0)
        grafik_canvas.pack(fill="both", expand=True)
        grafik_frame_content = tk.Frame(grafik_canvas, bg=COLORS["chart_frame_bg"])
        def on_grafik_resize(event):
            grafik_canvas.delete("all")
            self.draw_sharp_rectangle(grafik_canvas, 0, 0, event.width, event.height, fill=COLORS["chart_frame_bg"], outline=COLORS["panel_border"], width=1)
            grafik_canvas.create_window(10, 10, window=grafik_frame_content, anchor="nw", width=event.width-20, height=event.height-20)
        grafik_canvas.bind("<Configure>", on_grafik_resize)
        tk.Label(grafik_frame_content, text="Grafik Waktu Produksi per Pcs", font=FONTS["title"], fg=COLORS["text"], bg=COLORS["chart_frame_bg"]).pack(pady=(5,2))
        self.fig, self.ax = plt.subplots(figsize=(8, 5), facecolor=COLORS["chart_frame_bg"])
        self.canvas = FigureCanvasTkAgg(self.fig, master=grafik_frame_content)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=(0, 5))

        self.x1, self.y1, self.x2, self.y2, self.x3, self.y3 = [], [], [], [], [], []
        self.CTS = 0.0

        def update_chart():
            self.ax.clear(); self.ax.set_facecolor(COLORS["chart_frame_bg"])
            labels = [' '.join(n.split()[:2]) if n else f'User {i+1}' for i, n in enumerate(store.user_names)]
            marker_size = 3
            if self.active_roles[0]: self.ax.plot(self.x1, self.y1, label=labels[0], color=COLORS["chart_line"]["user1"], linewidth=1.5, marker='o', markersize=marker_size)
            if self.active_roles[1]: self.ax.plot(self.x2, self.y2, label=labels[1], color=COLORS["chart_line"]["user2"], linewidth=1.5, marker='o', markersize=marker_size)
            if self.active_roles[2]: self.ax.plot(self.x3, self.y3, label=labels[2], color=COLORS["chart_line"]["user3"], linewidth=1.5, marker='o', markersize=marker_size)
            if self.CTS > 0: self.ax.axhline(y=self.CTS, linestyle="--", linewidth=1.5, label=f"CTS ({self.CTS:.2f}s)", color=COLORS["status_bar"]["bad"])
            self.ax.grid(True, linestyle='--', alpha=0.5, color=COLORS["chart_grid"])
            label_fontsize = 8
            tick_fontsize = 7
            legend_fontsize = 7
            self.ax.set_xlabel("Produksi ke-", color=COLORS["chart_text"], fontsize=label_fontsize)
            self.ax.set_ylabel("Waktu (s)", color=COLORS["chart_text"], fontsize=label_fontsize)
            self.ax.tick_params(colors=COLORS["chart_text"], labelsize=tick_fontsize)
            for spine in self.ax.spines.values(): spine.set_color(COLORS["panel_border"])
            if any(self.active_roles): self.ax.legend(frameon=False, fontsize=legend_fontsize, labelcolor=COLORS["text"])
            self.fig.tight_layout(pad=0.5);
            self.canvas.draw()
        self.update_chart = update_chart

        bottom_status_bar = tk.Frame(self, bg=COLORS["card_bg"]["primary"], relief="solid", bd=1, height=35)
        bottom_status_bar.grid(row=2, column=0, columnspan=4, sticky="nsew", padx=PADDING["outer"], pady=(PADDING["inner"], PADDING["outer"]))
        bottom_status_bar.grid_propagate(False)
        bottom_status_bar.grid_columnconfigure(0, weight=1); bottom_status_bar.grid_columnconfigure(1, weight=1); bottom_status_bar.grid_columnconfigure(2, weight=1)

        def _shutdown_application():
            if messagebox.askokcancel("Keluar", "Yakin ingin menutup aplikasi?"):
                if self.datetime_job_id: self.after_cancel(self.datetime_job_id)
                if self.pace_update_job_id: self.after_cancel(self.pace_update_job_id)
                self._stop_serial = True; self.controller.destroy()

        bottom_left_container = tk.Frame(bottom_status_bar, bg=COLORS["card_bg"]["primary"])
        bottom_left_container.grid(row=0, column=0, sticky="w", padx=10, pady=5)
        btn_close_all = tk.Button(bottom_left_container, text="Tutup Aplikasi", font=FONTS["label"], bg=COLORS["button"]["FINISH"], fg="white", relief="flat", command=_shutdown_application)
        btn_close_all.pack(side="left", padx=(0, 10)); add_hover_effect(btn_close_all, COLORS["button"]["FINISH"], "#cc0000")
        self.weather_frame = tk.Frame(bottom_left_container, bg=COLORS["card_bg"]["primary"]); self.weather_frame.pack(side="left")
        self.datetime_label = tk.Label(bottom_status_bar, text="", font=FONTS["bottom_status"], fg=COLORS["text"], bg=COLORS["card_bg"]["primary"])
        self.datetime_label.grid(row=0, column=2, sticky="e", padx=10, pady=5)
        company_logo_label = tk.Label(bottom_status_bar, text="© 2025 Indoprima Smart Production", font=FONTS["bottom_status"], fg=COLORS["text"], bg=COLORS["card_bg"]["primary"])
        company_logo_label.grid(row=0, column=1, sticky="nsew")

        def update_datetime():
            now = datetime.now(); weather_text = "Nganjuk: 28°C Cerah"
            for w in self.weather_frame.winfo_children(): w.destroy()
            tk.Label(self.weather_frame, text=weather_text, font=FONTS["bottom_status"], fg=COLORS["text"], bg=COLORS["card_bg"]["primary"]).pack(side="left")
            hari_map = {"Monday": "Senin", "Tuesday": "Selasa", "Wednesday": "Rabu", "Thursday": "Kamis", "Friday": "Jumat", "Saturday": "Sabtu", "Sunday": "Minggu"}
            bulan_map = {"January": "Jan", "February": "Feb", "March": "Mar", "April": "Apr", "May": "Mei", "June": "Jun", "July": "Jul", "August": "Ags", "September": "Sep", "October": "Okt", "November": "Nov", "December": "Des"}
            hari = hari_map.get(now.strftime('%A'), ''); bulan = bulan_map.get(now.strftime('%B'), '')
            self.datetime_label.config(text=f"{hari}, {now.day} {bulan} {now.year}  {now.strftime('%H:%M:%S')}")
            self.datetime_job_id = self.after(1000, update_datetime)
        update_datetime()
        threading.Thread(target=self._serial_listener, args=(self.panel1, self.panel2, self.panel3), daemon=True).start()

        if self.DEVELOPER_MODE:
            self.controller.bind("<Key>", self._on_dev_key_press)
            print("✅ Developer mode ON. Gunakan a,s,d,q,w,e,l untuk test.")

    def _on_dev_key_press(self, event):
        key = event.keysym.lower()
        key_map = {
            'a': (0, "OK", "USER 1 OK"), 's': (1, "OK", "USER 2 OK"), 'd': (2, "OK", "USER 3 OK"),
            'q': (0, "MISSWIRE", "USER 1 NG MISSWIRE"), 'w': (0, "MISSLOCATION", "USER 1 NG MISSLOCATION"), 'e': (0, "TIMER", "USER 1 NG TIMER")
        }
        if key in key_map:
            user_idx, out_type, msg = key_map[key]
            if self.active_roles[user_idx]:
                print(f"DEV_MODE: {msg}")
                self.user_panels[user_idx]._update_output(out_type)
        elif key == 'l':
            print("DEV_MODE: Maju 1 jam")
            for i in range(len(self.user_total_work_duration)): self.user_total_work_duration[i] += timedelta(hours=1)
            if self.pace_update_job_id: self.after_cancel(self.pace_update_job_id)
            self._update_pace_panel()
        self.controller.focus_set()

    def _play_audio_async(self, file_paths):
        if self.audio_engine: threading.Thread(target=self._play_audio, args=(file_paths,), daemon=True).start()

    def _play_audio(self, file_paths):
        try:
            for file_path in file_paths:
                if os.path.exists(file_path):
                    sound = self.audio_engine.Sound(file_path)
                    sound.play()
                    while self.audio_engine.get_busy(): time.sleep(0.1)
        except Exception as e: print(f"Audio playback error: {e}")

    def _execute_tsql_query(self, query, database, as_dict=False):
        try:
            cmd = ["tsql", "-H", self.SERVER, "-p", self.PORT, "-U", self.USER, "-P", self.PASS]
            sql_input = f"use {database}\ngo\n{query}\ngo\nexit\ngo\n"
            proc = subprocess.run(cmd, input=sql_input, text=True, capture_output=True, timeout=10, encoding='utf-8')
            if proc.returncode != 0:
                err = proc.stderr if proc.stderr else proc.stdout
                return [], "\n".join([l for l in err.splitlines() if "Msg" in l]) or "Gagal eksekusi tsql."
            lines = proc.stdout.splitlines(); headers = []; results = []; data_started = False
            for i, line in enumerate(lines):
                if not line.strip() or 'rows affected' in line or line.strip().startswith('('): continue
                if i > 0 and lines[i-1].strip().startswith('-'):
                    headers = [h.strip() for h in line.split()]; data_started = True; continue
                if data_started and headers:
                    vals = [v.strip() for v in line.split()]
                    if len(vals) == len(headers): results.append(dict(zip(headers, vals)) if as_dict else vals)
            return results, None
        except FileNotFoundError: return [], "'tsql' tidak ditemukan."
        except subprocess.TimeoutExpired: return [], "Koneksi database timeout."
        except Exception as e: return [], f"Error tak terduga: {e}"

    def create_placeholder_photo_user(self, w=100, h=100):
        img = Image.new("RGB", (w, h), color=COLORS["photo_bg"]); draw = ImageDraw.Draw(img)
        draw.rectangle((0, 0, w-1, h-1), outline=COLORS["panel_border"], width=1)
        return ImageTk.PhotoImage(img)

    def _load_local_photo_thread(self, noreg, target_label, size, placeholder):
        extensions = ['.jpg', '.png', '.jpeg', '.jfif', '.tiff', '.bmp']; found = False
        for ext in extensions:
            local_path = asset_path(f"{noreg}{ext}")
            if os.path.exists(local_path):
                try:
                    image = Image.open(local_path).resize(size, Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(image)
                    self.after(0, self._update_photo_widget, target_label, photo); found = True; break
                except Exception as e: print(f"Gagal load foto lokal: {local_path} - {e}")
        if not found: self.after(0, self._update_photo_widget, target_label, placeholder)

    def _update_photo_widget(self, label, photo):
        if label and label.winfo_exists(): label.config(image=photo); label.image = photo

    # =---------------------------------------------------------------------------------
    # ========== FUNGSI SERIAL LISTENER BARU (VERSI SCAN CERDAS) ==========
    # ---------------------------------------------------------------------------------
    
    def _serial_listener(self, panel1, panel2, panel3):
        print("✅ Serial listener thread started.")
        port, ser, errors = None, None, 0
        
        while not self._stop_serial:
            
            # --- FASE 1: Penemuan / Koneksi ---
            if not port:
                port_to_try = None
                
                # --- Langkah 1.1: Coba port terakhir yang diketahui (jika ada) ---
                if self.last_known_port:
                    print(f"🔌 Mencoba 'Handshake Cepat' di: {self.last_known_port}...")
                    port_to_try = self.last_known_port
                
                # --- Langkah 1.2: Coba 'Handshake Cepat' ---
                if port_to_try:
                    temp_ser = None 
                    try:
                        temp_ser = serial.Serial(port_to_try, self.baud_rate, timeout=0.5) 
                        time.sleep(0.5) 
                        
                        temp_ser.write(b'PYTHON_READY\n')
                        response = temp_ser.readline().decode("utf-8", "ignore").strip()
                        if response == "ARDUINO_READY":
                            port = port_to_try
                            ser = temp_ser
                            errors = 0
                            ser.flushInput()
                            ser.write(b'oke\n')
                            print(f"✅✅✅ Terhubung kembali (cepat) di port {port}!")
                        else:
                            print(f"    -> Gagal verifikasi (cepat) di {port_to_try}.")
                            if temp_ser: temp_ser.close()
                    except Exception as e:
                        print(f"    -> Gagal terhubung (cepat) ke {port_to_try}: {e}.")
                        if temp_ser: temp_ser.close()
                
                # --- Langkah 1.3: Jika 'Handshake Cepat' gagal, lakukan SCAN PENUH (YANG LEBIH PINTAR) ---
                if not port:
                    print("🔍 Mencari port Arduino baru (Scan Penuh & Cerdas)...")
                    
                    # === PERBAIKAN UTAMA: Filter port berbahaya ===
                    all_ports = list_ports.comports()
                    candidate_ports = []
                    # Keywords untuk Windows, Mac, dan Linux
                    keywords = ['arduino', 'usb-serial', 'ch340', 'ttyusb', 'ttyacm', 'com'] 
                    
                    print(f"    -> Ditemukan {len(all_ports)} port. Memfilter...")
                    for p in all_ports:
                        # Gabungkan semua info port ke dalam satu string lowercase
                        port_info = f"{p.device} {p.description} {p.manufacturer} {p.hwid}".lower()
                        
                        # Cek apakah ada keyword yang cocok
                        has_keyword = any(keyword in port_info for keyword in keywords)
                        
                        # Khusus Windows: Hindari port COM rendah (COM1-4) kecuali ada keyword Arduino
                        is_low_com_port = False
                        if os.name == 'nt': # Cek jika OS adalah Windows
                            try:
                                com_num = int(re.search(r'COM(\d+)', p.device).group(1))
                                if com_num <= 4 and not any(k in port_info for k in ['arduino', 'ch340']):
                                    is_low_com_port = True
                            except:
                                pass # Bukan port COM standar

                        if has_keyword and not is_low_com_port:
                            candidate_ports.append(p)
                            print(f"        -> ✅ Kandidat: {p.device} ({p.description})")
                        else:
                            print(f"        -> ❌ Diabaikan: {p.device} ({p.description})") 
                    
                    # Sekarang kita hanya mencoba port yang sudah difilter
                    for p in candidate_ports:
                        temp_ser = None 
                        try:
                            print(f"    -> Mencoba {p.device}...")
                            temp_ser = serial.Serial(p.device, self.baud_rate, timeout=2) 
                            time.sleep(2) 
                            
                            temp_ser.write(b'PYTHON_READY\n')
                            response = temp_ser.readline().decode("utf-8", "ignore").strip()
                            if response == "ARDUINO_READY":
                                port = p.device
                                ser = temp_ser
                                self.last_known_port = port  # Simpan port baru di ingatan
                                errors = 0
                                ser.flushInput()
                                ser.write(b'oke\n')
                                print(f"✅✅✅ Arduino terverifikasi dan terhubung di {port}!")
                                break # Sukses, keluar dari loop 'for'
                            else:
                                print(f"    -> Gagal verifikasi di {p.device} (respons: '{response}')")
                                if temp_ser: temp_ser.close()
                        except Exception as e:
                            print(f"    -> Error saat mencoba {p.device}: {e}")
                            if temp_ser: temp_ser.close()
                
                # --- Langkah 1.4: Jika scan penuh juga gagal, tunggu ---
                if not port: 
                    print("...Arduino tidak ditemukan, mencoba lagi dalam 5 detik.")
                    time.sleep(5) 
            
            # --- FASE 2: Operasi Normal (Membaca data) ---
            if port and ser:
                try:
                    line = ser.readline().decode("utf-8", "ignore").strip()
                    if line:
                        print(f"SERIAL <-- [ {line} ]"); errors = 0
                        actions = {
                            "1": panel1._start_timing, "2": panel1._stop_timing,
                            "3": panel2._start_timing, "4": panel2._stop_timing,
                            "5": panel3._start_timing, "6": panel3._stop_timing
                        }
                        if line in actions: self.after(0, actions[line])
                        elif line.startswith("USER1 OK"): self.after(0, panel1._update_output, line.split('_')[1])
                
                except Exception as e:
                    # Terjadi Disconnect!
                    print(f"🔌 Koneksi serial di {port} terputus: {e}"); errors += 1
                    if ser: ser.close()
                    ser = None
                    port = None # Memicu FASE 1 (Discovery) di loop berikutnya
                    print("...Koneksi terputus. Mencoba 'Handshake Cepat'...")
                    time.sleep(1) 

            time.sleep(0.01) # Loop delay
            
    # ---------------------------------------------------------------------------------
    # ========== AKHIR FUNGSI SERIAL LISTENER BARU ==============================
    # ---------------------------------------------------------------------------------


    def _update_pace_panel(self):
        if self.last_update_time is None:
            self.pace_update_job_id = self.after(1000, self._update_pace_panel); return
        now = datetime.now(); time_delta = now - self.last_update_time; self.last_update_time = now
        for i in range(3):
            if not self.active_roles[i] or i >= len(self.total_labels_ref): continue
            if not self.user_pause_states[i]: self.user_total_work_duration[i] += time_delta
            else: self.user_total_pause_duration[i] += time_delta
            work_sec = self.user_total_work_duration[i].total_seconds()
            hour_idx = int(work_sec // 3600)
            total_prod = int(self.total_labels_ref[i].cget("text"))
            while hour_idx >= len(self.production_at_hour_start[i]):
                self.production_at_hour_start[i].append(total_prod)
            if hour_idx > self.user_current_hour[i]:
                if self.user_current_hour[i] >= 0:
                    prod_last = self.production_at_hour_start[i][hour_idx] - self.production_at_hour_start[i][self.user_current_hour[i]]
                    self.user_remaining_target[i] = max(0, self.user_remaining_target[i] - prod_last)
                if hour_idx < len(self.hourly_distribution):
                    rem_dist = self.hourly_distribution[hour_idx:]; sum_rem = sum(rem_dist)
                    self.user_hourly_target[i] = (rem_dist[0] / sum_rem) * self.user_remaining_target[i] if sum_rem > 0 else 0
                else: self.user_hourly_target[i] = 0
                self.user_current_hour[i] = hour_idx
            hourly_tgt = self.user_hourly_target[i]
            actual_hour = total_prod - self.production_at_hour_start[i][hour_idx]
            sec_in_hour = work_sec % 3600
            tgt_moment = hourly_tgt * (sec_in_hour / 3600.0)
            delta = actual_hour - tgt_moment
            self.pace_hour_labels[i].config(text=f"Jam ke-{hour_idx + 1}")
            self.pace_actual_labels[i].config(text=str(actual_hour))
            self.pace_target_labels[i].config(text=f"/ {int(hourly_tgt)} pcs")
            self.pace_pause_labels[i].config(text=f"{int(self.user_total_pause_duration[i].total_seconds()/60)} min")
            if delta > 1.0: status, color, badge, bg, fg = f"+{delta:.0f} pcs unggul", COLORS["pace_bar"]["ahead"], "UNGGUL", COLORS["pace_status_bg"]["ahead"], COLORS["pace_status_fg"]["ahead"]
            elif delta < -1.0: status, color, badge, bg, fg = f"{delta:.0f} pcs tertinggal", COLORS["pace_bar"]["danger"], "TERTINGGAL", COLORS["pace_status_bg"]["behind"], COLORS["pace_status_fg"]["behind"]
            else: status, color, badge, bg, fg = "Sesuai target", COLORS["pace_bar"]["ahead"], "ON TARGET", COLORS["pace_status_bg"]["on_target"], COLORS["pace_status_fg"]["on_target"]
            self.pace_status_labels[i].config(text=badge, bg=bg, fg=fg)
            self.pace_delta_labels[i].config(text=status, fg=color)
            self.pace_actual_labels[i].config(fg=color)
            canvas = self.pace_bar_canvas_refs[i]; c_w = canvas.winfo_width(); c_h = canvas.winfo_height()
            if c_w <= 1: continue
            prog_r = actual_hour / hourly_tgt if hourly_tgt > 0 else 0; mark_r = tgt_moment / hourly_tgt if hourly_tgt > 0 else 0
            canvas.coords("trough", 0, 0, c_w, c_h); canvas.coords("progress", 0, 0, c_w * prog_r, c_h); canvas.itemconfig("progress", fill=color)
            canvas.coords("marker", c_w * mark_r - 1, 0, c_w * mark_r + 1, c_h)
        self.pace_update_job_id = self.after(1000, self._update_pace_panel)

    def on_show(self):
        self.controller.focus_set()
        self.active_roles = getattr(store, 'active_operator_roles', [True, True, True])
        for i, panel in enumerate(self.user_panels):
            panel.grid()
            if not self.active_roles[i]:
                if not self.user_panel_overlays[i]:
                    ov = tk.Frame(panel, bg="#b0b0b0")
                    tk.Label(ov, text="OFF/PERBAIKAN", font=("Segoe UI", 22, "bold"), fg="white", bg="#b0b0b0").pack(expand=True)
                    self.user_panel_overlays[i] = ov
                self.user_panel_overlays[i].place(relx=0, rely=0, relwidth=1, relheight=1)
            elif self.user_panel_overlays[i]:
                self.user_panel_overlays[i].place_forget()
        if hasattr(self, 'pace_cards'):
            for i, card in enumerate(self.pace_cards): card.grid() if self.active_roles[i] else card.grid_remove()
        self.CTS = (28800.0 / store.target_output) if store.target_output > 0 else 0.0
        self.x1, self.y1, self.x2, self.y2, self.x3, self.y3 = [], [], [], [], [], []
        for lbl in self.daily_target_labels: lbl.config(text=str(store.target_output or 0))
        for lbl in self.cts_labels: lbl.config(text=f"{self.CTS:.2f} s")
        for i in range(len(self.user_name_labels)):
            name = store.user_names[i] or f"USER {i+1}"
            self.user_name_labels[i].config(text=name)
            if i < len(self.pace_name_labels): self.pace_name_labels[i].config(text=' '.join(name.split()[:2]))
        for lbl in self.user_line_labels_refs: lbl.config(text=store.registered_line)
        for lbl in self.daily_target_labels: lbl.config(text=str(store.target_output or 0))
        self.update_chart()
        size = (70, 70); placeholder = self.create_placeholder_photo_user(*size)
        for i, photo_lbl in enumerate(self.user_photo_labels):
            if self.active_roles[i] and i < len(store.operator_noregs) and store.operator_noregs[i]:
                threading.Thread(target=self._load_local_photo_thread, args=(store.operator_noregs[i], photo_lbl, size, placeholder), daemon=True).start()
        if self.pace_update_job_id: self.after_cancel(self.pace_update_job_id)
        self.user_pause_states = [False] * 3
        self.user_total_work_duration = [timedelta(0)] * 3
        self.user_total_pause_duration = [timedelta(0)] * 3
        self.last_update_time = datetime.now()
        total_target = store.target_output or 0
        self.user_remaining_target = [total_target] * 3
        self.user_hourly_target = [total_target * self.hourly_distribution[0]] * 3
        self.user_current_hour = [-1] * 3
        self.production_at_hour_start = [[0]] * 3
        for i, lbl in enumerate(self.total_labels_ref):
            try: self.production_at_hour_start[i][0] = int(lbl.cget("text"))
            except: self.production_at_hour_start[i][0] = 0
        self._update_pace_panel();