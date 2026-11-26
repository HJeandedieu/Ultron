from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKey, CheckConstraint, Index, text

class LocalTrack(Base):
    __tablename__ = "local_tracks"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    root_id: Mapped[int] = mapped_column(ForeignKey("approved_roots.id", ondelete="cascade"))
    title: Mapped[str] = mapped_column()
    artist: Mapped[str | None] = mapped_column(nullable=True)
    album: Mapped[str | None] = mapped_column(nullable=True)
    file_path: Mapped[str] = mapped_column()
    path_key: Mapped[str] = mapped_column(unique=True)
    duration_sec: Mapped[float | None] = mapped_column()
    size_bytes: Mapped[int] = mapped_column(
        
        nullable=False,
    )
    modified_at: Mapped[str] = mapped_column()
    available: Mapped[int] = mapped_column(
        default=1,
        server_default=text("1")
    )
    last_seen_scan_id: Mapped[str | None] = mapped_column()
    indexed_at: Mapped[str] = mapped_column()
    
    __table_args__=(
        Index("idx_tracks_root", "root_id"),
        Index("idx_tracks_title", title.collate("NOCASE"), "id"),
        CheckConstraint("size_bytes >= 0", name="ck_local_tracks_size_bytes"),
        CheckConstraint("duration_sec IS NULL OR duration_sec >= 0", name="ck_local_tracks_duration_sec"),
        CheckConstraint("available IN (0,1)", name="ck_local_tracks_available"),
    )
