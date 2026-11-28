"""JanAdhikar FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.db.seed import seed_all
from app.routers import admin, ai, auth, cases, public, schemes, users

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure tables and baseline verified seed exist on boot if DB is empty
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    yield


is_prod = settings.environment.lower() == "production" and not settings.debug

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="JanAdhikar — Independent AI-powered citizen assistance platform for India.",
    docs_url=None if is_prod else "/api/docs",
    redoc_url=None if is_prod else "/api/redoc",
    openapi_url=None if is_prod else "/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'"
    )
    if settings.environment.lower() == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    path = request.url.path
    if path.startswith(f"{settings.api_v1_prefix}/auth") or path.startswith(f"{settings.api_v1_prefix}/users"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response.headers["Pragma"] = "no-cache"
    return response


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "service": "janadhikar-api",
        "version": settings.app_version,
        "ai_provider": settings.ai_provider,
    }


api_prefix = settings.api_v1_prefix
app.include_router(auth.router, prefix=api_prefix)
app.include_router(users.router, prefix=api_prefix)
app.include_router(schemes.router, prefix=api_prefix)
app.include_router(ai.router, prefix=api_prefix)
app.include_router(cases.router, prefix=api_prefix)
app.include_router(public.router, prefix=api_prefix)
app.include_router(admin.router, prefix=api_prefix)
