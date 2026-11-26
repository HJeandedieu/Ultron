from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKey, CheckConstraint, Index, text

class LocalFile(Base):
    __tablename__ = "local_files"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    root_id: Mapped[int] = mapped_column(
        ForeignKey("approved_roots.id", ondelete="cascade")
    )
    name: Mapped[str] = mapped_column()
    file_path: Mapped[str] = mapped_column()
    path_key: Mapped[str] = mapped_column(unique=True)
    extension: Mapped[str] = mapped_column()
    size_bytes: Mapped[int] = mapped_column()
    modified_at: Mapped[str] = mapped_column()
    available: Mapped[int] = mapped_column(
        default=1,
        server_default=text("1")
    )
    indexed_at: Mapped[str] = mapped_column()
    
    __table_args__ = (
        Index("idx_files_root_name", "root_id", name.collate("NOCASE"), "id"),
        CheckConstraint("size_bytes >= 0", name="ck_local_files_size_bytes"),
        CheckConstraint("available IN (0,1)", name="ck_local_files_available"),
    )
