from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import CheckConstraint, UniqueConstraint, text

class ApprovedRoot(Base):
    __tablename__ = "approved_roots"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column()
    path: Mapped[str] = mapped_column()
    path_key: Mapped[str] = mapped_column()
    enabled: Mapped[int] = mapped_column(
        default=1,
        server_default=text("1"),
        nullable=False
    )
    
    approved_at: Mapped[str] = mapped_column()
    
    __table_args__=(
        UniqueConstraint("kind", "path_key"),
        CheckConstraint("enabled IN (0,1)", name="ck_approved_roots_enabled"),
        CheckConstraint("kind IN ('music', 'files', 'notes')", name="ck_approved_roots_kind")
    )