from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

from app.api import auth, docs, repos, search
from app.database import Base, engine, ensure_schema

Base.metadata.create_all(bind=engine)
ensure_schema()

app = FastAPI(title="GitMind Backend")

allowed_origins = []

configured_origins = os.getenv("BACKEND_ALLOWED_ORIGINS", "").strip()
if configured_origins:
    allowed_origins.extend([origin.strip() for origin in configured_origins.split(",") if origin.strip()])

frontend_url = os.getenv("FRONTEND_URL", "").strip()
if frontend_url:
    allowed_origins.append(frontend_url.rstrip("/"))

if not allowed_origins:
    allowed_origins = [
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:5174",
        "http://localhost:5174",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(repos.router)
app.include_router(search.router)
app.include_router(docs.router)


@app.get("/")
def root():
    return {"message": "GitMind backend is running"}
