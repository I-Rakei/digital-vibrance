"""Changes saturation and hue through Windows itself, so it works with any graphics card.

It uses the colour effect of the Windows Magnification API. Windows applies one effect to
the whole desktop, so every screen gets the same colours.

Values use the same scale as the AMD code (saturation 100 and hue 0 are the normal screen).
"""

import ctypes
import math
from ctypes import byref, c_float

from amd_color import HUE, SATURATION, ColorSetting, Monitor

# The only "monitor" there is, because the effect cannot be given to one screen
ALL_SCREENS = Monitor(0, 0, "All screens")
# The same hue range the AMD driver offers
HUE_LIMIT = 30

# How much each of red, green and blue adds to the brightness the eye sees
LUMINANCE = (0.213, 0.715, 0.072)


class ColorEffect(ctypes.Structure):
    _fields_ = [("transform", c_float * 5 * 5)]


class WindowsColor:
    def __init__(self):
        try:
            self.library = ctypes.WinDLL("Magnification.dll")
        except OSError:
            raise RuntimeError("Windows cannot change the colours on this PC. Update Windows and try again.")
        if not self.library.MagInitialize():
            raise RuntimeError("Windows could not start the colour effect. Restart the PC and try again.")
        self.values = {SATURATION: 100, HUE: 0}

    def read(self, monitor, color):
        if color == SATURATION:
            return ColorSetting(self.values[SATURATION], 100, 0, 200)
        return ColorSetting(self.values[HUE], 0, -HUE_LIMIT, HUE_LIMIT)

    def write(self, monitor, color, value):
        self.values[color] = value
        effect = color_effect(self.values[SATURATION], self.values[HUE])
        if not self.library.MagSetFullscreenColorEffect(byref(effect)):
            raise RuntimeError("Windows refused the colour change. Close Magnifier and try again.")


def color_effect(saturation, hue):
    """The table Windows multiplies every pixel by, to get these colours."""
    matrix = multiply(hue_matrix(hue), saturation_matrix(saturation / 100))

    effect = ColorEffect()
    # Windows wants the table turned on its side: the input colour picks the row
    for output in range(3):
        for source in range(3):
            effect.transform[source][output] = matrix[output][source]
    # The last two rows and columns leave transparency and brightness as they are
    effect.transform[3][3] = 1
    effect.transform[4][4] = 1
    return effect


def saturation_matrix(amount):
    """amount 1 keeps the colours, 0 is grey, 2 is twice as colourful."""
    return [
        [(1 - amount) * LUMINANCE[source] + (amount if source == output else 0) for source in range(3)]
        for output in range(3)
    ]


def hue_matrix(degrees):
    """Turns every colour around the colour wheel. The numbers are from the SVG "hueRotate" filter."""
    red, green, blue = LUMINANCE
    cos = math.cos(math.radians(degrees))
    sin = math.sin(math.radians(degrees))
    return [
        [red + cos * (1 - red) - sin * red, green - cos * green - sin * green, blue - cos * blue + sin * (1 - blue)],
        [red - cos * red + sin * 0.143, green + cos * (1 - green) + sin * 0.140, blue - cos * blue - sin * 0.283],
        [red - cos * red - sin * (1 - red), green - cos * green + sin * green, blue + cos * (1 - blue) + sin * blue],
    ]


def multiply(left, right):
    return [
        [sum(left[row][step] * right[step][column] for step in range(3)) for column in range(3)]
        for row in range(3)
    ]
