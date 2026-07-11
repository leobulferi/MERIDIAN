"""ASGI entrypoint: `uvicorn meridian_backend.main:app`."""

from meridian_backend.app import create_app

app = create_app()
