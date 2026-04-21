from datetime import datetime, timedelta

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


def default_session_expiry():
    return datetime.utcnow() + timedelta(days=30)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False, default="user")
    github_login = Column(String, nullable=True)
    github_access_token = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    sessions = relationship("AuthSession", back_populates="user", cascade="all, delete-orphan")
    repo_links = relationship("UserRepo", back_populates="user", cascade="all, delete-orphan")
    github_oauth_states = relationship("GitHubOAuthState", back_populates="user", cascade="all, delete-orphan")


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    token = Column(String, unique=True, nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False, default=default_session_expiry)

    user = relationship("User", back_populates="sessions")


class Repo(Base):
    __tablename__ = "repos"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    github_url = Column(String, unique=True, index=True)
    local_path = Column(String)
    status = Column(String, default="pending")
    is_private = Column(Integer, nullable=False, default=0)
    owner_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    user_repo_title = Column(Text, nullable=True)
    user_overview = Column(Text, nullable=True)
    user_purpose = Column(Text, nullable=True)
    user_architecture_summary = Column(Text, nullable=True)

    files = relationship("CodeFile", back_populates="repo", cascade="all, delete")
    user_links = relationship("UserRepo", back_populates="repo", cascade="all, delete-orphan")


class UserRepo(Base):
    __tablename__ = "user_repos"
    __table_args__ = (UniqueConstraint("user_id", "repo_id", name="uq_user_repo"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    repo_id = Column(Integer, ForeignKey("repos.id"), nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    last_viewed_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    user = relationship("User", back_populates="repo_links")
    repo = relationship("Repo", back_populates="user_links")


class CodeFile(Base):
    __tablename__ = "code_files"

    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repos.id"))
    file_path = Column(String, index=True)
    language = Column(String)
    summary = Column(Text)
    user_summary = Column(Text, nullable=True)

    repo = relationship("Repo", back_populates="files")


class GitHubOAuthState(Base):
    __tablename__ = "github_oauth_states"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    state = Column(String, unique=True, nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)

    user = relationship("User", back_populates="github_oauth_states")
