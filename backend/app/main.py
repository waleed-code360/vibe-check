import asyncio

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator

from app.config import get_allowed_origins
from app.repository_analyzer import (
    AnalysisResult,
    RepositoryAnalysisError,
    analyze_public_repository,
    parse_github_repository_url,
)


app = FastAPI(
    title="VibeCheck API",
    description="Public GitHub repository metadata analysis for VibeCheck.",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


class HealthResponse(BaseModel):
    status: str


class AnalyzeRequest(BaseModel):
    repository_url: str

    @field_validator("repository_url")
    @classmethod
    def validate_repository_url(cls, value: str) -> str:
        parse_github_repository_url(value)
        return value.strip()


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/api/analyze", response_model=AnalysisResult, tags=["Analysis"])
async def analyze_repository(request: AnalyzeRequest) -> AnalysisResult:
    """Download and inspect a public repository without executing its contents."""
    try:
        return await asyncio.to_thread(
            analyze_public_repository,
            request.repository_url,
        )
    except RepositoryAnalysisError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail=error.message,
        ) from error
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Repository analysis failed unexpectedly. Please try again.",
        ) from error
