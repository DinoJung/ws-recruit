from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.experiences import router as experiences_router
from app.api.generation import router as generation_router
from app.api.health import router as health_router
from app.api.jobs import router as jobs_router
from app.config import settings


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI 자소서 에이전트 API",
        description="3C4P 방법론 기반 맞춤형 자소서 생성 서비스",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.backend_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(experiences_router, prefix="/api/v1")
    app.include_router(generation_router, prefix="/api/v1/generate", tags=["generation"])
    app.include_router(health_router, prefix="/api/v1", tags=["health"])
    app.include_router(jobs_router, prefix="/api/v1")

    return app


app = create_app()
