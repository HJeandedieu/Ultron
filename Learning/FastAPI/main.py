from fastapi import FastAPI, HTTPException
import uvicorn
from random import choice

from pydantic import BaseModel

app = FastAPI()

class JokeCreate(BaseModel):
    setup: str
    punchline: str
    tag: str
    

jokes: list[dict] = [
    {
        "setup": "Why do programmers prefer dark mode?",
        "punchline": "Because light attracts bugs.",
        "tag": "Python"
    },
    
    {
        "setup": "What is Indently's favorite programming language?",
        "punchline": "The one that pays the most!",
        "tag": "Indently"
    },
    {
        "setup": "Programming shieee",
        "punchline": "Why is programming so addictive",
        "tag": "Programming"
    },
    {
        "setup": "A",
        "punchline": "B",
        "tag": "C"
    }
]

@app.get("/")
def read_root():
    return {"message": "Welcome to Jokes API \n Free Jokes for everyone!"}

@app.get("/joke")
def get_joke(tag: str | None = None) -> dict:
    
    if tag is not None:
        filtered: list[dict] = [j for j in jokes if j[tag] == tag]
        
        if not filtered:
            raise HTTPException(status_code=404, detail=f"No jokes with tag '{tag}'")
        return choice(filtered)
    
    return choice(jokes)
        
        
        
        
@app.get("/joke/{joke_id}")
def get_joke(joke_id: int) -> dict:
    if(joke_id >= len(jokes) or joke_id < 0):
        raise HTTPException(status_code=404, detail="Joke Not found")
    
    return jokes[joke_id]


@app.post("/joke")
def add_joke(joke: JokeCreate) -> dict:
    new_joke: dict = {
        "setup": joke.setup,
        "punchline": joke.punchline,
        "tag": joke.tag
    }
    
    jokes.append(new_joke)
    
    return {
        "message": "Joke added",
        "id": len(jokes) - 1,
        "joke": new_joke,
    }
    
    
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)