from importlib.metadata import version
from typing import Literal

from fastapi import FastAPI, Response
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok"] = Field(description="Liveness status of this API process.")


def create_app() -> FastAPI:
    app = FastAPI(title="BBcast API", version=version("bbcast-api"))

    @app.get("/health", response_model=HealthResponse)
    async def health(response: Response) -> HealthResponse:
        response.headers["Cache-Control"] = "no-store"
        return HealthResponse(status="ok")

    return app
