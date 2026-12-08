import ctypes
from ctypes import wintypes as win


KEY_A = 0x1E
KEY_D = 0x20
KEYEVENTF_SCANCODE = 0x0008
KEYEVENTF_KEYUP = 0x0002

user32 = ctypes.WinDLL("user32", use_last_error=True)


class KeyboardInput(ctypes.Structure):
    _fields_ = [
        ("vk", win.WORD), ("scan", win.WORD), ("flags", win.DWORD),
        ("time", win.DWORD), ("extra", ctypes.c_size_t),
    ]


class MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", win.LONG), ("dy", win.LONG), ("data", win.DWORD),
        ("flags", win.DWORD), ("time", win.DWORD), ("extra", ctypes.c_size_t),
    ]


class InputData(ctypes.Union):
    # The union must be large enough for MOUSEINPUT even for keyboard events.
    _fields_ = [("keyboard", KeyboardInput), ("mouse", MouseInput)]


class Input(ctypes.Structure):
    _fields_ = [("kind", win.DWORD), ("data", InputData)]


user32.SendInput.argtypes = (win.UINT, ctypes.POINTER(Input), ctypes.c_int)
user32.SendInput.restype = win.UINT


def send_key(scan_code: int, *, down: bool) -> None:
    flags = KEYEVENTF_SCANCODE if down else KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP
    event = Input(1, InputData(keyboard=KeyboardInput(0, scan_code, flags, 0, 0)))
    if user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(event)) != 1:
        raise OSError("Windows rejected keyboard input. Run the game and bot at the same privilege level.")
