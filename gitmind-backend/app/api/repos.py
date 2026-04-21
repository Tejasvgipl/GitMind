from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import models, schemas
from app.api.deps import get_accessible_repo, get_current_user, get_db
from app.services.indexer_service import scan_repo
from app.services.repo_service import (
    clone_repository,
    import_local_repository,
    normalize_github_url,
    normalize_local_repo_path,
)
from app.services.token_service import decrypt_github_token

router = APIRouter(prefix="/repos", tags=["Repos"])


def repo_source_url(repo: models.Repo):
    if repo.github_url.startswith("private:"):
        return repo.github_url.split(":", 2)[2]
    return repo.github_url


def build_private_repo_storage_key(user_id: int, github_url: str):
    return f"private:{user_id}:{normalize_github_url(github_url)}"


def serialize_repo(repo: models.Repo, already_indexed: bool = False):
    is_local = repo.github_url.startswith("local:")
    source_url = repo_source_url(repo)
    return {
        "id": repo.id,
        "name": repo.name,
        "github_url": source_url,
        "local_path": repo.local_path,
        "status": repo.status,
        "source_type": "local" if is_local else "github",
        "source_value": repo.local_path if is_local else source_url,
        "already_indexed": already_indexed,
    }


def link_repo_to_user(db: Session, user_id: int, repo_id: int):
    link = (
        db.query(models.UserRepo)
        .filter(models.UserRepo.user_id == user_id, models.UserRepo.repo_id == repo_id)
        .first()
    )
    if link:
        link.last_viewed_at = datetime.utcnow()
        db.commit()
        db.refresh(link)
        return link

    link = models.UserRepo(user_id=user_id, repo_id=repo_id)
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


def find_existing_github_repo(db: Session, github_url: str, current_user_id: int):
    normalized_url = normalize_github_url(github_url)
    candidates = db.query(models.Repo).filter(~models.Repo.github_url.startswith("local:")).all()

    for candidate in candidates:
        if normalize_github_url(repo_source_url(candidate)) == normalized_url:
            if candidate.is_private and candidate.owner_user_id != current_user_id:
                continue
            expected_stored_url = (
                build_private_repo_storage_key(current_user_id, normalized_url)
                if candidate.is_private
                else normalized_url
            )
            if candidate.github_url != expected_stored_url:
                candidate.github_url = expected_stored_url
                db.commit()
                db.refresh(candidate)
            return candidate

    return None


def find_existing_local_repo(db: Session, local_path: str):
    normalized_path = normalize_local_repo_path(local_path)
    expected_source = f"local:{normalized_path}"
    candidates = db.query(models.Repo).filter(models.Repo.github_url.startswith("local:")).all()

    for candidate in candidates:
        stored_path = candidate.github_url[len("local:") :]
        if normalize_local_repo_path(stored_path) == normalized_path:
            if candidate.github_url != expected_source:
                candidate.github_url = expected_source
                db.commit()
                db.refresh(candidate)
            return candidate

    return None


def save_indexed_repo(
    *,
    db: Session,
    name: str,
    source_value: str,
    local_path: str,
    is_private: bool = False,
    owner_user_id: Optional[int] = None,
):
    stored_source_value = (
        build_private_repo_storage_key(owner_user_id, source_value)
        if is_private and owner_user_id is not None
        else source_value
    )
    db_repo = models.Repo(
        name=name,
        github_url=stored_source_value,
        local_path=local_path,
        status="indexed",
        is_private=1 if is_private else 0,
        owner_user_id=owner_user_id,
    )
    db.add(db_repo)
    db.commit()
    db.refresh(db_repo)

    indexed_files = scan_repo(local_path)
    for item in indexed_files:
        db.add(
            models.CodeFile(
                repo_id=db_repo.id,
                file_path=item["file_path"],
                language=item["language"],
                summary=item["summary"],
            )
        )

    db.commit()
    return db_repo


@router.post("/", response_model=schemas.RepoResponse)
def add_repo(
    repo: schemas.RepoCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    normalized_url = normalize_github_url(repo.github_url)
    token_to_use = repo.github_token or decrypt_github_token(current_user.github_access_token)
    using_private_access = bool(token_to_use)
    existing = find_existing_github_repo(db, normalized_url, current_user.id)
    if existing:
        link_repo_to_user(db, current_user.id, existing.id)
        return serialize_repo(existing, already_indexed=True)

    repo_name, local_path = clone_repository(
        normalized_url,
        token_to_use,
        allow_local_reuse=not using_private_access,
    )
    db_repo = save_indexed_repo(
        db=db,
        name=repo_name,
        source_value=normalized_url,
        local_path=local_path,
        is_private=using_private_access,
        owner_user_id=current_user.id if using_private_access else None,
    )
    link_repo_to_user(db, current_user.id, db_repo.id)
    return serialize_repo(db_repo)


@router.post("/local", response_model=schemas.RepoResponse)
def add_local_repo(
    repo: schemas.LocalRepoCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    normalized_path = normalize_local_repo_path(repo.local_path)
    source_value = f"local:{normalized_path}"
    existing = find_existing_local_repo(db, normalized_path)
    if existing:
        link_repo_to_user(db, current_user.id, existing.id)
        return serialize_repo(existing, already_indexed=True)

    repo_name, local_path = import_local_repository(normalized_path)
    db_repo = save_indexed_repo(db=db, name=repo_name, source_value=source_value, local_path=local_path)
    link_repo_to_user(db, current_user.id, db_repo.id)
    return serialize_repo(db_repo)


@router.get("/", response_model=List[schemas.RepoResponse])
def list_repos(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    repos = (
        db.query(models.Repo)
        .join(models.UserRepo, models.UserRepo.repo_id == models.Repo.id)
        .filter(models.UserRepo.user_id == current_user.id)
        .order_by(models.UserRepo.last_viewed_at.desc(), models.Repo.id.desc())
        .all()
    )
    return [serialize_repo(repo) for repo in repos]


@router.get("/{repo_id}/files", response_model=List[schemas.CodeFileResponse])
def get_repo_files(
    repo_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    repo = get_accessible_repo(repo_id, current_user, db)

    link = (
        db.query(models.UserRepo)
        .filter(models.UserRepo.user_id == current_user.id, models.UserRepo.repo_id == repo.id)
        .first()
    )
    if link:
        link.last_viewed_at = datetime.utcnow()
        db.commit()

    files = db.query(models.CodeFile).filter(models.CodeFile.repo_id == repo_id).all()
    return [
        {
            "id": file.id,
            "file_path": file.file_path,
            "language": file.language,
            "summary": file.user_summary or file.summary,
            "generated_summary": file.summary,
            "user_summary": file.user_summary,
        }
        for file in files
    ]
