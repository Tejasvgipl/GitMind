from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import SessionLocal
from app.services.repo_service import clone_repository, import_local_repository
from app.services.indexer_service import scan_repo

router = APIRouter(prefix="/repos", tags=["Repos"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def serialize_repo(repo: models.Repo):
    is_local = repo.github_url.startswith("local:")
    return {
        "id": repo.id,
        "name": repo.name,
        "github_url": repo.github_url,
        "local_path": repo.local_path,
        "status": repo.status,
        "source_type": "local" if is_local else "github",
        "source_value": repo.local_path if is_local else repo.github_url,
    }


def save_indexed_repo(
    *,
    db: Session,
    name: str,
    source_value: str,
    local_path: str,
):
    db_repo = models.Repo(
        name=name,
        github_url=source_value,
        local_path=local_path,
        status="indexed",
    )
    db.add(db_repo)
    db.commit()
    db.refresh(db_repo)

    indexed_files = scan_repo(local_path)

    for item in indexed_files:
        code_file = models.CodeFile(
            repo_id=db_repo.id,
            file_path=item["file_path"],
            language=item["language"],
            summary=item["summary"],
        )
        db.add(code_file)

    db.commit()
    return db_repo


@router.post("/", response_model=schemas.RepoResponse)
def add_repo(repo: schemas.RepoCreate, db: Session = Depends(get_db)):
    existing = db.query(models.Repo).filter(models.Repo.github_url == repo.github_url).first()
    if existing:
        raise HTTPException(status_code=400, detail="Repo already added")

    repo_name, local_path = clone_repository(repo.github_url)
    db_repo = save_indexed_repo(
        db=db,
        name=repo_name,
        source_value=repo.github_url,
        local_path=local_path,
    )
    return serialize_repo(db_repo)


@router.post("/local", response_model=schemas.RepoResponse)
def add_local_repo(repo: schemas.LocalRepoCreate, db: Session = Depends(get_db)):
    source_value = f"local:{repo.local_path}"
    existing = db.query(models.Repo).filter(models.Repo.github_url == source_value).first()
    if existing:
        raise HTTPException(status_code=400, detail="Local folder already added")

    repo_name, local_path = import_local_repository(repo.local_path)
    db_repo = save_indexed_repo(
        db=db,
        name=repo_name,
        source_value=source_value,
        local_path=local_path,
    )
    return serialize_repo(db_repo)


@router.get("/", response_model=List[schemas.RepoResponse])
def list_repos(db: Session = Depends(get_db)):
    repos = db.query(models.Repo).order_by(models.Repo.id.desc()).all()
    return [serialize_repo(repo) for repo in repos]


@router.get("/{repo_id}/files", response_model=List[schemas.CodeFileResponse])
def get_repo_files(repo_id: int, db: Session = Depends(get_db)):
    repo = db.query(models.Repo).filter(models.Repo.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repo not found")

    files = db.query(models.CodeFile).filter(models.CodeFile.repo_id == repo_id).all()
    return files
