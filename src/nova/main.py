"""NOVA API entry point — FastAPI application."""

from fastapi import FastAPI

from nova.config import settings

app = FastAPI(
    title="NOVA API",
    version="0.1.0",
    description="Local-first multi-agent personal AI system",
)


@app.get("/api/v1/health", tags=["health"])
def health() -> dict:
    """Service health check."""
    return {
        "status": "ok",
        "service": "nova",
        "version": "0.1.0",
        "env": settings.nova_env,
    }


@app.get("/", tags=["health"])
def root() -> dict:
    return {"message": "NOVA API is running", "docs": "/docs"}
