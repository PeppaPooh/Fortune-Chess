"""Lifetime of the loopback service owned by the desktop window."""
import os
import signal
import sys
import threading


def windows_job():
    """Keep this process and any UCI subprocess in a kill-on-close job."""
    import ctypes as c
    from ctypes import wintypes as w

    class Limits(c.Structure):
        _fields_ = [
            ('time_limits', c.c_int64 * 2), ('flags', w.DWORD),
            ('working_sets', c.c_size_t * 2), ('process_limit', w.DWORD),
            ('affinity', c.c_size_t), ('priority', w.DWORD), ('scheduling', w.DWORD),
            ('io_counters', c.c_uint64 * 6), ('memory_limits', c.c_size_t * 4)
        ]

    kernel = c.WinDLL('kernel32', use_last_error=True)
    kernel.CreateJobObjectW.restype = kernel.GetCurrentProcess.restype = w.HANDLE
    kernel.SetInformationJobObject.argtypes = (w.HANDLE, c.c_int, c.c_void_p, w.DWORD)
    kernel.AssignProcessToJobObject.argtypes = (w.HANDLE, w.HANDLE)
    job = kernel.CreateJobObjectW(None, None)
    limits = Limits(flags=0x2000)  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if (not job or not kernel.SetInformationJobObject(job, 9, c.byref(limits), c.sizeof(limits))
            or not kernel.AssignProcessToJobObject(job, kernel.GetCurrentProcess())):
        raise c.WinError(c.get_last_error())
    # Only this process owns the non-inheritable handle. Windows closes it at exit.


def force_exit():
    # Electron gives the server its own POSIX session. Never signal a shared group.
    if os.name == 'posix' and os.getpgrp() == os.getpid():
        os.killpg(os.getpid(), signal.SIGKILL)
    os._exit(1)


def serve(server, lan, engine):
    if sys.platform == 'win32':
        windows_job()

    def watch_window():
        # EOF also arrives if the Electron main process crashes.
        try:
            os.read(sys.stdin.fileno(), 1)
        finally:
            deadline = threading.Timer(6, force_exit)
            deadline.daemon = True
            deadline.start()
            server.shutdown()

    threading.Thread(target=watch_window, daemon=True).start()
    try:
        print(server.server_port, flush=True)
        server.serve_forever(poll_interval=0.1)
    finally:
        server.server_close()
        engine.shutdown()
        lan.close()
