"""Digital Vibrance: stronger colours on the whole screen, for as long as the app is running.

The app lives in the system tray. Closing the window keeps it running.
"""

import json
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import startup
import theme
import tray
from amd_color import HUE, SATURATION
from dropdown import Dropdown
from graphics import Graphics

SETTINGS_FILE = Path(os.environ["APPDATA"]) / "Digital Vibrance" / "settings.json"
ICON_FILE = Path(__file__).with_name("icon.ico")
CHECK_TRAY_EVERY_MS = 300
# The driver needs a moment after a monitor or resolution change before it takes new colours
DRIVER_SETTLE_MS = 1000

# name: (saturation, hue), where 100 and 0 are the normal screen
PRESETS = {
    "Normal": (100, 0),
    "Soft": (120, 0),
    "Vivid": (150, 0),
    "Strong": (175, 0),
    "Maximum": (200, 0),
}


class App:
    def __init__(self, window, graphics, tray_icon):
        self.window = window
        self.graphics = graphics
        self.tray = tray_icon
        settings = load_settings()
        self.skipped_monitors = set(settings.get("skipped_monitors", []))

        self.build_window(settings.get("saturation", 100), settings.get("hue", 0))
        self.list_monitors()
        self.apply()
        window.protocol("WM_DELETE_WINDOW", self.hide)
        self.watch_tray()

    def build_window(self, saturation, hue):
        self.window.title("Digital Vibrance")
        self.window.resizable(False, False)
        self.window.iconbitmap(default=ICON_FILE)
        theme.apply_dark_theme(self.window)

        frame = ttk.Frame(self.window, padding=20)
        frame.grid()
        frame.columnconfigure(0, minsize=280)

        self.monitor_title = ttk.Label(frame, style="Muted.TLabel")
        self.monitor_title.grid(row=0, column=0, columnspan=2, sticky="w")
        self.monitor_frame = ttk.Frame(frame)
        self.monitor_frame.grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))

        ttk.Label(frame, text="Preset", style="Muted.TLabel").grid(row=2, column=0, sticky="w", pady=(16, 4))
        self.preset_box = Dropdown(frame, list(PRESETS), command=self.use_preset)
        self.preset_box.grid(row=3, column=0, columnspan=2, sticky="we")

        saturation_range = self.graphics.read(self.graphics.monitors[0], SATURATION)
        hue_range = self.graphics.read(self.graphics.monitors[0], HUE)
        self.saturation, self.saturation_number = self.add_slider(frame, 4, "Saturation", saturation_range, saturation)
        self.hue, self.hue_number = self.add_slider(frame, 6, "Hue", hue_range, hue)
        # Added after both sliders exist, because moving one reads the other
        self.saturation.configure(command=lambda _: self.apply())
        self.hue.configure(command=lambda _: self.apply())

        self.start_with_windows = tk.BooleanVar(value=startup.is_on())
        ttk.Checkbutton(
            frame,
            text="Start with Windows",
            variable=self.start_with_windows,
            command=lambda: startup.set_on(self.start_with_windows.get()),
        ).grid(row=8, column=0, columnspan=2, sticky="w", pady=(20, 0))

        ttk.Button(frame, text="Reset colours", command=self.reset_colours).grid(
            row=9, column=0, columnspan=2, sticky="e", pady=(12, 0)
        )

        # Only shows something when the driver refuses a change
        self.status = ttk.Label(frame, style="Muted.TLabel", wraplength=280)
        self.status.grid(row=10, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def add_slider(self, frame, row, text, limits, value):
        """Returns the slider and the label that shows its number."""
        ttk.Label(frame, text=text, style="Muted.TLabel").grid(row=row, column=0, sticky="w", pady=(16, 4))
        number = ttk.Label(frame)
        number.grid(row=row, column=1, sticky="e", pady=(16, 4))
        slider = ttk.Scale(frame, from_=limits.minimum, to=limits.maximum)
        slider.set(value)
        slider.grid(row=row + 1, column=0, columnspan=2, sticky="we")
        return slider, number

    def list_monitors(self):
        """One tick box per monitor, to choose which ones get the colours."""
        for box in self.monitor_frame.winfo_children():
            box.destroy()
        self.monitor_title.configure(text=f"Monitors found: {len(self.graphics.screen_names)}")

        if not self.graphics.per_monitor:
            self.list_shared_monitors()
            return

        for position, monitor in enumerate(self.graphics.monitors, start=1):
            label = f"{position}. {monitor.name}"
            ticked = tk.BooleanVar(value=label not in self.skipped_monitors)
            box = ttk.Checkbutton(self.monitor_frame, text=label, variable=ticked)
            box.configure(
                command=lambda monitor=monitor, label=label, ticked=ticked: self.choose_monitor(
                    monitor, label, ticked.get()
                )
            )
            box.pack(anchor="w")
            box.ticked = ticked

    def list_shared_monitors(self):
        """No tick boxes: on this graphics card every monitor gets the same colours."""
        for position, name in enumerate(self.graphics.screen_names, start=1):
            ttk.Label(self.monitor_frame, text=f"{position}. {name}").pack(anchor="w")
        ttk.Label(
            self.monitor_frame,
            text="All monitors get the same colours on this graphics card.",
            style="Muted.TLabel",
            wraplength=280,
        ).pack(anchor="w", pady=(4, 0))

    def choose_monitor(self, monitor, label, ticked):
        if ticked:
            self.skipped_monitors.discard(label)
        else:
            self.skipped_monitors.add(label)
            self.restore_colours([monitor])
        self.apply()

    def chosen_monitors(self):
        return [
            monitor
            for position, monitor in enumerate(self.graphics.monitors, start=1)
            if f"{position}. {monitor.name}" not in self.skipped_monitors
        ]

    def monitors_changed(self):
        self.graphics.monitors = self.graphics.find_monitors()
        self.list_monitors()
        self.apply()

    def use_preset(self):
        saturation, hue = PRESETS[self.preset_box.get()]
        self.saturation.set(saturation)
        self.hue.set(hue)
        self.apply()

    def reset_colours(self):
        self.preset_box.set("Normal")
        self.use_preset()

    def apply(self):
        """Puts the colours on the sliders onto every ticked monitor and remembers them."""
        saturation = round(self.saturation.get())
        hue = round(self.hue.get())
        self.saturation_number.configure(text=str(saturation))
        self.hue_number.configure(text=str(hue))
        matching = [name for name, values in PRESETS.items() if values == (saturation, hue)]
        self.preset_box.set(matching[0] if matching else "")

        try:
            for monitor in self.chosen_monitors():
                self.graphics.write(monitor, SATURATION, saturation)
                self.graphics.write(monitor, HUE, hue)
            self.status.configure(text="")
        except RuntimeError as error:
            self.status.configure(text=str(error))
        self.save()

    def restore_colours(self, monitors):
        """Puts the driver's normal colours back."""
        for monitor in monitors:
            for color in (SATURATION, HUE):
                self.graphics.write(monitor, color, self.graphics.read(monitor, color).default)

    def watch_tray(self):
        while not self.tray.events.empty():
            event = self.tray.events.get()
            if event == "quit":
                self.quit()
                return
            if event == "open":
                self.show()
            if event == "monitors":
                self.window.after(DRIVER_SETTLE_MS, self.monitors_changed)

        self.window.after(CHECK_TRAY_EVERY_MS, self.watch_tray)

    def show(self):
        self.window.deiconify()
        theme.darken_title_bar(self.window)
        self.window.lift()
        self.window.focus_force()

    def hide(self):
        self.preset_box.close()
        self.window.withdraw()

    def save(self):
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        settings = {
            "saturation": round(self.saturation.get()),
            "hue": round(self.hue.get()),
            "skipped_monitors": sorted(self.skipped_monitors),
        }
        SETTINGS_FILE.write_text(json.dumps(settings, indent=2), encoding="utf-8")

    def quit(self):
        try:
            self.restore_colours(self.chosen_monitors())
        finally:
            self.tray.remove()
            self.window.destroy()


def load_settings():
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main():
    if tray.already_running():
        return

    window = tk.Tk()
    window.withdraw()
    try:
        app = App(window, Graphics(), tray.TrayIcon(ICON_FILE))
    except RuntimeError as error:
        messagebox.showerror("Digital Vibrance", str(error))
        return

    if "--tray" not in sys.argv:
        app.show()
    window.mainloop()


if __name__ == "__main__":
    main()
