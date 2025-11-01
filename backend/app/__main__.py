import uvicorn

from app.main import create_app


def run() -> None:
    uvicorn.run(
        create_app(),
        host="0.0.0.0",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    run()
