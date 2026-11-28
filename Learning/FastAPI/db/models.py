from database import Base

from sqlalchemy.orm import Mapped, mapped_column

class Joke(Base):
    __tablename__ = "Jokes"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    setup: Mapped[str]
    punchline: Mapped[str]
    tag: Mapped[str]