from typing import Optional

from pydantic import BaseModel, field_validator


class RepoCreate(BaseModel):
    github_url: str

    @field_validator("github_url")
    @classmethod
    def validate_github_url(cls, value: str):
        cleaned = value.strip()
        if not cleaned.startswith(("https://github.com/", "http://github.com/")):
            raise ValueError("Only GitHub repository URLs are supported.")
        return cleaned


class LocalRepoCreate(BaseModel):
    local_path: str

    @field_validator("local_path")
    @classmethod
    def validate_local_path(cls, value: str):
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Local path is required.")
        return cleaned


class RepoResponse(BaseModel):
    id: int
    name: str
    github_url: str
    local_path: str
    status: str
    source_type: str
    source_value: str

    class Config:
        from_attributes = True


class CodeFileResponse(BaseModel):
    id: int
    file_path: str
    language: Optional[str]
    summary: Optional[str]

    class Config:
        from_attributes = True


class RepoDocsResponse(BaseModel):
    file_path: str
    summary: Optional[str]


class RepoScriptResponse(BaseModel):
    name: str
    command: str


class RepoAnalysisResponse(BaseModel):
    overview: str
    repo_title: str
    purpose: str
    architecture_summary: str
    project_type: str
    file_count: int
    primary_languages: list[str]
    dependencies: list[str]
    dev_dependencies: list[str]
    tools: list[str]
    entry_points: list[str]
    install_commands: list[str]
    run_commands: list[str]
    scripts: list[RepoScriptResponse]
    documentation_commands: list[str]
    documentation_files: list[RepoDocsResponse]
