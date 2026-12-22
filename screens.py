"""The screens Windows is showing the desktop on, whatever graphics card drives them."""

import ctypes
import winreg
from ctypes import byref, wintypes

# Flags Windows puts on a display device
ATTACHED_TO_DESKTOP = 0x1
# A pretend screen that remote control programs add to copy the real one
MIRRORING_DRIVER = 0x8


class DisplayDevice(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD),
        ("device_name", wintypes.WCHAR * 32),
        ("description", wintypes.WCHAR * 128),
        ("state", wintypes.DWORD),
        ("device_id", wintypes.WCHAR * 128),
        ("device_key", wintypes.WCHAR * 128),
    ]


def screen_names():
    """The monitor model of every screen in use, one entry per screen."""
    names = []
    device = DisplayDevice(size=ctypes.sizeof(DisplayDevice))
    number = 0
    while ctypes.windll.user32.EnumDisplayDevicesW(None, number, byref(device), 0):
        if device.state & ATTACHED_TO_DESKTOP and not device.state & MIRRORING_DRIVER:
            names.append(monitor_model(device.device_name))
        number += 1
    return names


def monitor_model(device_name):
    """The model name the monitor reports, from a device name like \\\\.\\DISPLAY1.

    Windows itself often only says "Generic PnP Monitor", so the name is read from the
    monitor's EDID, the description every monitor sends to the PC.
    """
    device = DisplayDevice(size=ctypes.sizeof(DisplayDevice))
    # The last 1 asks for the device path, which leads to the monitor's registry entry
    if not ctypes.windll.user32.EnumDisplayDevicesW(device_name, 0, byref(device), 1):
        return device_name

    try:
        # The path looks like \\?\DISPLAY#<model code>#<instance>#<id>
        model_code, instance = device.device_id.split("#")[1:3]
        path = rf"SYSTEM\CurrentControlSet\Enum\DISPLAY\{model_code}\{instance}\Device Parameters"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
            edid = winreg.QueryValueEx(key, "EDID")[0]
    except (OSError, ValueError):
        return device.description

    # An EDID has four 18 byte blocks from byte 54. The one starting 00 00 00 FC is the name.
    for start in (54, 72, 90, 108):
        if edid[start : start + 4] == b"\x00\x00\x00\xfc":
            name = edid[start + 5 : start + 18].split(b"\n")[0]
            return name.decode("ascii", errors="replace").strip()
    return device.description
