# Digital Vibrance

Raises saturation and hue on AMD and NVIDIA graphics cards, on the whole screen, for as long as the app is running.

The monitors must be plugged into that card. On laptops where the Intel chip drives the built-in screen, it cannot be changed.

## Use it

1. Open Digital Vibrance (tray icon next to the clock).
2. Choose a preset or move the sliders. The screen changes right away.
3. Untick a monitor to leave it with normal colours.
4. Close the window. The app keeps running in the tray. Right click the icon to quit and get normal colours back.

"Reset colours" goes back to the Normal preset.

## Build the installer

Needs Python and Inno Setup. In this folder, run:

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

The installer lands in `installer\DigitalVibranceSetup.exe`.

## Files

- `vibrance.pyw`: the window
- `theme.py`: the dark look and rounded controls
- `dropdown.py`: the preset dropdown
- `amd_color.py`: talks to the AMD driver (ADL)
- `nvidia_color.py`: talks to the NVIDIA driver (NVAPI)
- `tray.py`: the tray icon
- `startup.py`: start with Windows
- `installer.iss`, `build.ps1`: the installer

Settings are saved in `%APPDATA%\Digital Vibrance\settings.json`.
