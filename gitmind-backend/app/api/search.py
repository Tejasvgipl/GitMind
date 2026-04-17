from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import SessionLocal

router = APIRouter(prefix="/search", tags=["Search"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=List[schemas.CodeFileResponse])
def search_files(q: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    search_term = f"%{q}%"
    results = (
        db.query(models.CodeFile)
        .filter(
            or_(
                models.CodeFile.file_path.ilike(search_term),
                models.CodeFile.language.ilike(search_term),
                models.CodeFile.summary.ilike(search_term),
            )
        )
        .all()
    )
    return results
