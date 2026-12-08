from multiprocessing import freeze_support

import uvicorn

import config
from main import app

def main() -> None:
    server_config = uvicorn.Config(
        app,
        host=config.HOST,
        port=int(config.PORT),
        reload=False,
        workers=1,
        loop="asyncio",
        http="h11",
        ws="websockets",
        timeout_graceful_shutdown=3,
    )

    server = uvicorn.Server(server_config)

    def request_shutdown() -> None:
        server.should_exit = True

    app.state.request_shutdown = request_shutdown

    try:
        server.run()
    finally:
        app.state.request_shutdown = None


if __name__ == "__main__":
    freeze_support()
    main()