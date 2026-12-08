import asyncio
import ctypes
import logging
import ntpath
import time
from ctypes import wintypes
from datetime import datetime, timezone

import psutil
import win32con
import win32gui
import win32process
from sqlalchemy.orm import Session

from db.database import engine
from db.repositories.startup import evaluate_startup_suggestions
from db.repositories.app_usage import (
    find_or_create_app,
    record_launch_event,
    record_focus_interval
)

logger = logging.getLogger("uvicorn.error")

IDLE_LIMIT_SEC = 300.0

# Explicit Windows signatures keep handles safe on 64-bit Windows.
_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("dwTime", wintypes.DWORD),
    ]


_user32.OpenInputDesktop.argtypes = [
    wintypes.DWORD,
    wintypes.BOOL,
    wintypes.DWORD,
]
_user32.OpenInputDesktop.restype = wintypes.HANDLE

_user32.GetUserObjectInformationW.argtypes = [
    wintypes.HANDLE,
    ctypes.c_int,
    wintypes.LPVOID,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
]
_user32.GetUserObjectInformationW.restype = wintypes.BOOL

_user32.CloseDesktop.argtypes = [wintypes.HANDLE]
_user32.CloseDesktop.restype = wintypes.BOOL

_user32.GetLastInputInfo.argtypes = [
    ctypes.POINTER(LASTINPUTINFO),
]
_user32.GetLastInputInfo.restype = wintypes.BOOL

_kernel32.GetTickCount.argtypes = []
_kernel32.GetTickCount.restype = wintypes.DWORD


def is_session_active(
    idle_limit_sec: float = IDLE_LIMIT_SEC,
) -> bool:
    desktop = _user32.OpenInputDesktop(
        0,
        False,
        0x0001,  # DESKTOP_READOBJECTS
    )

    if not desktop:
        return False

    try:
        name = ctypes.create_unicode_buffer(256)
        required_bytes = wintypes.DWORD()

        success = _user32.GetUserObjectInformationW(
            desktop,
            2,  # UOI_NAME
            ctypes.cast(name, wintypes.LPVOID),
            ctypes.sizeof(name),
            ctypes.byref(required_bytes),
        )

        if not success or name.value.casefold() != "default":
            return False

        last_input = LASTINPUTINFO()
        last_input.cbSize = ctypes.sizeof(last_input)

        if not _user32.GetLastInputInfo(ctypes.byref(last_input)):
            return False

        now_ms = _kernel32.GetTickCount()
        idle_ms = (now_ms - last_input.dwTime) & 0xFFFFFFFF

        return idle_ms < idle_limit_sec * 1000

    finally:
        _user32.CloseDesktop(desktop)


def utc_timestamp(value: datetime) -> str:
    return (
        value.astimezone(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def read_running_processes() -> dict[tuple[int, float], dict]:
    processes = {}

    for proc in psutil.process_iter():
        try:
            info = proc.as_dict(
                attrs=["pid", "create_time", "name", "exe"],
                ad_value=None,
            )

            pid = info["pid"]
            created_at = info["create_time"]

            if pid is None or pid <= 0 or created_at is None:
                continue

            processes[(pid, created_at)] = {
                "process_id": pid,
                "create_time": created_at,
                "name": info["name"],
                "exe": info["exe"],
            }

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    return processes


def group_processes_by_app(snapshot: dict) -> dict:
    apps = {}

    for process in snapshot.values():
        exe_path = process["exe"]

        if not exe_path or not ntpath.isabs(exe_path):
            continue

        path_key = ntpath.normcase(ntpath.normpath(exe_path))
        existing = apps.get(path_key)

        identity = (
            process["create_time"],
            process["process_id"],
        )

        if existing is None or identity < (
            existing["create_time"],
            existing["process_id"],
        ):
            apps[path_key] = process

    return apps


IGNORED_WINDOW_CLASSES = {
    "Progman",
    "WorkerW",
    "Shell_TrayWnd",
    "Shell_SecondaryTrayWnd",
}


def read_app_window_pids() -> set[int]:
    pids = set()

    def inspect_window(hwnd, _):
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return

            if win32gui.GetWindow(hwnd, win32con.GW_OWNER):
                return

            style = win32gui.GetWindowLong(
                hwnd,
                win32con.GWL_EXSTYLE,
            )

            if style & win32con.WS_EX_TOOLWINDOW:
                return

            if win32gui.GetClassName(hwnd) in IGNORED_WINDOW_CLASSES:
                return

            _, pid = win32process.GetWindowThreadProcessId(hwnd)

            if pid > 0:
                pids.add(pid)

        except win32gui.error:
            return

    win32gui.EnumWindows(inspect_window, None)
    return pids


def read_tracking_sample() -> tuple[dict, dict]:
    snapshot = read_running_processes()
    running_apps = group_processes_by_app(snapshot)
    window_pids = read_app_window_pids()

    window_processes = {
        identity: process
        for identity, process in snapshot.items()
        if process["process_id"] in window_pids
    }

    return running_apps, group_processes_by_app(window_processes)


def read_foreground_app() -> dict | None:
    try:
        hwnd = win32gui.GetForegroundWindow()

        if not hwnd:
            return None

        if win32gui.GetClassName(hwnd) in IGNORED_WINDOW_CLASSES:
            return None

        _, pid = win32process.GetWindowThreadProcessId(hwnd)

        if pid <= 0:
            return None

        process = psutil.Process(pid)
        info = process.as_dict(
            attrs=["pid", "create_time", "name", "exe"],
            ad_value=None,
        )

        exe_path = info["exe"]
        created_at = info["create_time"]

        if (
            not exe_path
            or not ntpath.isabs(exe_path)
            or created_at is None
        ):
            return None

        if win32gui.GetForegroundWindow() != hwnd:
            return None

        _, current_pid = win32process.GetWindowThreadProcessId(hwnd)

        if current_pid != pid:
            return None

        return {
            "process_id": pid,
            "create_time": created_at,
            "name": info["name"],
            "exe": ntpath.normpath(exe_path),
            "path_key": ntpath.normcase(ntpath.normpath(exe_path)),
        }

    except (
        psutil.NoSuchProcess,
        psutil.AccessDenied,
        win32gui.error,
    ):
        return None


def persist_observed_launches(
    processes: list[dict],
    observed_at: str,
) -> list[dict]:
    inserted_processes = []

    with Session(engine) as session:
        with session.begin():
            for process in processes:
                app_id = find_or_create_app(
                    session,
                    exe_path=process["exe"],
                    process_name=process["name"],
                    observed_at=observed_at,
                )

                process_created_at = utc_timestamp(
                    datetime.fromtimestamp(
                        process["create_time"],
                        tz=timezone.utc,
                    )
                )

                inserted = record_launch_event(
                    session,
                    app_id=app_id,
                    pid=process["process_id"],
                    process_created_at=process_created_at,
                    observed_at=observed_at,
                )

                if inserted:
                    inserted_processes.append(process)

    return inserted_processes


class ForegroundClock:
    def __init__(self, max_gap_sec: float = 3.0):
        self._max_gap_sec = max_gap_sec
        self.reset()

    def reset(self) -> None:
        self._previous_app = None
        self._previous_tick = None
        self._previous_utc = None

    def sample(
        self,
        app: dict | None,
        tick: float,
        observed_at: datetime,
    ) -> dict | None:
        interval = None

        if self._previous_tick is not None:
            elapsed = tick - self._previous_tick
            wall_elapsed = (
                observed_at - self._previous_utc
            ).total_seconds()

            valid_gap = (
                0 < elapsed <= self._max_gap_sec
                and 0 < wall_elapsed <= self._max_gap_sec
                and abs(elapsed - wall_elapsed) <= 1.0
            )

            if (
                valid_gap
                and self._previous_app is not None
                and app is not None
            ):
                interval = {
                    "app": self._previous_app,
                    "started_at": self._previous_utc,
                    "ended_at": observed_at,
                    "duration_sec": elapsed,
                }

        self._previous_app = app
        self._previous_tick = tick
        self._previous_utc = observed_at

        return interval


def persist_startup_suggestions() -> list[int]:
    with Session(engine) as session:
        with session.begin():
            return evaluate_startup_suggestions(session)

class AppTracker:
    def __init__(self):

        self._task: asyncio.Task | None = None
        self._stop_event = asyncio.Event()
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        async with self._lock:
            if self._task is not None and not self._task.done():
                return

            self._stop_event.clear()
            self._task = asyncio.create_task(
                self._run(),
                name="app-tracker",
            )

    async def stop(self) -> None:
        async with self._lock:
            self._stop_event.set()

            if self._task is not None:
                await self._task

            self._task = None

    async def _run(self) -> None:
        known_apps: set[str] = set()
        baseline_ready = False

        foreground_clock = ForegroundClock()
        focus_writer = FocusWriter()
        last_foreground_state = None
        next_suggestion_check = 0.0

        while not self._stop_event.is_set():
            try:
                if time.monotonic() >= next_suggestion_check:
                    try:
                        suggested_ids = await asyncio.to_thread(
                            persist_startup_suggestions
                        )

                        for app_id in suggested_ids:
                            logger.info(
                                "Startup suggestion saved: app_id=%s",
                                app_id,
                            )
                    except Exception:
                        logger.exception("Startup suggestion evaluation failed")
                    finally:
                        next_suggestion_check = time.monotonic() + 60.0

                if self._stop_event.is_set():
                    break

                await focus_writer.flush()

                if self._stop_event.is_set():
                    break

                running_apps, visible_apps = await asyncio.to_thread(
                    read_tracking_sample
                )

                if self._stop_event.is_set():
                    break

                session_active = await asyncio.to_thread(
                    is_session_active
                )

                if self._stop_event.is_set():
                    break

                foreground_app = None

                if session_active:
                    foreground_app = await asyncio.to_thread(
                        read_foreground_app
                    )

                if self._stop_event.is_set():
                    break

                if session_active:
                    interval = foreground_clock.sample(
                        app=foreground_app,
                        tick=time.monotonic(),
                        observed_at=datetime.now(timezone.utc),
                    )
                else:
                    foreground_clock.reset()
                    interval = None

                if interval is not None:
                    focus_writer.add(interval)
                    await focus_writer.flush()

                foreground_path = (
                    foreground_app["path_key"]
                    if foreground_app is not None
                    else None
                )

                foreground_state = (
                    session_active,
                    foreground_path,
                )

                if foreground_state != last_foreground_state:
                    if not session_active:
                        logger.info(
                            "Foreground accounting paused: "
                            "session unavailable or idle"
                        )
                    elif foreground_app is None:
                        logger.info("Foreground app unavailable")
                    else:
                        logger.info(
                            "Foreground app: %s | PID=%s | exe=%s",
                            foreground_app["name"] or "Unknown",
                            foreground_app["process_id"],
                            foreground_app["exe"],
                        )

                    last_foreground_state = foreground_state

                running_paths = set(running_apps)
                visible_paths = set(visible_apps)

                if not baseline_ready:
                    known_apps = running_paths
                    baseline_ready = True

                    logger.info(
                        "Tracking baseline established: %s windowed apps",
                        len(visible_apps),
                    )
                else:
                    new_paths = visible_paths - known_apps
                    launches = [
                        visible_apps[path]
                        for path in sorted(new_paths)
                    ]

                    if launches:
                        observed_at = utc_timestamp(
                            datetime.now(timezone.utc)
                        )

                        inserted_processes = await asyncio.to_thread(
                            persist_observed_launches,
                            launches,
                            observed_at,
                        )

                        for process in inserted_processes:
                            logger.info(
                                "Observed windowed app saved: "
                                "%s | PID=%s | exe=%s",
                                process["name"] or "Unknown",
                                process["process_id"],
                                process["exe"],
                            )

                    known_apps = (
                        known_apps & running_paths
                    ) | visible_paths

            except Exception:
                foreground_clock.reset()
                last_foreground_state = None
                logger.exception("Tracking sample failed; retrying")

            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=1.0,
                )
            except asyncio.TimeoutError:
                pass

        foreground_clock.reset()
        try:
            await focus_writer.flush()
        except Exception:
            logger.exception(
                "Could not save remaining foreground intervals"
            )
            raise

        logger.info("App tracking stopped")


class FocusWriter:
    def __init__(self):
        self._remainders: dict[str, float] = {}
        self._pending: list[tuple[dict, int]] = []

    def add(self, interval: dict) -> None:
        path = interval["app"]["path_key"]

        accumulated = (
            self._remainders.get(path, 0.0)
            + interval["duration_sec"]
        )

        whole_seconds = int(accumulated)
        self._remainders[path] = accumulated - whole_seconds

        if whole_seconds > 0:
            self._pending.append((interval, whole_seconds))

    async def flush(self) -> None:
        while self._pending:
            interval, seconds = self._pending[0]

            inserted = await asyncio.to_thread(
                persist_focus_interval,
                interval,
                seconds
            )

            self._pending.pop(0)


            if inserted:
                logger.info(
                    "Saved foreground time: %s | %s seconds",
                    interval["app"]["name"] or "Unknown",
                    seconds,
                )

def persist_focus_interval(
    interval: dict,
    focus_sec: int,
) -> bool:
    process = interval["app"]


    with Session(engine) as session:
        with session.begin():
            app_id = find_or_create_app(
                session,
                exe_path=process["exe"],
                process_name=process["name"],
                observed_at=utc_timestamp(interval["ended_at"]),
            )

            return record_focus_interval(
                session,
                app_id=app_id,
                started_at=utc_timestamp(interval["started_at"]),
                ended_at=utc_timestamp(interval["ended_at"]),
                focus_sec=focus_sec,
            )