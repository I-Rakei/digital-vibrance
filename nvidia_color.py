"""Changes screen saturation and hue through NVAPI, a library inside NVIDIA's graphics driver.

Values use the same scale as the AMD code (saturation 100 and hue 0 are the normal screen),
so the rest of the app does not care which card is in the PC.
"""

import ctypes
import winreg
from ctypes import POINTER, byref, c_char, c_int, c_uint, c_void_p, wintypes

from amd_color import HUE, SATURATION, ColorSetting, Monitor

NVAPI_OK = 0

# NVAPI functions are asked for by number. These come from the NvAPIWrapper project.
INITIALIZE = 0x0150E828
ENUM_DISPLAY_HANDLE = 0x9ABDD40D
GET_DISPLAY_NAME = 0x22A78B05
GET_VIBRANCE = 0x0E45002D
SET_VIBRANCE = 0x4A82C2B1
GET_HUE = 0x95B64341
SET_HUE = 0xF5A0F22C

# 0 lets the driver pick the screen that belongs to the display handle
OUTPUT_OF_HANDLE = 0
# The same hue range the AMD driver offers
HUE_LIMIT = 30


class VibranceInfo(ctypes.Structure):
    _fields_ = [
        ("version", c_uint),
        ("current", c_int),
        ("minimum", c_int),
        ("maximum", c_int),
        ("default", c_int),
    ]


class HueInfo(ctypes.Structure):
    _fields_ = [("version", c_uint), ("current", c_int), ("default", c_int)]


class DisplayDevice(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD),
        ("device_name", wintypes.WCHAR * 32),
        ("description", wintypes.WCHAR * 128),
        ("state", wintypes.DWORD),
        ("device_id", wintypes.WCHAR * 128),
        ("device_key", wintypes.WCHAR * 128),
    ]


class NvidiaColor:
    def __init__(self):
        try:
            library = ctypes.CDLL("nvapi64.dll")
        except OSError:
            raise RuntimeError("NVIDIA graphics driver not found. Install the NVIDIA driver and try again.")

        self.query = library.nvapi_QueryInterface
        self.query.restype = c_void_p
        self.query.argtypes = [c_uint]
        self._check(self._function(INITIALIZE)())

        self.next_display = self._function(ENUM_DISPLAY_HANDLE, c_uint, POINTER(c_void_p))
        self.display_name = self._function(GET_DISPLAY_NAME, c_void_p, POINTER(c_char))
        self.get_vibrance = self._function(GET_VIBRANCE, c_void_p, c_uint, POINTER(VibranceInfo))
        self.set_vibrance = self._function(SET_VIBRANCE, c_void_p, c_uint, POINTER(VibranceInfo))
        self.get_hue = self._function(GET_HUE, c_void_p, c_uint, POINTER(HueInfo))
        self.set_hue = self._function(SET_HUE, c_void_p, c_uint, c_int)

        self.monitors = self.find_monitors()

    def find_monitors(self):
        """Returns one Monitor for each screen plugged into the NVIDIA card."""
        monitors = []
        while True:
            display = c_void_p()
            # The call fails once there is no screen with this number
            if self.next_display(len(monitors), byref(display)) != NVAPI_OK:
                return monitors
            device_name = ctypes.create_string_buffer(64)
            self._check(self.display_name(display, device_name))
            name = monitor_model(device_name.value.decode())
            monitors.append(Monitor(display.value, OUTPUT_OF_HANDLE, name))

    def read(self, monitor, color):
        if color == SATURATION:
            info = self._vibrance(monitor)
            return ColorSetting(to_saturation(info.current, info), 100, 0, 200)

        info = self._hue(monitor)
        return ColorSetting(to_hue(info.current), to_hue(info.default), -HUE_LIMIT, HUE_LIMIT)

    def write(self, monitor, color, value):
        if color == SATURATION:
            info = self._vibrance(monitor)
            info.current = to_vibrance_level(value, info)
            self._check(self.set_vibrance(monitor.adapter, monitor.number, byref(info)))
        elif color == HUE:
            # NVIDIA counts hue as an angle from 0 to 359, so -5 is 355
            self._check(self.set_hue(monitor.adapter, monitor.number, value % 360))

    def _vibrance(self, monitor):
        info = VibranceInfo(version=version_of(VibranceInfo))
        self._check(self.get_vibrance(monitor.adapter, monitor.number, byref(info)))
        return info

    def _hue(self, monitor):
        info = HueInfo(version=version_of(HueInfo))
        self._check(self.get_hue(monitor.adapter, monitor.number, byref(info)))
        return info

    def _function(self, number, *argument_types):
        address = self.query(number)
        if not address:
            raise RuntimeError("This NVIDIA driver cannot change colours. Update the driver and try again.")
        return ctypes.CFUNCTYPE(c_int, *argument_types)(address)

    def _check(self, result):
        if result != NVAPI_OK:
            raise RuntimeError(f"The NVIDIA driver refused the request (code {result}).")


def version_of(structure):
    # NVAPI wants the structure's size and its version number (1) together in one field
    return ctypes.sizeof(structure) | 1 << 16


def to_vibrance_level(saturation, info):
    """Turns the app's saturation (100 is normal, 200 is full) into the driver's level."""
    span = info.maximum - info.default if saturation > 100 else info.default - info.minimum
    return info.default + round((saturation - 100) * span / 100)


def to_saturation(level, info):
    """The opposite of to_vibrance_level."""
    span = info.maximum - info.default if level > info.default else info.default - info.minimum
    if span == 0:
        return 100
    return 100 + round((level - info.default) * 100 / span)


def to_hue(angle):
    return angle - 360 if angle > 180 else angle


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
