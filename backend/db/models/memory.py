from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column

class MemoryItem(Base):
    __tablename__ = "memory_items"