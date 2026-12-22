# Digital Vibrance

Raises saturation and hue on any graphics card, on the whole screen, for as long as the app is running.

It works with any number of monitors:

- **AMD and NVIDIA:** each monitor can be ticked or unticked, also with both brands in one PC.
- **Intel and other cards:** used when any monitor is not on an AMD or NVIDIA card. Windows then gives all monitors the same colours. Some full screen games may ignore it.

## Use it

1. Open Digital Vibrance (tray icon next to the clock).
2. Choose a preset or move the sliders. The screen changes right away.
3. Untick a monitor to leave it with normal colours (AMD and NVIDIA only).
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
- `graphics.py`: chooses between the three below
- `amd_color.py`: talks to the AMD driver (ADL)
- `nvidia_color.py`: talks to the NVIDIA driver (NVAPI)
- `windows_color.py`: colours through Windows, for any card
- `screens.py`: the screens in use and their names
- `tray.py`: the tray icon
- `startup.py`: start with Windows
- `installer.iss`, `build.ps1`: the installer

Settings are saved in `%APPDATA%\Digital Vibrance\settings.json`.
