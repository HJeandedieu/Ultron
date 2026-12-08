import ctypes
from pathlib import Path
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session
from sqlalchemy import select, func, distinct, or_ ,true

from db.models.app_usage import AppLaunchEvent, AppUsage
from db.models.activity_log import ActivityLog

class InvalidStartupState(ValueError):
    pass

class InvalidStartupExecutable(ValueError):
    pass

def read_app_launch_history(
    session: Session,
) -> list[dict]:
    now = datetime.now(timezone.utc)
    seven_days_ago = now - timedelta(days=7)
    statement = select(
        AppLaunchEvent.app_id.label("app_id"),
        func.count(AppLaunchEvent.id).label("launch_count"),
        func.count(
            distinct(
                func.date(AppLaunchEvent.observed_at)
            )
        )
        .label("distinct_days"),
    ).group_by(
        AppLaunchEvent.app_id
    ).where(
        func.julianday(AppLaunchEvent.observed_at)
        >= func.julianday(seven_days_ago.isoformat()),
        func.julianday(AppLaunchEvent.observed_at)
        < func.julianday(now.isoformat())
        )
    rows = session.execute(statement).all()
    launch_events = [row._asdict() for row in rows]

    return launch_events



def evaluate_startup_suggestions(
    session: Session,
) -> list[int]:
    history = read_app_launch_history(session)

    timestamp = (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )

    suggested_app_ids = [];

    for result in history:
        if(
            result["launch_count"] < 5
            or result["distinct_days"] < 3
        ):
            continue

        statement = (
            select(AppUsage)
            .where(
                AppUsage.id == result["app_id"],
                AppUsage.suggestion_status == "none",
                AppUsage.is_auto_start == 0
            )
            .execution_options(populate_existing=True)
        )

        app = session.scalar(statement)

        if app is None:
            continue

        app.suggestion_status = "pending"
        app.suggestion_updated_at = timestamp
        app.updated_at = timestamp

        suggested_app_ids.append(app.id)

    session.flush()
    return suggested_app_ids

def list_startup_apps(
    session: Session,
) -> list[dict]:

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=7)

    launch_counts = (
        select(
            AppLaunchEvent.app_id.label("app_id"),
            func.count(AppLaunchEvent.id).label(
                "launch_count_7d"
            ),
            func.count(
                distinct(func.date(AppLaunchEvent.observed_at))
            ).label("active_days_7d"),
        )
        .where(
            func.julianday(AppLaunchEvent.observed_at)
            >= func.julianday(cutoff.isoformat()),
            func.julianday(AppLaunchEvent.observed_at)
            < func.julianday(now.isoformat())
        )
        .group_by(AppLaunchEvent.app_id)
        .subquery()
    )

    statement = (
        select(
            AppUsage.id,
            AppUsage.display_name,
            AppUsage.exe_name,
            AppUsage.exe_path,
            AppUsage.total_focus_sec,
            AppUsage.last_seen_at,
            AppUsage.is_auto_start,
            AppUsage.suggestion_status,
            func.coalesce(
                launch_counts.c.launch_count_7d, 0
            ).label("launch_count_7d"),
            func.coalesce(
                launch_counts.c.active_days_7d, 0
            ).label("active_days_7d")
        )
        .outerjoin(
            launch_counts,
            launch_counts.c.app_id == AppUsage.id,
        )
        .where(
            or_(
                AppUsage.suggestion_status.in_(
                    ["pending", "approved"]
                ),
                AppUsage.is_auto_start == 1,
            )
        )
        .order_by(AppUsage.display_name, AppUsage.id)
    )

    rows = session.execute(statement).mappings().all()

    results = []

    for row in rows:
        app = dict(row)

        app["is_auto_start"] = bool(app["is_auto_start"])

        results.append(app)
    return results


def get_startup_app(
    session: Session,
    app_id: int,
) -> dict:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=7)

    launch_counts = (
        select(
            func.count(AppLaunchEvent.id).label("launch_count_7d"),
            func.count(
                distinct(func.date(AppLaunchEvent.observed_at))
            ).label("active_days_7d")
        )
        .where(
            AppLaunchEvent.app_id == app_id,
            func.julianday(AppLaunchEvent.observed_at)
            >= func.julianday(cutoff.isoformat()),
            func.julianday(AppLaunchEvent.observed_at)
            < func.julianday(now.isoformat()),
        )
        .subquery()
    )

    statement = (
        select(
            AppUsage.id,
            AppUsage.display_name,
            AppUsage.exe_name,
            AppUsage.exe_path,
            AppUsage.total_focus_sec,
            AppUsage.last_seen_at,
            AppUsage.is_auto_start,
            AppUsage.suggestion_status,
            launch_counts.c.launch_count_7d,
            launch_counts.c.active_days_7d,
        )
        .select_from(AppUsage)
        .join(launch_counts, true())
        .where(AppUsage.id == app_id)
    )

    row = session.execute(statement).mappings().one_or_none()

    if row is None:
        raise LookupError(f"App with ID {app_id} was not found")

    result = dict(row)
    result["is_auto_start"] = bool(result["is_auto_start"])

    return result

DRIVE_FIXED = 3

def is_valid_local_exe(saved_path: str) -> bool:
    if not saved_path or not isinstance(saved_path, str):
        return False

    if saved_path.startswith(("\\\\", "//")):
        return False


    try:
        original = Path(saved_path)

        if(
            not original.is_absolute()
            or not original.drive
            or original.suffix.lower() != ".exe"
        ):
            return False


        resolved = original.resolve(strict=True)

        if str(resolved).startswith(("\\\\", "//")):
            return False

        if (
            not resolved. is_absolute()
            or resolved.suffix.lower() != ".exe"
            or not resolved.is_file()
        ):
            return False

        if ":" in str(resolved)[len(resolved.drive):]:
            return False

        get_drive_type = ctypes.windll.kernel32.GetDriveTypeW
        get_drive_type.argtypes = [ctypes.c_wchar_p]
        get_drive_type.restype = ctypes.c_uint

        return get_drive_type(resolved.anchor) == DRIVE_FIXED

    except(OSError, ValueError, RuntimeError):
        return False



def approve_startup_suggestion(
    session: Session,
    app_id: int
) -> AppUsage:

    timestamp = (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )

    statement = select(AppUsage).where(AppUsage.id == app_id)
    app = session.scalar(statement)

    if app is None:
        raise LookupError(f"App with ID {app_id} was not found")

    if (
        app.suggestion_status == "approved" and
        app.is_auto_start
    ):
        return app

    if app.suggestion_status not in {"pending", "approved"}:
        raise InvalidStartupState("Only pending suggestions can be approved")

    if not is_valid_local_exe(app.exe_path):
        raise InvalidStartupExecutable("The saved executable is missing or is not a valid local .exe file")


    app.is_auto_start = 1
    app.suggestion_status = "approved"
    app.suggestion_updated_at = timestamp
    app.updated_at = timestamp

    session.add(
        ActivityLog(
            command_id=None,
            action_type="STARTUP_APPROVED",
            summary=f"Startup approval saved for {app.display_name}.",
            status="success",
            error_code=None,
            created_at=timestamp
        )
    )

    session.flush()

    return app

def disable_startup_suggestion(
    session: Session,
    app_id: int
) -> AppUsage:

    timestamp = (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )

    statement = select(AppUsage).where(AppUsage.id == app_id)
    app = session.scalar(statement)

    if app is None:
        raise LookupError(f"App with {app_id} was not found")

    if app.is_auto_start == 0:
        return app

    app.is_auto_start = 0
    app.suggestion_updated_at = timestamp
    app.updated_at = timestamp

    session.add(
        ActivityLog(
            command_id = None,
            action_type="STARTUP_DISABLED",
            summary=f"Start up disabled for {app.display_name}",
            status="success",
            error_code=None,
            created_at=timestamp
        )
    )

    session.flush()
    return app

def dismiss_startup_suggestion(
    session: Session,
    app_id: int
) -> AppUsage:
    timestamp = (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )

    statement = select(AppUsage).where(AppUsage.id == app_id)
    app = session.scalar(statement)

    if app is None:
        raise LookupError(f"App with ID {app_id} was not found")


    if app.suggestion_status == "dismissed":
        return app

    app.suggestion_status = "dismissed"
    app.suggestion_updated_at = timestamp
    app.updated_at = timestamp

    session.add(
            ActivityLog(
                command_id=None,
                action_type="STARTUP_DISMISSED",
                summary=f"Startup suggestion dismissed for {app.display_name}.",
                status="success",
                error_code=None,
                created_at=timestamp
            )
        )

    session.flush()

    return app