from typing import Optional

from pydantic import BaseModel, field_validator


class AuthRegisterRequest(BaseModel):
    username: str
    password: str

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str):
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Username must be at least 3 characters.")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str):
        if len(value.strip()) < 4:
            raise ValueError("Password must be at least 4 characters.")
        return value


class AuthLoginRequest(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    github_login: Optional[str] = None

    class Config:
        from_attributes = True


class AuthResponse(BaseModel):
    token: str
    user: UserResponse


class GitHubAuthUrlResponse(BaseModel):
    authorization_url: str


class GitHubConnectionResponse(BaseModel):
    connected: bool
    github_login: Optional[str] = None


class RepoCreate(BaseModel):
    github_url: str
    github_token: Optional[str] = None

    @field_validator("github_url")
    @classmethod
    def validate_github_url(cls, value: str):
        cleaned = value.strip()
        if not cleaned.startswith(("https://github.com/", "http://github.com/")):
            raise ValueError("Only GitHub repository URLs are supported.")
        return cleaned

    @field_validator("github_token")
    @classmethod
    def validate_github_token(cls, value: Optional[str]):
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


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
    already_indexed: bool = False

    class Config:
        from_attributes = True


class CodeFileResponse(BaseModel):
    id: int
    file_path: str
    language: Optional[str]
    summary: Optional[str]
    generated_summary: Optional[str] = None
    user_summary: Optional[str] = None

    class Config:
        from_attributes = True


class RepoDocsResponse(BaseModel):
    file_path: str
    summary: Optional[str]


class RepoReadmeSectionResponse(BaseModel):
    heading: str
    summary: str


class RepoNamedItemResponse(BaseModel):
    name: str
    detail: str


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
    readme_sections: list[RepoReadmeSectionResponse]
    environment_files: list[str]
    config_files: list[str]
    api_endpoints: list[str]
    frontend_routes: list[str]
    deployment_notes: list[str]
    operational_notes: list[str]
    data_stores: list[str]
    key_modules: list[RepoNamedItemResponse]
    generated_overview: str
    generated_repo_title: str
    generated_purpose: str
    generated_architecture_summary: str
    user_overview: Optional[str] = None
    user_repo_title: Optional[str] = None
    user_purpose: Optional[str] = None
    user_architecture_summary: Optional[str] = None


class RepoFileSummaryUpdate(BaseModel):
    id: int
    summary: str


class RepoAnalysisUpdateRequest(BaseModel):
    repo_title: str
    overview: str
    purpose: str
    architecture_summary: str
    file_summaries: list[RepoFileSummaryUpdate] = []
