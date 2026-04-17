from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import docs, repos, search
from app.database import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(title="GitMind Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(repos.router)
app.include_router(search.router)
app.include_router(docs.router)


@app.get("/")
def root():
    return {"message": "GitMind backend is running"}
