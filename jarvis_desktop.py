import tkinter as tk
from tkinter import messagebox, scrolledtext
import threading
import requests
import json
import time
import math

class JarvisDesktopApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Jarvis")
        self.root.geometry("820x600")
        
        # Make the window borderless for a sleek desktop overlay look
        self.root.overrideredirect(True)
        
        # Palette from jarvisapp.in
        self.c_bg = "#030810"
        self.c_bg_elevated = "#060f1c"
        self.c_bg_card = "#081526"
        self.c_cyan = "#4fe0ff"
        self.c_cyan_dim = "#1a4a5c"
        self.c_violet = "#8a6cff"
        self.c_text_primary = "#e8f6fa"
        self.c_text_secondary = "#8aa6b3"
        self.c_text_tertiary = "#45606c"
        self.c_border = "#1f2f3f"

        self.root.configure(bg=self.c_bg)

        self.backend_url = "http://127.0.0.1:8000"
        self.auth_token = ""
        self.is_listening = False
        self.hologram_angle = 0
        self.pulse_radius = 50
        self.pulse_direction = 1

        self.setup_border()
        self.build_custom_title_bar()
        self.build_ui()
        self.start_animations()
        self.auto_login()

    def setup_border(self):
        # Create a cyan highlight border around the entire window
        self.root.config(highlightbackground=self.c_cyan, highlightcolor=self.c_cyan, highlightthickness=1)

    def build_custom_title_bar(self):
        # Custom Title Bar
        self.title_bar = tk.Frame(self.root, bg=self.c_bg_elevated, height=36)
        self.title_bar.pack(fill="x", side="top")
        self.title_bar.pack_propagate(False)

        # Draggable binding events
        self.title_bar.bind("<Button-1>", self.start_drag)
        self.title_bar.bind("<B1-Motion>", self.drag_window)

        # Brand / Logo Orb symbol
        logo_frame = tk.Frame(self.title_bar, bg=self.c_bg_elevated)
        logo_frame.pack(side="left", padx=12)

        self.logo_canvas = tk.Canvas(logo_frame, width=16, height=16, bg=self.c_bg_elevated, highlightthickness=0)
        self.logo_canvas.pack(side="left")
        self.logo_canvas.create_oval(2, 2, 14, 14, outline=self.c_cyan, width=1.5)
        self.logo_canvas.create_oval(6, 6, 10, 10, fill=self.c_cyan, outline="")

        title_lbl = tk.Label(logo_frame, text="JARVIS", font=("Space Grotesk", 10, "bold"), fg=self.c_text_primary, bg=self.c_bg_elevated)
        title_lbl.pack(side="left", padx=6)

        # Window Controls (Close & Minimize)
        close_btn = tk.Button(self.title_bar, text="✕", font=("Consolas", 10), bg=self.c_bg_elevated, fg=self.c_text_secondary, activebackground="#ff5f56", activeforeground="#ffffff", bd=0, command=self.root.quit, width=4)
        close_btn.pack(side="right", fill="y")
        close_btn.bind("<Enter>", lambda e: close_btn.configure(fg="#ffffff", bg="#e81123"))
        close_btn.bind("<Leave>", lambda e: close_btn.configure(fg=self.c_text_secondary, bg=self.c_bg_elevated))

        min_btn = tk.Button(self.title_bar, text="—", font=("Consolas", 10), bg=self.c_bg_elevated, fg=self.c_text_secondary, activebackground=self.c_bg_card, activeforeground=self.c_cyan, bd=0, command=self.minimize_window, width=4)
        min_btn.pack(side="right", fill="y")
        min_btn.bind("<Enter>", lambda e: min_btn.configure(fg="#ffffff", bg=self.c_bg_card))
        min_btn.bind("<Leave>", lambda e: min_btn.configure(fg=self.c_text_secondary, bg=self.c_bg_elevated))

    def build_ui(self):
        # Main client wrapper
        client_frame = tk.Frame(self.root, bg=self.c_bg)
        client_frame.pack(fill="both", expand=True, padx=20, pady=15)

        # ── Middle Panels Grid ──────────────────────────────────────
        mid_grid = tk.Frame(client_frame, bg=self.c_bg)
        mid_grid.pack(fill="both", expand=True)

        # Left Column: Radial Brain & Presets
        left_pane = tk.Frame(mid_grid, bg=self.c_bg, width=280)
        left_pane.pack(side="left", fill="both", padx=(0, 15))

        # Holographic voice assistant orb
        self.holo_canvas = tk.Canvas(left_pane, width=240, height=240, bg=self.c_bg, highlightthickness=0)
        self.holo_canvas.pack(pady=(5, 10))

        # Presets frame (Minimalist container)
        preset_box = tk.Frame(left_pane, bg=self.c_bg_card, highlightbackground=self.c_border, highlightthickness=1, bd=0)
        preset_box.pack(fill="x", pady=5)

        preset_header = tk.Label(preset_box, text="CHAINED PRESETS", font=("Space Grotesk", 8, "bold"), fg=self.c_cyan, bg=self.c_bg_card, pady=6)
        preset_header.pack(fill="x", borderwidth=0)

        presets = [
            ("🔌 Connect YouTube Channel", "connect youtube channel Marketing then create video project Machine Learning Tutorial"),
            ("🎙️ Run AI Content Studio", "generate video assets then schedule video upload"),
            ("📦 Compact db backup", "backup database then get sla metrics"),
            ("🛡️ View security audit logs", "audit logs then get sla metrics")
        ]

        for label, query in presets:
            btn = tk.Button(preset_box, text=label, font=("Inter", 8), bg=self.c_bg_elevated, fg=self.c_text_secondary, activebackground=self.c_cyan, activeforeground=self.c_bg, bd=0, height=2, anchor="w", padx=10, command=lambda q=query: self.set_query_and_execute(q))
            btn.pack(fill="x", padx=5, pady=2)
            btn.bind("<Enter>", lambda e, b=btn: b.configure(fg=self.c_cyan, bg=self.c_bg_card))
            btn.bind("<Leave>", lambda e, b=btn: b.configure(fg=self.c_text_secondary, bg=self.c_bg_elevated))

        # Right Column: Terminal console outputs
        right_pane = tk.Frame(mid_grid, bg=self.c_bg)
        right_pane.pack(side="right", fill="both", expand=True)

        # Terminal Log panel
        log_box = tk.Frame(right_pane, bg=self.c_bg_card, highlightbackground=self.c_border, highlightthickness=1)
        log_box.pack(fill="both", expand=True)

        log_hdr = tk.Label(log_box, text="TACTICAL CONSOLE", font=("Space Grotesk", 8, "bold"), fg=self.c_cyan, bg=self.c_bg_card, pady=6)
        log_hdr.pack(fill="x")

        self.console = scrolledtext.ScrolledText(log_box, bg=self.c_bg_elevated, fg=self.c_text_primary, insertbackground=self.c_cyan, font=("JetBrains Mono", 9), bd=0, highlightthickness=0)
        self.console.pack(fill="both", expand=True, padx=6, pady=6)
        self.console.insert(tk.END, ">>> System initialized. Secure connection established.\n")
        self.console.configure(state="disabled")

        # Vocal read out panel
        vocal_box = tk.Frame(right_pane, bg=self.c_bg_card, highlightbackground=self.c_border, highlightthickness=1)
        vocal_box.pack(fill="x", pady=(15, 0))

        vocal_hdr = tk.Label(vocal_box, text="VOCAL SYNTHESIZER READOUT", font=("Space Grotesk", 8, "bold"), fg=self.c_cyan, bg=self.c_bg_card, pady=5)
        vocal_hdr.pack(fill="x")

        self.vocal_txt = tk.Label(vocal_box, text="Jarvis neural assistant ready for instruction...", font=("Inter", 9, "italic"), fg=self.c_text_secondary, bg=self.c_bg_elevated, anchor="w", padx=12, pady=10, wraplength=460)
        self.vocal_txt.pack(fill="x", padx=5, pady=5)

        # ── Bottom Command Input ────────────────────────────────────
        bottom_hud = tk.Frame(client_frame, bg=self.c_bg, height=50)
        bottom_hud.pack(fill="x", side="bottom", pady=(15, 0))

        self.input_entry = tk.Entry(bottom_hud, bg=self.c_bg_card, fg="#ffffff", insertbackground=self.c_cyan, font=("Inter", 10), bd=1, relief="solid", highlightthickness=0)
        self.input_entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 10))
        self.input_entry.configure(highlightbackground=self.c_border, highlightcolor=self.c_cyan, highlightthickness=1)
        self.input_entry.bind("<Return>", lambda e: self.send_command())

        # Microphone listener button
        self.mic_btn = tk.Button(bottom_hud, text="🎤", font=("Inter", 12), bg=self.c_bg_card, fg=self.c_cyan, activebackground=self.c_violet, bd=1, relief="solid", command=self.toggle_mic)
        self.mic_btn.pack(side="left", padx=(0, 10), width=3)
        self.mic_btn.configure(highlightbackground=self.c_border, highlightcolor=self.c_cyan, highlightthickness=1)

        self.send_btn = tk.Button(bottom_hud, text="TRANSMIT", font=("Space Grotesk", 9, "bold"), bg=self.c_cyan, fg=self.c_bg, activebackground=self.c_violet, activeforeground="#ffffff", bd=0, command=self.send_command)
        self.send_btn.pack(side="right", ipady=7, ipadx=20)

    # ── Draggable Window Helpers ─────────────────────────────────────

    def start_drag(self, event):
        self.x = event.x
        self.y = event.y

    def drag_window(self, event):
        deltax = event.x - self.x
        deltay = event.y - self.y
        x = self.root.winfo_x() + deltax
        y = self.root.winfo_y() + deltay
        self.root.geometry(f"+{x}+{y}")

    def minimize_window(self):
        self.root.overrideredirect(False)
        self.root.iconify()
        self.root.bind("<FocusIn>", self.restore_borderless)

    def restore_borderless(self, event):
        self.root.unbind("<FocusIn>")
        self.root.overrideredirect(True)

    # ── logic & queries executions ──────────────────────────────────

    def auto_login(self):
        def login_task():
            try:
                ping = requests.get(f"{self.backend_url}/api/v2/health", timeout=3)
                if ping.status_code == 200:
                    res = requests.post(f"{self.backend_url}/api/v2/auth/login", json={
                        "username": "admin",
                        "password": "password123"
                    }, timeout=3)
                    if res.status_code == 200:
                        self.auth_token = res.json()["access_token"]
                        self.write_console("[SYSTEM] Authenticated successfully with local gateway.")
                    else:
                        requests.post(f"{self.backend_url}/api/v2/auth/register", json={
                            "username": "admin",
                            "password": "password123",
                            "roles": ["admin"]
                        }, timeout=3)
                        self.auto_login()
            except Exception:
                self.write_console("[WARNING] Local API Gateway is offline. Run backend services first.")
        
        threading.Thread(target=login_task, daemon=True).start()

    def write_console(self, text):
        self.console.configure(state="normal")
        self.console.insert(tk.END, text + "\n")
        self.console.see(tk.END)
        self.console.configure(state="disabled")

    def set_query_and_execute(self, query):
        self.input_entry.delete(0, tk.END)
        self.input_entry.insert(0, query)
        self.send_command()

    def send_command(self):
        query = self.input_entry.get().strip()
        if not query:
            return
        self.input_entry.delete(0, tk.END)

        self.write_console(f"\n>>> TRANSMITTING: \"{query}\"")
        self.vocal_txt.configure(text="Processing query sequence...")
        
        def execute_task():
            try:
                headers = {"Authorization": f"Bearer {self.auth_token}"} if self.auth_token else {}
                res = requests.post(f"{self.backend_url}/api/v2/jarvis/execute", json={"query": query}, headers=headers, timeout=12)
                
                if res.status_code == 200:
                    data = res.json()
                    self.root.after(0, lambda: self.render_results(data))
                else:
                    self.write_console(f"[ERROR] Gateway rejected request: {res.status_code}")
                    self.vocal_txt.configure(text="Gateway connection rejected.")
            except Exception as e:
                self.write_console(f"[ERROR] Network connection failed: {e}")
                self.vocal_txt.configure(text="Connection failed.")

        threading.Thread(target=execute_task, daemon=True).start()

    def render_results(self, data):
        self.write_console(f"--- CHAIN EXECUTION RESULT: {data['status']} ---")
        for idx, step in enumerate(data.get("results", [])):
            stat_lbl = "✓ SUCCESS" if step["status"] == "SUCCESS" else "✗ FAILED"
            self.write_console(f"[{idx+1}] {step['command']}")
            self.write_console(f"    Target: {step['target_employee']} | Status: {stat_lbl}")
            if step["status"] == "SUCCESS":
                summary = step["output_data"].get("summary") or step["output_data"].get("executive_summary") or "Processed successfully."
                self.write_console(f"    Out: {summary}")
            else:
                self.write_console(f"    Error: {step['error_message']}")

        voice_str = data.get("voice_confirmation", "Execution sequence finished.")
        self.vocal_txt.configure(text=voice_str)

    def toggle_mic(self):
        if self.is_listening:
            return
        self.is_listening = True
        self.mic_btn.configure(bg=self.c_violet, fg="#ffffff")
        self.write_console("[SYSTEM] Vocal sensor activated. Listening...")
        
        def mock_speech_to_text():
            time.sleep(2.2)
            commands = [
                "connect youtube channel Marketing then generate video assets",
                "backup database then get sla metrics",
                "audit logs then get sla metrics"
            ]
            random_cmd = commands[hash(time.time()) % len(commands)]
            self.root.after(0, lambda: self.finish_mic_recording(random_cmd))

        threading.Thread(target=mock_speech_to_text, daemon=True).start()

    def finish_mic_recording(self, text):
        self.is_listening = False
        self.mic_btn.configure(bg=self.c_bg_card, fg=self.c_cyan)
        self.write_console(f"[SYSTEM] Voice input captured: \"{text}\"")
        self.input_entry.delete(0, tk.END)
        self.input_entry.insert(0, text)

    # ── Hologram 2D pulse animation ─────────────────────────────────

    def start_animations(self):
        def animate():
            self.hologram_angle = (self.hologram_angle + 2.5) % 360
            
            # Pulse logic
            self.pulse_radius += 0.8 * self.pulse_direction
            if self.pulse_radius > 72 or self.pulse_radius < 45:
                self.pulse_direction *= -1

            self.holo_canvas.delete("all")
            
            cx, cy = 120, 120
            
            # Outer cyan glow ring
            self.holo_canvas.create_oval(cx-self.pulse_radius, cy-self.pulse_radius, cx+self.pulse_radius, cy+self.pulse_radius, outline=self.c_cyan, width=1, dash=(8, 4))
            
            # Double violet/cyan rotation crosshairs
            angle_rad = self.hologram_angle * math.pi / 180
            dx = (self.pulse_radius - 12) * math.cos(angle_rad)
            dy = (self.pulse_radius - 12) * math.sin(angle_rad)
            self.holo_canvas.create_line(cx-dx, cy-dy, cx+dx, cy+dy, fill=self.c_violet, width=1.5)
            self.holo_canvas.create_line(cx+dy, cy-dx, cx-dy, cy+dx, fill=self.c_cyan, width=1)

            # Central pulsing orb
            self.holo_canvas.create_oval(cx-26, cy-26, cx+26, cy+26, fill=self.c_bg_elevated, outline=self.c_cyan, width=2)
            self.holo_canvas.create_oval(cx-10, cy-10, cx+10, cy+10, fill=self.c_cyan, outline="")

            # Audio Wave visualizer bars
            bars_count = 14
            for i in range(bars_count):
                bar_h = 10 + 20 * math.sin((self.hologram_angle + i * 30) * math.pi / 180)
                bx = cx - 95 + i * 15
                self.holo_canvas.create_line(bx, cy+95 - bar_h/2, bx, cy+95 + bar_h/2, fill=self.c_cyan, width=2.5)

            # Labels
            self.holo_canvas.create_text(cx, cy-95, text="VOICE SYSTEM ACTIVE", font=("Space Grotesk", 7, "bold"), fill=self.c_text_secondary)
            
            self.root.after(35, animate)

        animate()

if __name__ == "__main__":
    root = tk.Tk()
    app = JarvisDesktopApp(root)
    root.mainloop()
