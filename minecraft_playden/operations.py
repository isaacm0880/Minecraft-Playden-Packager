"""Cooperative cancellation shared by builds, transfers and GUI workers."""
import sys
from threading import Event, Lock, get_native_id


class OperationCancelled(Exception):
    """An operation stopped before its commit point; never a successful result."""


class CancellationToken:
    def __init__(self) -> None:
        self._event = Event()
        self._lock = Lock()
        self._usb_worker: int | None = None

    def begin_usb_io(self) -> None:
        with self._lock:
            self._usb_worker = get_native_id()

    def end_usb_io(self) -> None:
        with self._lock:
            self._usb_worker = None

    def cancel(self) -> None:
        self._event.set()
        if sys.platform == 'win32':
            with self._lock:
                if self._usb_worker is not None and self._usb_worker != get_native_id():
                    _cancel_windows_io(self._usb_worker)

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()

    def check(self) -> None:
        if self.cancelled:
            raise OperationCancelled('Operation cancelled. No success was reported.')

    def wait(self, seconds: float) -> None:
        self._event.wait(seconds)
        self.check()


def _cancel_windows_io(worker: int) -> None:
    # Best effort. The worker still owns its handles and must unwind normally.
    import ctypes
    from ctypes import wintypes
    kernel = getattr(ctypes, 'WinDLL')('kernel32', use_last_error=True)
    kernel.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenThread.restype = wintypes.HANDLE
    kernel.CancelSynchronousIo.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenThread(0x0001, False, worker)  # THREAD_TERMINATE access required by CancelSynchronousIo
    if handle:
        try:
            kernel.CancelSynchronousIo(handle)
        finally:
            kernel.CloseHandle(handle)
