from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column

class ProviderSecret(Base):
    __tablename__ = "provider_secrets"