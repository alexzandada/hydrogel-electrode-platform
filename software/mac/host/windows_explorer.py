"""Open an experiment folder on the display that requested it."""
from __future__ import annotations

import ctypes
from ctypes import wintypes as win
import os
from pathlib import Path
import subprocess
import time


class MonitorInfo(ctypes.Structure):
    _fields_ = [("size", win.DWORD), ("monitor", win.RECT), ("work", win.RECT), ("flags", win.DWORD)]


user32 = ctypes.windll.user32
enum_window_callback = ctypes.WINFUNCTYPE(win.BOOL, win.HWND, win.LPARAM)
user32.EnumWindows.argtypes = (enum_window_callback, win.LPARAM)
user32.GetForegroundWindow.restype = win.HWND
user32.GetClassNameW.argtypes = (win.HWND, win.LPWSTR, ctypes.c_int)
user32.GetWindowTextW.argtypes = (win.HWND, win.LPWSTR, ctypes.c_int)
user32.IsWindowVisible.argtypes = (win.HWND,)
user32.IsIconic.argtypes = (win.HWND,)
user32.IsZoomed.argtypes = (win.HWND,)
user32.GetWindowRect.argtypes = (win.HWND, ctypes.POINTER(win.RECT))
user32.MonitorFromWindow.argtypes = (win.HWND, win.DWORD)
user32.MonitorFromWindow.restype = win.HMONITOR
user32.GetMonitorInfoW.argtypes = (win.HMONITOR, ctypes.POINTER(MonitorInfo))
user32.ShowWindow.argtypes = (win.HWND, ctypes.c_int)
user32.SetForegroundWindow.argtypes = (win.HWND,)
user32.SetWindowPos.argtypes = (win.HWND, win.HWND, *([ctypes.c_int] * 4), win.UINT)

MONITOR_DEFAULTTONEAREST = 2
SW_RESTORE, SW_MAXIMIZE = 9, 3
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER = 0x01, 0x02, 0x04
SWP_NOACTIVATE, SWP_SHOWWINDOW = 0x10, 0x40


def _folder_windows(path: Path):
    windows = []
    folder_names = {path.name.casefold(), str(path).casefold()}
    class_name, title = ctypes.create_unicode_buffer(64), ctypes.create_unicode_buffer(1024)

    @enum_window_callback
    def collect(window, _):
        if (user32.IsWindowVisible(window)
                and user32.GetClassNameW(window, class_name, len(class_name))
                and class_name.value in ("CabinetWClass", "ExploreWClass")
                and user32.GetWindowTextW(window, title, len(title))):
            if title.value.casefold().split(" - ", 1)[0] in folder_names:
                windows.append(window)
        return True

    user32.EnumWindows(collect, 0)
    return windows


def _place_on_monitor(window, monitor):
    if not monitor or user32.MonitorFromWindow(window, MONITOR_DEFAULTTONEAREST) == monitor:
        if user32.IsIconic(window):
            user32.ShowWindow(window, SW_RESTORE)
        return
    info = MonitorInfo(size=ctypes.sizeof(MonitorInfo))
    if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return
    maximized = user32.IsZoomed(window)
    if maximized or user32.IsIconic(window):
        user32.ShowWindow(window, SW_RESTORE)
    bounds = win.RECT()
    if not user32.GetWindowRect(window, ctypes.byref(bounds)):
        return
    work = info.work
    width = min(bounds.right - bounds.left, work.right - work.left)
    height = min(bounds.bottom - bounds.top, work.bottom - work.top)
    x = work.left + (work.right - work.left - width) // 2
    y = work.top + (work.bottom - work.top - height) // 2
    user32.SetWindowPos(window, None, x, y, width, height, SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW)
    if maximized:
        user32.ShowWindow(window, SW_MAXIMIZE)


def open_folder(path: Path) -> bool:
    foreground = user32.GetForegroundWindow()
    monitor = user32.MonitorFromWindow(foreground, MONITOR_DEFAULTTONEAREST) if foreground else None
    existing = set(_folder_windows(path))
    explorer = Path(os.environ["SystemRoot"]) / "explorer.exe"
    subprocess.Popen([str(explorer), str(path)])

    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        current = user32.GetForegroundWindow()
        windows = _folder_windows(path)
        window = next((item for item in windows if item not in existing), None)
        if current in windows:
            window = current
        if window:
            if current not in (foreground, window, None):
                return False  # The user has switched to another window.
            _place_on_monitor(window, monitor)
            user32.SetForegroundWindow(window)
            if user32.GetForegroundWindow() == window:
                return True
            # Keep keyboard focus where Windows requires it, but raise the
            # newly opened window once without leaving it always on top.
            flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW
            if user32.SetWindowPos(window, win.HWND(-1), 0, 0, 0, 0, flags):
                return bool(user32.SetWindowPos(window, win.HWND(-2), 0, 0, 0, 0, flags))
            return False
        time.sleep(.05)
    return False
