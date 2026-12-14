"""Changes screen saturation and hue through ADL, a library inside AMD's graphics driver.

AMD Software does not need to be open.
"""

import ctypes
from collections import namedtuple
from ctypes import POINTER, byref, c_char, c_int, c_void_p

# Colour numbers from AMD's ADL header (adl_defines.h)
SATURATION = 4
HUE = 8

ADL_OK = 0
# A screen that is plugged in (1) and part of the desktop (2)
CONNECTED_AND_MAPPED = 1 | 2

ColorSetting = namedtuple("ColorSetting", "current default minimum maximum")
# adapter and number are how ADL addresses a screen, name is the monitor model
Monitor = namedtuple("Monitor", "adapter number name")


class AdapterInfo(ctypes.Structure):
    _fields_ = [
        ("size", c_int),
        ("adapter_index", c_int),
        ("udid", c_char * 256),
        ("bus_number", c_int),
        ("device_number", c_int),
        ("function_number", c_int),
        ("vendor_id", c_int),
        ("adapter_name", c_char * 256),
        ("display_name", c_char * 256),
        ("present", c_int),
        ("exist", c_int),
        ("driver_path", c_char * 256),
        ("driver_path_ext", c_char * 256),
        ("pnp_string", c_char * 256),
        ("os_display_index", c_int),
    ]


class DisplayInfo(ctypes.Structure):
    _fields_ = [
        ("logical_index", c_int),
        ("physical_index", c_int),
        ("logical_adapter_index", c_int),
        ("physical_adapter_index", c_int),
        ("controller_index", c_int),
        ("name", c_char * 256),
        ("manufacturer", c_char * 256),
        ("type", c_int),
        ("output_type", c_int),
        ("connector", c_int),
        ("info_mask", c_int),
        ("info_value", c_int),
    ]


c_runtime = ctypes.CDLL("msvcrt")
c_runtime.malloc.restype = c_void_p
c_runtime.malloc.argtypes = [ctypes.c_size_t]
c_runtime.free.argtypes = [c_void_p]

# ADL asks the program to hand it memory for the lists it returns
MALLOC_CALLBACK = ctypes.WINFUNCTYPE(c_void_p, c_int)
allocate_memory = MALLOC_CALLBACK(lambda size: c_runtime.malloc(size))


class AmdColor:
    def __init__(self):
        try:
            self.adl = ctypes.CDLL("atiadlxx.dll")
        except OSError:
            raise RuntimeError("AMD graphics driver not found. Install the AMD driver and try again.")

        self.context = c_void_p()
        # The 1 means "only graphics cards that are in use"
        if self.adl.ADL2_Main_Control_Create(allocate_memory, 1, byref(self.context)) != ADL_OK:
            raise RuntimeError("The AMD driver did not start. Restart the PC and try again.")

        self.monitors = self.find_monitors()

    def read(self, monitor, color):
        current, default, minimum, maximum, step = (c_int() for _ in range(5))
        self._call(
            "ADL2_Display_Color_Get",
            monitor.adapter,
            monitor.number,
            color,
            byref(current),
            byref(default),
            byref(minimum),
            byref(maximum),
            byref(step),
        )
        return ColorSetting(current.value, default.value, minimum.value, maximum.value)

    def write(self, monitor, color, value):
        self._call("ADL2_Display_Color_Set", monitor.adapter, monitor.number, color, value)

    def _call(self, function_name, *arguments):
        result = getattr(self.adl, function_name)(self.context, *arguments)
        # Negative codes are errors, positive ones are only warnings
        if result < ADL_OK:
            raise RuntimeError(f"The AMD driver refused the request ({function_name}, code {result}).")

    def find_monitors(self):
        """Returns one Monitor for each screen in use."""
        adapter_count = c_int()
        self._call("ADL2_Adapter_NumberOfAdapters_Get", byref(adapter_count))
        adapters = (AdapterInfo * adapter_count.value)()
        self._call("ADL2_Adapter_AdapterInfo_Get", adapters, ctypes.sizeof(adapters))

        monitors = []
        for adapter in adapters:
            display_count = c_int()
            found = POINTER(DisplayInfo)()
            result = self.adl.ADL2_Display_DisplayInfo_Get(
                self.context, adapter.adapter_index, byref(display_count), byref(found), 0
            )
            if result != ADL_OK:
                continue

            for info in found[: display_count.value]:
                is_in_use = info.info_value & CONNECTED_AND_MAPPED == CONNECTED_AND_MAPPED
                # ADL lists every screen under every adapter, so keep only its own adapter
                if is_in_use and info.logical_adapter_index == adapter.adapter_index:
                    name = info.name.decode(errors="replace")
                    monitor = Monitor(adapter.adapter_index, info.logical_index, name)
                    if monitor not in monitors:
                        monitors.append(monitor)
            c_runtime.free(found)

        return monitors
