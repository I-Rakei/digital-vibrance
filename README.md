# Digital Vibrance

Raises saturation and hue on any graphics card, on the whole screen, for as long as the app is running.

## Download

**[Download DigitalVibranceSetup.exe](https://github.com/I-Rakei/digital-vibrance/releases/latest/download/DigitalVibranceSetup.exe)** for 64-bit Windows. All versions are on the [releases page](https://github.com/I-Rakei/digital-vibrance/releases).

The installer is not signed yet, so Windows may say "Windows protected your PC". Choose "More info", then "Run anyway". Code signing is by SignPath Foundation, see the [code signing policy](#code-signing-policy).

To remove the app, open Windows Settings and go to Installed apps.

## What it works with

It works with any number of monitors:

- **AMD and NVIDIA:** each monitor can be ticked or unticked, also with both brands in one PC.
- **Intel and other cards:** used when any monitor is not on an AMD or NVIDIA card. Windows then gives all monitors the same colours. Some full screen games may ignore it.

Tested on NVIDIA. AMD and Intel have not been tried on real hardware yet.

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
- `version_info.txt`: the name and version of the exe
- `.github/workflows/build.yml`: builds the installer on GitHub

Settings are saved in `%APPDATA%\Digital Vibrance\settings.json`.

## Code signing policy

Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

Signing is not active yet, so current releases are not signed and Windows may show a warning.

Authors, reviewers and approvers: [I-Rakei](https://github.com/I-Rakei).

## Privacy

This program will not transfer any information to other networked systems.

It changes two things on the PC: the screen colours while it runs, and, if "Start with Windows" is on, a startup entry for your user. Settings are saved in `%APPDATA%\Digital Vibrance` and stay there after uninstalling.

## License

Copyright (C) 2026 I-Rakei

Free software under the GNU General Public License, version 3 or later. It comes with no warranty. The full text is in [LICENSE](LICENSE).
