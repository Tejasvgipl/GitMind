from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Repo(Base):
    __tablename__ = "repos"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    github_url = Column(String, unique=True, index=True)
    local_path = Column(String)
    status = Column(String, default="pending")

    files = relationship("CodeFile", back_populates="repo", cascade="all, delete")

class CodeFile(Base):
    __tablename__ = "code_files"

    id = Column(Integer, primary_key=True, index=True)
    repo_id = Column(Integer, ForeignKey("repos.id"))
    file_path = Column(String, index=True)
    language = Column(String)
    summary = Column(Text)

    repo = relationship("Repo", back_populates="files")
