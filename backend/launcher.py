from multiprocessing import freeze_support

import uvicorn

import config
from main import app

def main() -> None:
    uvicorn.run(
        app,
        host=config.HOST,
        port=int(config.PORT),
        reload=False,
        workers=1,
        loop="asyncio",
        http="h11",
        ws="websockets"
    )
    
    
if __name__ == "__main__":
    freeze_support()
    main()