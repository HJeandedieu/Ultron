from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column

class Conversation(Base):
    __tablename__ = "conversations"
    
    
class Message(Base):
    __tablename__ = "messages"