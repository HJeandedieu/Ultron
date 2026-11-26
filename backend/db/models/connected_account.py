from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column

class ConnectedAccount(Base):
    __tablename__ = "connected_accounts"