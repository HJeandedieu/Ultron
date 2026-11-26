from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKey, CheckConstraint

class LocalDocument(Base):
    __tablename__ = "local_documents"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    root_id: Mapped[int] = mapped_column(
            ForeignKey("approved_roots.id", ondelete="cascade")
    )
    title: Mapped[str] = mapped_column()
    format: Mapped[str] = mapped_column()
    file_path: Mapped[str] = mapped_column()
    path_key: Mapped[str] = mapped_column(unique=True)
    created_at: Mapped[str] = mapped_column()
    
    __table_args__=(
        CheckConstraint("format IN ('md', 'docx')", name="ck_local_documents_format"),
    )