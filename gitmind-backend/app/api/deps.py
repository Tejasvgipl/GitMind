from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app import models
from app.database import SessionLocal
from app.services.auth_service import session_is_expired

bearer_scheme = HTTPBearer(auto_error=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")

    session = db.query(models.AuthSession).filter(models.AuthSession.token == credentials.credentials).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session token.")

    if session_is_expired(session.expires_at):
        db.delete(session)
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired.")

    user = db.query(models.User).filter(models.User.id == session.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")

    return user


def get_accessible_repo(repo_id: int, user: models.User, db: Session):
    repo = (
        db.query(models.Repo)
        .join(models.UserRepo, models.UserRepo.repo_id == models.Repo.id)
        .filter(models.Repo.id == repo_id, models.UserRepo.user_id == user.id)
        .first()
    )
    if not repo:
        raise HTTPException(status_code=404, detail="Repo not found")
    return repo
