"""
Synent Technologies – Python Development Internship
Task 6: Weather App (API Integration)
Author: dev

Uses: OpenWeatherMap free API
Get your free API key at: https://openweathermap.org/api
"""

import tkinter as tk
from tkinter import messagebox
import urllib.request
import urllib.parse
import urllib.error
import json
import threading

API_KEY_FILE = "api_key.txt"

BG      = "#080e1a"
PANEL   = "#0d1829"
CARD    = "#111f36"
BLUE    = "#00aaff"
CYAN    = "#00e5ff"
GOLD    = "#ffd700"
RED     = "#ff4444"
GREEN   = "#39ff14"
TEXT    = "#d8eeff"
SUBTEXT = "#4a6a90"

WEATHER_ICONS = {
    "clear": "☀", "clouds": "☁", "rain": "🌧",
    "drizzle": "🌦", "thunderstorm": "⛈", "snow": "❄",
    "mist": "🌫", "fog": "🌫", "haze": "🌫",
    "smoke": "🌫", "dust": "🌪", "tornado": "🌪",
}


def get_icon(condition: str) -> str:
    cond = condition.lower()
    for key, icon in WEATHER_ICONS.items():
        if key in cond:
            return icon
    return "🌡"


def kelvin_to_c(k): return round(k - 273.15, 1)
def kelvin_to_f(k): return round((k - 273.15) * 9/5 + 32, 1)
def ms_to_kmh(v):   return round(v * 3.6, 1)


class WeatherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🌤 Synent Weather")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        self.unit = tk.StringVar(value="C")
        self.api_key = self._load_api_key()
        self._setup_window()
        self._build_ui()

    def _setup_window(self):
        w, h = 600, 800
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _load_api_key(self):
        try:
            with open(API_KEY_FILE) as f:
                return f.read().strip()
        except FileNotFoundError:
            return ""

    def _save_api_key(self, key):
        with open(API_KEY_FILE, "w") as f:
            f.write(key)
        self.api_key = key

    def _build_ui(self):
        # Header
        hdr = tk.Frame(self.root, bg=PANEL, pady=16)
        hdr.pack(fill="x")
        tk.Label(hdr, text="◈  WEATHER STATION", bg=PANEL, fg=BLUE,
                 font=("Courier New", 20, "bold")).pack()
        tk.Label(hdr, text="Synent Technologies  •  Live Weather Data",
                 bg=PANEL, fg=SUBTEXT, font=("Courier New", 9)).pack()

        # API Key row
        key_frame = tk.Frame(self.root, bg=CARD, padx=14, pady=10)
        key_frame.pack(fill="x", padx=20, pady=10)
        tk.Label(key_frame, text="API Key (OpenWeatherMap):",
                 bg=CARD, fg=SUBTEXT,
                 font=("Courier New", 9)).pack(anchor="w")
        kr = tk.Frame(key_frame, bg=CARD)
        kr.pack(fill="x", pady=(4, 0))
        self.key_entry = tk.Entry(kr, bg=BG, fg=TEXT,
                                  insertbackground=BLUE,
                                  font=("Courier New", 10),
                                  bd=0, relief="flat", width=34,
                                  show="*")
        self.key_entry.pack(side="left", ipady=5, padx=(0, 8))
        self.key_entry.insert(0, self.api_key)
        tk.Button(kr, text="Save", bg=BLUE, fg=BG,
                  font=("Courier New", 10, "bold"),
                  bd=0, relief="flat", padx=10, pady=4,
                  cursor="hand2",
                  command=self._save_key).pack(side="left")
        tk.Label(key_frame,
                 text="Free key at openweathermap.org/api",
                 bg=CARD, fg=SUBTEXT,
                 font=("Courier New", 8)).pack(anchor="w", pady=(4, 0))

        # Search row
        srch = tk.Frame(self.root, bg=PANEL, padx=16, pady=12)
        srch.pack(fill="x", padx=20, pady=(0, 10))
        tk.Label(srch, text="City Name", bg=PANEL, fg=SUBTEXT,
                 font=("Courier New", 10)).pack(anchor="w")
        row = tk.Frame(srch, bg=PANEL)
        row.pack(fill="x", pady=(4, 0))
        self.city_entry = tk.Entry(row, bg=CARD, fg=TEXT,
                                   insertbackground=CYAN,
                                   font=("Courier New", 16, "bold"),
                                   bd=0, relief="flat", width=20)
        self.city_entry.pack(side="left", ipady=8, padx=(0, 10))
        self.city_entry.bind("<Return>",
                              lambda e: self._fetch_weather())
        self.city_entry.insert(0, "London")

        # Unit toggle
        for u in ("C", "F"):
            tk.Radiobutton(row, text=f"°{u}", variable=self.unit,
                           value=u, bg=PANEL, fg=CYAN,
                           selectcolor=CARD, activebackground=PANEL,
                           font=("Courier New", 12)).pack(side="left",
                                                          padx=4)
        tk.Button(row, text="Search 🔍", bg=CYAN, fg=BG,
                  font=("Courier New", 12, "bold"),
                  bd=0, relief="flat", padx=14, pady=7,
                  cursor="hand2",
                  command=self._fetch_weather).pack(side="left",
                                                    padx=(8, 0))

        # Main weather display
        self.main_frame = tk.Frame(self.root, bg=CARD,
                                   highlightbackground=BLUE,
                                   highlightthickness=1)
        self.main_frame.pack(fill="x", padx=20, pady=4)

        self.icon_lbl  = tk.Label(self.main_frame, text="🌡", bg=CARD,
                                  fg=GOLD,
                                  font=("Segoe UI Emoji", 60))
        self.icon_lbl.pack(pady=(14, 0))
        self.temp_lbl  = tk.Label(self.main_frame, text="--°",
                                  bg=CARD, fg=TEXT,
                                  font=("Courier New", 52, "bold"))
        self.temp_lbl.pack()
        self.cond_lbl  = tk.Label(self.main_frame, text="--",
                                  bg=CARD, fg=BLUE,
                                  font=("Courier New", 16))
        self.cond_lbl.pack()
        self.city_lbl  = tk.Label(self.main_frame, text="--",
                                  bg=CARD, fg=SUBTEXT,
                                  font=("Courier New", 12))
        self.city_lbl.pack(pady=(0, 14))

        # Detail cards
        det = tk.Frame(self.root, bg=BG)
        det.pack(fill="x", padx=20, pady=8)
        self.detail_vars = {}
        details = [
            ("Feels Like", "feels"),
            ("Humidity",   "humidity"),
            ("Wind Speed", "wind"),
            ("Pressure",   "pressure"),
            ("Min Temp",   "tmin"),
            ("Max Temp",   "tmax"),
        ]
        for i, (label, key) in enumerate(details):
            r, c = divmod(i, 3)
            card = tk.Frame(det, bg=CARD,
                            highlightbackground=SUBTEXT,
                            highlightthickness=1,
                            padx=12, pady=10)
            card.grid(row=r, column=c, padx=5, pady=5, sticky="ew")
            tk.Label(card, text=label, bg=CARD, fg=SUBTEXT,
                     font=("Courier New", 9)).pack()
            var = tk.StringVar(value="--")
            self.detail_vars[key] = var
            tk.Label(card, textvariable=var, bg=CARD, fg=CYAN,
                     font=("Courier New", 13, "bold")).pack()
        for c in range(3):
            det.columnconfigure(c, weight=1)

        # Status
        self.status_var = tk.StringVar(value="Enter city and press Search")
        tk.Label(self.root, textvariable=self.status_var,
                 bg=BG, fg=SUBTEXT,
                 font=("Courier New", 9)).pack(pady=4)

    def _save_key(self):
        key = self.key_entry.get().strip()
        if key:
            self._save_api_key(key)
            messagebox.showinfo("Saved", "API key saved.")

    def _fetch_weather(self):
        city = self.city_entry.get().strip()
        if not city:
            messagebox.showwarning("No City", "Enter a city name.")
            return
        key = self.key_entry.get().strip() or self.api_key
        if not key:
            messagebox.showwarning(
                "No API Key",
                "Please enter your OpenWeatherMap API key.\n"
                "Get it free at: openweathermap.org/api")
            return
        self.status_var.set(f"Fetching weather for {city}...")
        self.temp_lbl.config(text="...")
        threading.Thread(
            target=self._do_fetch,
            args=(city, key),
            daemon=True
        ).start()

    def _do_fetch(self, city, key):
        try:
            url = (f"https://api.openweathermap.org/data/2.5/weather"
                   f"?q={urllib.parse.quote(city)}&appid={key}")
            with urllib.request.urlopen(url, timeout=10) as r:
                data = json.loads(r.read())
            self.root.after(0, self._display, data)
        except urllib.error.HTTPError as e:
            if e.code == 401:
                msg = "Invalid API key."
            elif e.code == 404:
                msg = f"City '{city}' not found."
            else:
                msg = f"HTTP error: {e.code}"
            self.root.after(0, self.status_var.set, msg)
            self.root.after(0, self.temp_lbl.config, {"text": "--°"})
        except Exception as e:
            self.root.after(0, self.status_var.set,
                            f"Error: {e}")
            self.root.after(0, self.temp_lbl.config, {"text": "--°"})

    def _display(self, data):
        use_f = self.unit.get() == "F"
        conv  = kelvin_to_f if use_f else kelvin_to_c
        u_sym = "°F" if use_f else "°C"

        cond = data["weather"][0]["main"]
        desc = data["weather"][0]["description"].title()
        loc  = f"{data['name']}, {data['sys']['country']}"

        temp     = conv(data["main"]["temp"])
        feels    = conv(data["main"]["feels_like"])
        tmin     = conv(data["main"]["temp_min"])
        tmax     = conv(data["main"]["temp_max"])
        humidity = data["main"]["humidity"]
        pressure = data["main"]["pressure"]
        wind     = ms_to_kmh(data["wind"]["speed"])

        self.icon_lbl.config(text=get_icon(cond))
        self.temp_lbl.config(text=f"{temp}{u_sym}")
        self.cond_lbl.config(text=desc)
        self.city_lbl.config(text=loc)

        self.detail_vars["feels"].set(f"{feels}{u_sym}")
        self.detail_vars["humidity"].set(f"{humidity}%")
        self.detail_vars["wind"].set(f"{wind} km/h")
        self.detail_vars["pressure"].set(f"{pressure} hPa")
        self.detail_vars["tmin"].set(f"{tmin}{u_sym}")
        self.detail_vars["tmax"].set(f"{tmax}{u_sym}")
        self.status_var.set("Data fetched successfully ✓")


if __name__ == "__main__":
    root = tk.Tk()
    app = WeatherApp(root)
    root.mainloop()
