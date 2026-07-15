from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from config import get_settings
from routers import cv, session, health

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    print("🚀 JobFit FastAPI starting up...")
    # Pre-load embedding model on startup
    from matchers.embedding import get_embedding_model
    get_embedding_model()
    print("✅ Embedding model loaded")
    yield
    print("👋 JobFit FastAPI shutting down...")


app = FastAPI(
    title="JobFit AI Backend",
    description="CV parsing, JD crawling, matching and feedback generation",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["Health"])
app.include_router(cv.router, prefix="/cv", tags=["CV"])
app.include_router(session.router, prefix="/session", tags=["Session"])
