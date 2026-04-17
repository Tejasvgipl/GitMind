import shutil
from pathlib import Path
import os

from fastapi import HTTPException
from git import Repo as GitRepo

BASE_DIR = Path(__file__).resolve().parent.parent.parent
REPOS_DIR = BASE_DIR / "repos_storage"


def build_git_env():
    env = os.environ.copy()
    blocked_proxy_values = {
        "http://127.0.0.1:9",
        "https://127.0.0.1:9",
    }

    for key in (
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "http_proxy",
        "https_proxy",
        "ALL_PROXY",
        "all_proxy",
        "GIT_HTTP_PROXY",
        "GIT_HTTPS_PROXY",
    ):
        value = env.get(key, "").strip().lower()
        if value in blocked_proxy_values:
            env[key] = ""

    return env


def clone_repository(github_url: str):
    REPOS_DIR.mkdir(parents=True, exist_ok=True)

    repo_name = github_url.rstrip("/").split("/")[-1].replace(".git", "")
    local_path = REPOS_DIR / repo_name

    if local_path.exists():
        shutil.rmtree(local_path)

    try:
        GitRepo.clone_from(
            github_url,
            str(local_path),
            env=build_git_env(),
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to clone repository: {exc}") from exc

    return repo_name, str(local_path)


def import_local_repository(input_path: str):
    local_path = Path(input_path).expanduser().resolve()
    if not local_path.exists():
        raise HTTPException(status_code=400, detail="Local folder does not exist.")
    if not local_path.is_dir():
        raise HTTPException(status_code=400, detail="Local path must be a directory.")

    repo_name = local_path.name
    return repo_name, str(local_path)
