"""JanAdhikar FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.db.seed import harden_legacy_demo_accounts, seed_all, sync_verified_flagship_schemes
from app.routers import admin, ai, auth, cases, public, schemes, users

settings = get_settings()
logger = logging.getLogger("janadhikar.app")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.validate_production_security()
    # Ensure tables and baseline verified seed exist on boot if DB is empty
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_all(db)
        sync_verified_flagship_schemes(db)
        harden_legacy_demo_accounts(db)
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

app.add_middleware(GZipMiddleware, minimum_size=2048)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Log exception class + path only; never return stack traces, internal file paths, or secrets
    logger.error("Unhandled %s on %s %s", type(exc).__name__, request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    )
    if settings.environment.lower() == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    path = request.url.path
    private_prefixes = (
        f"{settings.api_v1_prefix}/auth",
        f"{settings.api_v1_prefix}/users",
        f"{settings.api_v1_prefix}/cases",
        f"{settings.api_v1_prefix}/admin",
        f"{settings.api_v1_prefix}/ai",
    )
    if path.startswith(private_prefixes):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Vary"] = "Cookie, Authorization"
    elif request.method == "GET" and path.startswith(
        (
            f"{settings.api_v1_prefix}/states",
            f"{settings.api_v1_prefix}/schemes",
            f"{settings.api_v1_prefix}/problems",
            f"{settings.api_v1_prefix}/categories",
            f"{settings.api_v1_prefix}/sources",
            f"{settings.api_v1_prefix}/templates",
        )
    ):
        response.headers["Cache-Control"] = "public, max-age=60, stale-while-revalidate=300"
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
