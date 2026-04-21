from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app import models, schemas
from app.api.deps import get_current_user, get_db

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("/", response_model=List[schemas.CodeFileResponse])
def search_files(
    q: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    search_term = f"%{q}%"
    results = (
        db.query(models.CodeFile)
        .join(models.Repo, models.Repo.id == models.CodeFile.repo_id)
        .join(models.UserRepo, models.UserRepo.repo_id == models.Repo.id)
        .filter(models.UserRepo.user_id == current_user.id)
        .filter(
            or_(
                models.CodeFile.file_path.ilike(search_term),
                models.CodeFile.language.ilike(search_term),
                models.CodeFile.summary.ilike(search_term),
                models.CodeFile.user_summary.ilike(search_term),
            )
        )
        .all()
    )
    return [
        {
            "id": file.id,
            "file_path": file.file_path,
            "language": file.language,
            "summary": file.user_summary or file.summary,
            "generated_summary": file.summary,
            "user_summary": file.user_summary,
        }
        for file in results
    ]
