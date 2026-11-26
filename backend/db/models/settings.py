from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import CheckConstraint

class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(primary_key=True)
    value_json: Mapped[str] = mapped_column()
    updated_at: Mapped[str] = mapped_column()
    
    __table_args__=(
        CheckConstraint("json_valid(value_json)", name="ck_settings_value_json"),
    )

    