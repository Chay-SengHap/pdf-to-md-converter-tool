from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.body_limit import RequestBodyLimitMiddleware

from app.config import settings
from app.routes.convert import MAX_FILE
from app.routes.convert import router as convert_router
from app.routes.health import router as health_router

app = FastAPI(
    title="PDF to Markdown API",
    description="Convert selectable-text PDFs into Markdown.",
    version="0.1.0",
)
app.add_middleware(RequestBodyLimitMiddleware, max_body_size=MAX_FILE + 65536)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Accept", "Content-Type"],
)
app.include_router(health_router, prefix="/api/v1")
app.include_router(convert_router, prefix="/api/v1")
