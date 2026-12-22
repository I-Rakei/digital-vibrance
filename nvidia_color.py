"""Changes screen saturation and hue through NVAPI, a library inside NVIDIA's graphics driver.

Values use the same scale as the AMD code (saturation 100 and hue 0 are the normal screen),
so the rest of the app does not care which card is in the PC.
"""

import ctypes
from ctypes import POINTER, byref, c_char, c_int, c_uint, c_void_p

from amd_color import HUE, SATURATION, ColorSetting, Monitor
from screens import monitor_model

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
