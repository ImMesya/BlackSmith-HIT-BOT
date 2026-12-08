import ctypes
from ctypes import wintypes as win
from pathlib import PureWindowsPath

from directkeys import user32
from vision import Rect


kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.OpenProcess.argtypes = win.DWORD, win.BOOL, win.DWORD
kernel32.OpenProcess.restype = win.HANDLE
kernel32.CloseHandle.argtypes = (win.HANDLE,)
kernel32.CloseHandle.restype = win.BOOL
kernel32.QueryFullProcessImageNameW.argtypes = win.HANDLE, win.DWORD, win.LPWSTR, ctypes.POINTER(win.DWORD)
kernel32.QueryFullProcessImageNameW.restype = win.BOOL

user32.GetForegroundWindow.restype = win.HWND
user32.GetWindowThreadProcessId.argtypes = win.HWND, ctypes.POINTER(win.DWORD)
user32.GetWindowThreadProcessId.restype = win.DWORD
user32.GetWindowTextW.argtypes = win.HWND, win.LPWSTR, ctypes.c_int
user32.GetWindowTextW.restype = ctypes.c_int
user32.GetClientRect.argtypes = win.HWND, ctypes.POINTER(win.RECT)
user32.GetClientRect.restype = win.BOOL
user32.ClientToScreen.argtypes = win.HWND, ctypes.POINTER(win.POINT)
user32.ClientToScreen.restype = win.BOOL
user32.IsIconic.argtypes = (win.HWND,)
user32.IsIconic.restype = win.BOOL
user32.SetProcessDpiAwarenessContext.argtypes = (win.HANDLE,)
user32.SetProcessDpiAwarenessContext.restype = win.BOOL
user32.RegisterHotKey.argtypes = win.HWND, ctypes.c_int, win.UINT, win.UINT
user32.RegisterHotKey.restype = win.BOOL
user32.UnregisterHotKey.argtypes = win.HWND, ctypes.c_int
user32.UnregisterHotKey.restype = win.BOOL
user32.PeekMessageW.argtypes = ctypes.POINTER(win.MSG), win.HWND, win.UINT, win.UINT, win.UINT
user32.PeekMessageW.restype = win.BOOL


def use_physical_pixels() -> None:
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # Per-monitor DPI aware v2


def is_game_window(window: int | None) -> bool:
    if not window:
        return False
    title = ctypes.create_unicode_buffer(128)
    user32.GetWindowTextW(window, title, len(title))
    if title.value.casefold() != "blacksmith hit":
        return False
    pid = win.DWORD()
    user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
    process = kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not process:
        return False
    try:
        path = ctypes.create_unicode_buffer(32768)
        length = win.DWORD(len(path))
        return bool(kernel32.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(length))) and (
            PureWindowsPath(path.value).stem.casefold() == "blacksmithhit"
        )
    finally:
        kernel32.CloseHandle(process)


def client_rect(window: int) -> Rect | None:
    client = win.RECT()
    point = win.POINT()
    if user32.IsIconic(window) or not user32.GetClientRect(window, ctypes.byref(client)):
        return None
    if not user32.ClientToScreen(window, ctypes.byref(point)) or not client.right or not client.bottom:
        return None
    return Rect(point.x, point.y, point.x + client.right, point.y + client.bottom)


class Hotkeys:
    TOGGLE = 1
    QUIT = 2
    _KEYS = {TOGGLE: (0x77, "F8"), QUIT: (0x78, "F9")}

    def __enter__(self) -> "Hotkeys":
        self.registered = []
        self.message = win.MSG()
        try:
            for action, (key, name) in self._KEYS.items():
                if not user32.RegisterHotKey(None, action, 0x4000, key):  # MOD_NOREPEAT
                    raise OSError(f"Could not register {name}. Close the other app using that hotkey.")
                self.registered.append(action)
        except OSError:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_exc) -> None:
        for action in self.registered:
            user32.UnregisterHotKey(None, action)

    def read(self):
        while user32.PeekMessageW(ctypes.byref(self.message), None, 0x0312, 0x0312, 1):  # WM_HOTKEY
            yield self.message.wParam
