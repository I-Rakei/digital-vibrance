"""The icon next to the clock, made with plain Windows calls so no extra package is needed.

It runs in its own thread and only puts words in a queue ("open", "quit", "monitors").
The app window reads the queue, so the two never touch each other directly.
"""

import ctypes
import queue
import threading
from ctypes import byref, wintypes

user32 = ctypes.WinDLL("user32")
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32")

# A second copy of the app uses this name to find the first one
WINDOW_NAME = "DigitalVibranceTray"
# The installer looks for this name to know the app is running
MUTEX_NAME = "DigitalVibranceRunning"
ERROR_ALREADY_EXISTS = 183

WM_CLOSE = 0x0010
WM_DISPLAYCHANGE = 0x007E
WM_LBUTTONUP = 0x0202
WM_RBUTTONUP = 0x0205
WM_TRAY = 0x8001
WM_OPEN = 0x8002

NIM_ADD = 0
NIM_DELETE = 2
NIF_MESSAGE, NIF_ICON, NIF_TIP = 1, 2, 4
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x0010
TPM_RETURNCMD = 0x0100
MENU_OPEN, MENU_QUIT = 1, 2

# Windows has no named function for dark menus, only this numbered one. 2 means "always dark".
ctypes.WinDLL("uxtheme")[135](2)

WINDOW_PROCEDURE = ctypes.WINFUNCTYPE(
    wintypes.LPARAM, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
)


class WindowClass(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("procedure", WINDOW_PROCEDURE),
        ("class_extra", ctypes.c_int),
        ("window_extra", ctypes.c_int),
        ("instance", wintypes.HINSTANCE),
        ("icon", wintypes.HICON),
        ("cursor", wintypes.HANDLE),
        ("background", wintypes.HANDLE),
        ("menu_name", wintypes.LPCWSTR),
        ("class_name", wintypes.LPCWSTR),
    ]


class IconData(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD),
        ("window", wintypes.HWND),
        ("id", wintypes.UINT),
        ("flags", wintypes.UINT),
        ("message", wintypes.UINT),
        ("icon", wintypes.HICON),
        ("tip", wintypes.WCHAR * 128),
        ("state", wintypes.DWORD),
        ("state_mask", wintypes.DWORD),
        ("info", wintypes.WCHAR * 256),
        ("version", wintypes.UINT),
        ("info_title", wintypes.WCHAR * 64),
        ("info_flags", wintypes.DWORD),
        ("guid", ctypes.c_byte * 16),
        ("balloon_icon", wintypes.HICON),
    ]


kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
user32.FindWindowW.restype = wintypes.HWND
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = wintypes.LPARAM
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.RegisterClassW.argtypes = [ctypes.POINTER(WindowClass)]
user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
user32.CreateWindowExW.restype = wintypes.HWND
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p,
]
user32.LoadImageW.restype = wintypes.HANDLE
user32.LoadImageW.argtypes = [
    wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT
]
user32.CreatePopupMenu.restype = wintypes.HMENU
user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
user32.TrackPopupMenu.argtypes = [
    wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, ctypes.c_void_p,
]
user32.DestroyMenu.argtypes = [wintypes.HMENU]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(IconData)]


def already_running():
    """True when another copy is open, after asking that copy to show its window."""
    # The mutex stays ours until the program ends
    kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if ctypes.get_last_error() != ERROR_ALREADY_EXISTS:
        return False
    window = user32.FindWindowW(WINDOW_NAME, None)
    if window:
        user32.PostMessageW(window, WM_OPEN, 0, 0)
    return True


class TrayIcon:
    def __init__(self, icon_path):
        self.events = queue.Queue()
        self.icon_path = str(icon_path)
        self.data = None
        threading.Thread(target=self._run, daemon=True).start()

    def remove(self):
        if self.data:
            shell32.Shell_NotifyIconW(NIM_DELETE, byref(self.data))

    def _run(self):
        procedure = WINDOW_PROCEDURE(self._handle)
        window_class = WindowClass(procedure=procedure, class_name=WINDOW_NAME)
        user32.RegisterClassW(byref(window_class))
        # Windows sends this when Explorer restarts and every tray icon has to be added again
        self.taskbar_restarted = user32.RegisterWindowMessageW("TaskbarCreated")
        window = user32.CreateWindowExW(0, WINDOW_NAME, WINDOW_NAME, 0, 0, 0, 0, 0, None, None, None, None)

        self.data = IconData(
            size=ctypes.sizeof(IconData),
            window=window,
            id=1,
            flags=NIF_MESSAGE | NIF_ICON | NIF_TIP,
            message=WM_TRAY,
            icon=user32.LoadImageW(None, self.icon_path, IMAGE_ICON, 0, 0, LR_LOADFROMFILE),
            tip="Digital Vibrance",
        )
        shell32.Shell_NotifyIconW(NIM_ADD, byref(self.data))

        message = wintypes.MSG()
        while user32.GetMessageW(byref(message), None, 0, 0) > 0:
            user32.DispatchMessageW(byref(message))

    def _handle(self, window, message, w_param, l_param):
        if message == WM_TRAY and l_param == WM_LBUTTONUP:
            self.events.put("open")
        elif message == WM_TRAY and l_param == WM_RBUTTONUP:
            self._show_menu(window)
        elif message == WM_OPEN:
            self.events.put("open")
        elif message == WM_CLOSE:
            self.events.put("quit")
        elif message == WM_DISPLAYCHANGE:
            self.events.put("monitors")
        elif message == self.taskbar_restarted:
            shell32.Shell_NotifyIconW(NIM_ADD, byref(self.data))
        else:
            return user32.DefWindowProcW(window, message, w_param, l_param)
        return 0

    def _show_menu(self, window):
        menu = user32.CreatePopupMenu()
        user32.AppendMenuW(menu, 0, MENU_OPEN, "Open")
        user32.AppendMenuW(menu, 0, MENU_QUIT, "Quit")

        cursor = wintypes.POINT()
        user32.GetCursorPos(byref(cursor))
        # Without this the menu stays open when you click somewhere else
        user32.SetForegroundWindow(window)
        chosen = user32.TrackPopupMenu(menu, TPM_RETURNCMD, cursor.x, cursor.y, 0, window, None)
        user32.DestroyMenu(menu)

        if chosen == MENU_OPEN:
            self.events.put("open")
        elif chosen == MENU_QUIT:
            self.events.put("quit")
