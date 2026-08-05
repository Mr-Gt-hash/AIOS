import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import requests
import json
import time
import math

class JarvisDesktopApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Jarvis PC Tactical Core")
        self.root.geometry("780x560")
        self.root.configure(bg="#0b0c10")
        self.root.resizable(True, True)

        # Sci-Fi Theme Color Palette
        self.c_bg = "#0b0c10"
        self.c_dark = "#1f2833"
        self.c_light = "#c5c6c7"
        self.c_neon = "#66fcf1"
        self.c_indigo = "#45a29e"
        self.c_rose = "#ff2e63"

        self.backend_url = "http://127.0.0.1:8000"
        self.auth_token = ""
        self.is_listening = False
        self.hologram_angle = 0

        self.setup_styles()
        self.build_ui()
        self.start_hologram_animation()
        self.auto_login()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure(".", background=self.c_bg, foreground=self.c_light)
        style.configure("TLabel", background=self.c_bg, foreground=self.c_light, font=("Consolas", 10))
        style.configure("TButton", background=self.c_dark, foreground=self.c_neon, font=("Consolas", 9, "bold"), borderwidth=1, focuscolor=self.c_neon)
        style.map("TButton", background=[("active", self.c_indigo)], foreground=[("active", self.c_bg)])
        style.configure("TCombobox", fieldbackground=self.c_dark, background=self.c_dark, foreground=self.c_light)

    def build_ui(self):
        # ── Top Status HUD ──────────────────────────────────────────
        top_hud = tk.Frame(self.root, bg=self.c_bg, height=45, bd=1, relief="flat")
        top_hud.pack(fill="x", side="top", padx=15, pady=10)

        title_lbl = tk.Label(top_hud, text="JARVIS // NEURAL_DESKTOP_GATEWAY", font=("Consolas", 12, "bold"), fg=self.c_neon, bg=self.c_bg)
        title_lbl.pack(side="left")

        self.status_dot = tk.Canvas(top_hud, width=12, height=12, bg=self.c_bg, highlightthickness=0)
        self.status_dot.pack(side="right", padx=5)
        self.status_dot_id = self.status_dot.create_oval(2, 2, 10, 10, fill=self.c_rose)

        self.status_lbl = tk.Label(top_hud, text="OFFLINE", font=("Consolas", 9, "bold"), fg=self.c_rose, bg=self.c_bg)
        self.status_lbl.pack(side="right", padx=5)

        # ── Middle Display Area ─────────────────────────────────────
        mid_pane = tk.Frame(self.root, bg=self.c_bg)
        mid_pane.pack(fill="both", expand=True, padx=15, pady=5)

        # Left Column: Hologram & Presets
        left_col = tk.Frame(mid_pane, bg=self.c_bg, width=280)
        left_col.pack(side="left", fill="both", padx=(0, 10))

        # Hologram Canvas
        self.holo_canvas = tk.Canvas(left_col, width=220, height=220, bg=self.c_bg, highlightthickness=0)
        self.holo_canvas.pack(pady=10)

        # Preset Buttons
        preset_frame = tk.LabelFrame(left_col, text=" SECURE_PRESETS ", font=("Consolas", 8, "bold"), fg=self.c_indigo, bg=self.c_bg, bd=1)
        preset_frame.pack(fill="x", pady=5, padx=5)

        presets = [
            ("🔌 Connect YouTube Studio", "connect youtube channel Marketing then create video project Machine Learning Tutorial"),
            ("🎙️ Generate Assets & Schedule", "generate video assets then schedule video upload"),
            ("📦 Compact DB & Backup", "backup database then get sla metrics"),
            ("🛡️ Audit Logs & SLA Diagnostics", "audit logs then get sla metrics")
        ]

        for label, query in presets:
            btn = tk.Button(preset_frame, text=label, font=("Consolas", 8), bg=self.c_dark, fg=self.c_light, activebackground=self.c_indigo, activeforeground=self.c_bg, bd=1, relief="flat", anchor="w", command=lambda q=query: self.set_query_and_execute(q))
            btn.pack(fill="x", padx=5, pady=3.5)

        # Right Column: Terminal console & outputs
        right_col = tk.Frame(mid_pane, bg=self.c_bg)
        right_col.pack(side="right", fill="both", expand=True)

        console_frame = tk.LabelFrame(right_col, text=" TERMINAL_CHAIN_LOGS ", font=("Consolas", 8, "bold"), fg=self.c_indigo, bg=self.c_bg, bd=1)
        console_frame.pack(fill="both", expand=True)

        self.console = scrolledtext.ScrolledText(console_frame, bg="#0d1117", fg=self.c_neon, insertbackground=self.c_neon, font=("Consolas", 9), bd=0, highlightthickness=0)
        self.console.pack(fill="both", expand=True, padx=5, pady=5)
        self.console.insert(tk.END, ">>> Jarvis core initialized. Ready for instruction input.\n")
        self.console.configure(state="disabled")

        # Vocal Readout Box
        vocal_frame = tk.LabelFrame(right_col, text=" VOCAL_SYNTHESIS_READOUT ", font=("Consolas", 8, "bold"), fg=self.c_indigo, bg=self.c_bg, bd=1)
        vocal_frame.pack(fill="x", pady=(10, 0))

        self.vocal_txt = tk.Label(vocal_frame, text="Neural synthesizer output standby...", font=("Consolas", 9, "italic"), fg=self.c_indigo, bg="#0d1117", anchor="w", padx=10, pady=8, justify="left", wraplength=420)
        self.vocal_txt.pack(fill="x", padx=5, pady=5)

        # ── Bottom Command Console ──────────────────────────────────
        bottom_frame = tk.Frame(self.root, bg=self.c_bg, height=60)
        bottom_frame.pack(fill="x", side="bottom", padx=15, pady=15)

        self.input_entry = tk.Entry(bottom_frame, bg=self.c_dark, fg="#ffffff", insertbackground=self.c_neon, font=("Consolas", 10), bd=1, relief="solid", highlightthickness=0)
        self.input_entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        self.input_entry.bind("<Return>", lambda e: self.send_command())

        # Micro indicator button
        self.mic_btn = tk.Button(bottom_frame, text="🎤", font=("Consolas", 12), bg=self.c_dark, fg=self.c_neon, activebackground=self.c_rose, bd=1, relief="solid", command=self.toggle_mic)
        self.mic_btn.pack(side="left", padx=(0, 8), width=3)

        self.send_btn = tk.Button(bottom_frame, text="TRANSMIT", font=("Consolas", 9, "bold"), bg=self.c_indigo, fg=self.c_bg, activebackground=self.c_neon, bd=0, command=self.send_command)
        self.send_btn.pack(side="right", ipady=6, ipadx=15)

    # ── Logic / Networking ──────────────────────────────────────────

    def auto_login(self):
        # We auto log in as default test user to fetch secure tokens
        def login_task():
            try:
                # First run ping checks
                ping = requests.get(f"{self.backend_url}/api/v2/health", timeout=3)
                if ping.status_code == 200:
                    self.root.after(0, self.set_online)
                    # Get auth token
                    res = requests.post(f"{self.backend_url}/api/v2/auth/login", json={
                        "username": "admin",
                        "password": "password123"
                    }, timeout=3)
                    if res.status_code == 200:
                        self.auth_token = res.json()["access_token"]
                        self.write_console("[SYSTEM] Authenticated successfully with local gateway.")
                    else:
                        # Auto register if not exists
                        requests.post(f"{self.backend_url}/api/v2/auth/register", json={
                            "username": "admin",
                            "password": "password123",
                            "roles": ["admin"]
                        }, timeout=3)
                        self.auto_login()
            except Exception:
                self.root.after(0, self.set_offline)
                self.write_console("[WARNING] Local API Gateway is offline. Please run the backend server first!")
        
        threading.Thread(target=login_task, daemon=True).start()

    def set_online(self):
        self.status_lbl.configure(text="ONLINE", fg=self.c_neon)
        self.status_dot.itemconfig(self.status_dot_id, fill=self.c_neon)

    def set_offline(self):
        self.status_lbl.configure(text="OFFLINE", fg=self.c_rose)
        self.status_dot.itemconfig(self.status_dot_id, fill=self.c_rose)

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

        # Vocal read out
        voice_str = data.get("voice_confirmation", "Execution sequence finished.")
        self.vocal_txt.configure(text=voice_str)

    def toggle_mic(self):
        if self.is_listening:
            return
        self.is_listening = True
        self.mic_btn.configure(bg=self.c_rose, fg=self.c_bg)
        self.write_console("[SYSTEM] Vocal sensor activated. Listening...")
        
        def mock_speech_to_text():
            time.sleep(2.0)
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
        self.mic_btn.configure(bg=self.c_dark, fg=self.c_neon)
        self.write_console(f"[SYSTEM] Voice input captured: \"{text}\"")
        self.input_entry.delete(0, tk.END)
        self.input_entry.insert(0, text)

    # ── Hologram 2D pulse animation ─────────────────────────────────

    def start_hologram_animation(self):
        def animate():
            self.hologram_angle = (self.hologram_angle + 3) % 360
            self.holo_canvas.delete("all")
            
            # Pulse circles
            cx, cy = 110, 110
            r_base = 65 + 10 * math.sin(self.hologram_angle * math.pi / 45)
            
            self.holo_canvas.create_oval(cx-r_base, cy-r_base, cx+r_base, cy+r_base, outline=self.c_neon, width=1, dash=(5, 3))
            self.holo_canvas.create_oval(cx-40, cy-40, cx+40, cy+40, outline=self.c_indigo, width=2)
            self.holo_canvas.create_oval(cx-10, cy-10, cx+10, cy+10, fill=self.c_neon, outline="")

            # Crosshairs
            angle_rad = self.hologram_angle * math.pi / 180
            dx = 80 * math.cos(angle_rad)
            dy = 80 * math.sin(angle_rad)
            
            self.holo_canvas.create_line(cx-dx, cy-dy, cx+dx, cy+dy, fill=self.c_neon, width=1)
            self.holo_canvas.create_line(cx+dy, cy-dx, cx-dy, cy+dx, fill=self.c_neon, width=1)

            # Outer metrics text
            self.holo_canvas.create_text(cx, cy-95, text=f"ROT_INDEX: {self.hologram_angle}°", font=("Consolas", 7), fill=self.c_indigo)
            self.holo_canvas.create_text(cx, cy+95, text="SECURE_AIOS_LINK", font=("Consolas", 7), fill=self.c_neon)

            self.root.after(30, animate)

        animate()

if __name__ == "__main__":
    root = tk.Tk()
    app = JarvisDesktopApp(root)
    root.mainloop()
