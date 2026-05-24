import uvicorn
from fastapi import FastAPI

from app.api.departments import router as departments_router
from app.core.config import settings
from app.core.logging import setup_logging

setup_logging(debug=settings.DEBUG)

app = FastAPI(
    title="Test API",
    description="REST API for managing organizational departments and employees",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.include_router(departments_router)


@app.get("/health", tags=["system"])
async def health() -> dict:
    return {"status": "ok"}


def run():
    uvicorn.run(
        "app.entrypoints.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )

if __name__ == "__main__":
    run()