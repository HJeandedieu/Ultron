import ntpath
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func, update
from sqlalchemy.orm import Session
from sqlalchemy.dialects.sqlite import insert

from db.models import AppUsage
from db.models.app_usage import AppLaunchEvent, AppFocusSession

def find_or_create_app(
    session: Session,
    *,
    exe_path: str,
    process_name: str | None,
    observed_at: str,
) -> int:
    
    if not exe_path or not ntpath.isabs(exe_path):
        raise ValueError("An absolute executable path is required")
    
    normalized_path = ntpath.normpath(exe_path)
    path_key = ntpath.normcase(normalized_path)
    
    statement = select(AppUsage).where(
        AppUsage.path_key == path_key
    )
    
    app = session.scalar(statement)
    
    if app is None: 
        exe_name = ntpath.basename(normalized_path)
        
        app = AppUsage(
            exe_name=exe_name,
            display_name=process_name or exe_name,
            exe_path=normalized_path,
            path_key=path_key,
            last_seen_at=observed_at,
            created_at=observed_at,
            updated_at=observed_at
        )
        session.add(app)
    else:
        if(
            app.last_seen_at is None
            or observed_at > app.last_seen_at
        ):
            app.last_seen_at = observed_at
            
        app.updated_at = observed_at
        
    session.flush()
    return app.id

def record_launch_event(
    session: Session,
    *,
    app_id: int,
    pid: int,
    process_created_at: str,
    observed_at: str
) -> bool:
    if pid <= 0 :
        raise ValueError("PID must be greater than zero.")
    
    statement = (
        insert(AppLaunchEvent)
        .values(
            app_id=app_id,
            pid=pid,
            process_created_at=process_created_at,
            observed_at=observed_at
        )
        .on_conflict_do_nothing(
            index_elements=[
                "app_id",
                "pid",
                "process_created_at"
            ]
        )
        
        .returning(AppLaunchEvent.id)
    )
    
    inserted_id = session.execute(statement).scalar_one_or_none()
    return inserted_id is not None


def record_focus_interval(
    session: Session,
    *,
    app_id: int,
    started_at: str,
    ended_at: str,
    focus_sec: int,
) -> bool:
    if focus_sec <= 0:
        raise ValueError("Focus seconds must be positive.")
    
    statement = (
        insert(AppFocusSession)
        .values(
            app_id=app_id,
            started_at=started_at,
            ended_at=ended_at,
            focus_sec=focus_sec
        )
        .on_conflict_do_nothing(
            index_elements=[
                "app_id",
                "started_at",
                "ended_at"
            ]
        )
        .returning(AppFocusSession.id)
    )
    
    inserted_id = session.execute(statement).scalar_one_or_none()
    
    if inserted_id is None:
        return False
    
    session.execute(
        update(AppUsage)
        .where(AppUsage.id == app_id)
        .values(total_focus_sec = AppUsage.total_focus_sec + focus_sec)
    )
    
    return True


def get_seven_day_usage(
    session: Session,
    *, 
    now: datetime | None = None,
) -> dict:
    now = now or datetime.now(timezone.utc)
    
    if now.tzinfo is None:
        raise ValueError("now must include a timezone")
    
    now = now.astimezone(timezone.utc)
    cutoff = now - timedelta(days=7)
    
    def parse_timestamp(value: str) -> datetime:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).astimezone(timezone.utc)
        
    results = {}
    
    def get_app_result(app: AppUsage) -> dict:
        if app.id not in results:
            results[app.id] = {
                "app_id": app.id,
                "display_name": app.display_name,
                "exe_path": app.exe_path,
                "launch_count": 0,
                "foreground_sec": 0.0
            }
        return results[app.id]
    
    launch_rows = session.execute(
        select(
            AppUsage,
             func.count(AppLaunchEvent.id),
        )
        .join(
            AppLaunchEvent,
            AppLaunchEvent.app_id == AppUsage.id
        )
        .where(
            func.julianday(AppLaunchEvent.observed_at)
            >= func.julianday(cutoff.isoformat()),
            func.julianday(AppLaunchEvent.observed_at)
            < func.julianday(now.isoformat()),
        )
        .group_by(AppUsage.id)
    )
    
    for app, launch_count in launch_rows:
        get_app_result(app)["launch_count"] = launch_count
        
    focus_rows = session.execute(
        select(AppUsage, AppFocusSession)
        .join(
            AppFocusSession,
            AppFocusSession.app_id == AppUsage.id,
        )
        .where(
            func.julianday(AppFocusSession.ended_at)
            > func.julianday(cutoff.isoformat()),
            func.julianday(AppFocusSession.started_at)
            < func.julianday(now.isoformat()),
        )
    )
    
    for app, focus in focus_rows:
        start = parse_timestamp(focus.started_at)
        end = parse_timestamp(focus.ended_at)
        duration = (end - start).total_seconds()
        
        if duration <= 0:
            continue
        
        overlap = (
            min(end, now) - max(start, cutoff)
        ).total_seconds()
        
        if overlap > 0:
            get_app_result(app)["foreground_sec"] += (
                focus.focus_sec * overlap / duration
            )
            
    apps = list(results.values())
    
    for app in apps:
        app["foreground_sec"] = round(app["foreground_sec"], 3)
        
    apps.sort(
        key=lambda app: (
            -app["foreground_sec"],
            -app["launch_count"],
            app["app_id"],
        )
    )
    
    return {
        "from": cutoff.isoformat(),
        "to": now.isoformat(),
        "apps": apps
    }
