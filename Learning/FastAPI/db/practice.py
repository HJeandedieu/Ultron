from models import Joke
from database import Base,engine

from sqlalchemy.orm import Session
from sqlalchemy import select

Base.metadata.create_all(engine)


    
    
    
with Session(engine) as session:
    
    statement = select(Joke).where(Joke.tag == "Programming")
    
    jokes = session.scalars(statement).all()
    
    for joke in jokes:
        print(joke.id, joke.setup)
    
    
    
with Session(engine) as session:
    
    joke = session.get(Joke, 2)
    
    if joke is not None:
        session.delete(joke);
        session.commit();
        print("Deletion successful")
        
    
    
with Session(engine) as session:
    
    joke = session.get(Joke, 7)
    
    if joke is not None:
        session.delete(joke)
        session.commit()
        print("Joke 7 deleted")
        
    session.rollback()
    print("Roll Back")

    
    
