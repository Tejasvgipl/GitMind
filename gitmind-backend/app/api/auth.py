import json
import os
from datetime import datetime, timedelta
from typing import Dict, Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app import models, schemas
from app.api.deps import get_current_user, get_db
from app.services.auth_service import generate_session_token, hash_password, verify_password
from app.services.token_service import encrypt_github_token

router = APIRouter(prefix="/auth", tags=["Auth"])

GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_URL = "https://api.github.com/user"


def github_oauth_enabled():
    return bool(os.getenv("GITHUB_OAUTH_CLIENT_ID", "").strip() and os.getenv("GITHUB_OAUTH_CLIENT_SECRET", "").strip())


def get_frontend_base_url():
    return os.getenv("FRONTEND_URL", "http://127.0.0.1:5174").rstrip("/")


def get_github_redirect_uri():
    return os.getenv("GITHUB_OAUTH_REDIRECT_URI", "http://127.0.0.1:8001/auth/github/callback").strip()


def build_frontend_redirect(query_params: Dict[str, str]):
    return f"{get_frontend_base_url()}/app?{urlencode(query_params)}"


def exchange_github_code(code: str):
    payload = urlencode(
        {
            "client_id": os.getenv("GITHUB_OAUTH_CLIENT_ID", "").strip(),
            "client_secret": os.getenv("GITHUB_OAUTH_CLIENT_SECRET", "").strip(),
            "code": code,
            "redirect_uri": get_github_redirect_uri(),
        }
    ).encode("utf-8")
    request = Request(
        GITHUB_TOKEN_URL,
        data=payload,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "GitMind",
        },
        method="POST",
    )

    with urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    access_token = data.get("access_token")
    if not access_token:
        raise HTTPException(status_code=400, detail=data.get("error_description") or "GitHub OAuth exchange failed.")
    return access_token


def fetch_github_user(access_token: str):
    request = Request(
        GITHUB_USER_URL,
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {access_token}",
            "User-Agent": "GitMind",
        },
    )

    with urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    login = data.get("login")
    if not login:
        raise HTTPException(status_code=400, detail="GitHub user profile response did not include a login.")
    return login


def build_auth_response(user: models.User, token: str):
    return {
        "token": token,
        "user": {
            "id": user.id,
            "username": user.username,
            "role": user.role,
            "github_login": user.github_login,
        },
    }


@router.post("/register", response_model=schemas.AuthResponse)
def register(payload: schemas.AuthRegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.username == payload.username).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists.")

    user = models.User(username=payload.username, password_hash=hash_password(payload.password), role="user")
    db.add(user)
    db.commit()
    db.refresh(user)

    session = models.AuthSession(user_id=user.id, token=generate_session_token())
    db.add(session)
    db.commit()
    db.refresh(session)

    return build_auth_response(user, session.token)


@router.post("/login", response_model=schemas.AuthResponse)
def login(payload: schemas.AuthLoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == payload.username.strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password.")

    session = models.AuthSession(user_id=user.id, token=generate_session_token())
    db.add(session)
    db.commit()
    db.refresh(session)
    return build_auth_response(user, session.token)


@router.get("/me", response_model=schemas.UserResponse)
def get_me(current_user: models.User = Depends(get_current_user)):
    return current_user


@router.get("/github/status", response_model=schemas.GitHubConnectionResponse)
def github_status(current_user: models.User = Depends(get_current_user)):
    return {
        "connected": bool(current_user.github_access_token),
        "github_login": current_user.github_login,
    }


@router.post("/github/start", response_model=schemas.GitHubAuthUrlResponse)
def start_github_oauth(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not github_oauth_enabled():
        raise HTTPException(
            status_code=400,
            detail="GitHub OAuth is not configured. Set GITHUB_OAUTH_CLIENT_ID and GITHUB_OAUTH_CLIENT_SECRET.",
        )

    db.query(models.GitHubOAuthState).filter(models.GitHubOAuthState.user_id == current_user.id).delete()
    state = generate_session_token()
    oauth_state = models.GitHubOAuthState(
        user_id=current_user.id,
        state=state,
        expires_at=datetime.utcnow() + timedelta(minutes=10),
    )
    db.add(oauth_state)
    db.commit()

    params = {
        "client_id": os.getenv("GITHUB_OAUTH_CLIENT_ID", "").strip(),
        "redirect_uri": get_github_redirect_uri(),
        "scope": "repo read:user",
        "state": state,
    }
    return {"authorization_url": f"{GITHUB_AUTHORIZE_URL}?{urlencode(params)}"}


@router.get("/github/callback")
def github_callback(
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
    db: Session = Depends(get_db),
):
    if error:
        return RedirectResponse(build_frontend_redirect({"github": "error", "message": error}), status_code=302)

    if not code or not state:
        return RedirectResponse(
            build_frontend_redirect({"github": "error", "message": "Missing GitHub OAuth callback parameters."}),
            status_code=302,
        )

    oauth_state = db.query(models.GitHubOAuthState).filter(models.GitHubOAuthState.state == state).first()
    if not oauth_state:
        return RedirectResponse(build_frontend_redirect({"github": "error", "message": "Invalid OAuth state."}), status_code=302)

    if oauth_state.expires_at <= datetime.utcnow():
        db.delete(oauth_state)
        db.commit()
        return RedirectResponse(build_frontend_redirect({"github": "error", "message": "OAuth session expired."}), status_code=302)

    user = db.query(models.User).filter(models.User.id == oauth_state.user_id).first()
    if not user:
        db.delete(oauth_state)
        db.commit()
        return RedirectResponse(build_frontend_redirect({"github": "error", "message": "User not found."}), status_code=302)

    try:
        access_token = exchange_github_code(code)
        github_login = fetch_github_user(access_token)
    except HTTPException as exc:
        db.delete(oauth_state)
        db.commit()
        return RedirectResponse(build_frontend_redirect({"github": "error", "message": exc.detail}), status_code=302)
    except Exception:
        db.delete(oauth_state)
        db.commit()
        return RedirectResponse(
            build_frontend_redirect({"github": "error", "message": "GitHub OAuth callback failed."}),
            status_code=302,
        )

    user.github_access_token = encrypt_github_token(access_token)
    user.github_login = github_login
    db.delete(oauth_state)
    db.commit()

    return RedirectResponse(build_frontend_redirect({"github": "connected"}), status_code=302)


@router.post("/github/disconnect", response_model=schemas.GitHubConnectionResponse)
def disconnect_github(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    current_user.github_access_token = None
    current_user.github_login = None
    db.query(models.GitHubOAuthState).filter(models.GitHubOAuthState.user_id == current_user.id).delete()
    db.commit()
    db.refresh(current_user)
    return {"connected": False, "github_login": None}


@router.post("/logout")
def logout(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(models.AuthSession).filter(models.AuthSession.user_id == current_user.id).delete()
    db.commit()
    return {"message": "Logged out"}
