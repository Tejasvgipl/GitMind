from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import SessionLocal
from app.services.docs_service import analyze_repository

router = APIRouter(prefix="/docs-analysis", tags=["Docs"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/{repo_id}", response_model=schemas.RepoAnalysisResponse)
def get_repo_docs(repo_id: int, db: Session = Depends(get_db)):
    repo = db.query(models.Repo).filter(models.Repo.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repo not found")

    return analyze_repository(repo.local_path)
