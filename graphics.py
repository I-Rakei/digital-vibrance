"""Chooses how to colour the screens of this PC.

The AMD and NVIDIA drivers can colour each monitor on its own, and are used when together
they reach every screen. Otherwise (Intel and other cards) Windows colours all of them.
"""

from collections import namedtuple

from amd_color import HUE, SATURATION, AmdColor
from nvidia_color import NvidiaColor
from screens import screen_names
from windows_color import ALL_SCREENS, WindowsColor

# driver is what reads and writes the colours, target is how that driver knows the screen
ColouredMonitor = namedtuple("ColouredMonitor", "driver target name")


class Graphics:
    def __init__(self):
        self.card_drivers = find_card_drivers()
        # Started only when needed, so AMD and NVIDIA PCs never touch the Windows colour effect
        self.windows = None
        self.monitors = self.find_monitors()

    def find_monitors(self):
        """Returns what to colour. Also sets screen_names and per_monitor."""
        card_monitors = [
            ColouredMonitor(driver, target, target.name)
            for driver in self.card_drivers
            for target in driver.find_monitors()
        ]
        self.screen_names = screen_names()
        self.per_monitor = len(card_monitors) >= len(self.screen_names)

        # The method that is not used goes back to normal, so colours are never added twice
        if self.per_monitor:
            self.screen_names = [monitor.name for monitor in card_monitors]
            if self.windows:
                self.reset([ColouredMonitor(self.windows, ALL_SCREENS, ALL_SCREENS.name)])
            return card_monitors

        self.reset(card_monitors)
        if not self.windows:
            self.windows = WindowsColor()
        return [ColouredMonitor(self.windows, ALL_SCREENS, ALL_SCREENS.name)]

    def read(self, monitor, color):
        return monitor.driver.read(monitor.target, color)

    def write(self, monitor, color, value):
        monitor.driver.write(monitor.target, color, value)

    def reset(self, monitors):
        for monitor in monitors:
            for color in (SATURATION, HUE):
                self.write(monitor, color, self.read(monitor, color).default)


def find_card_drivers():
    """The drivers that start on this PC. A PC can have both an AMD and an NVIDIA card."""
    drivers = []
    for driver in (AmdColor, NvidiaColor):
        try:
            drivers.append(driver())
        except RuntimeError:
            continue
    return drivers
