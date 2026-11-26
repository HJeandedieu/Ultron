from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column

class ProviderCache(Base):
    __tablename__ = "provider_cache"
    

class IntegrationSyncState(Base):
    __tablename__ = "integration_sync_state"