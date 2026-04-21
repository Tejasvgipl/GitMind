import shutil
from pathlib import Path
import os
import subprocess
import stat
from typing import Optional
from urllib.parse import quote
from uuid import uuid4

from fastapi import HTTPException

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

    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "Never"
    env["GIT_ASKPASS"] = ""
    env["SSH_ASKPASS"] = ""

    return env


def normalize_github_url(github_url: str):
    normalized = github_url.strip()
    if normalized.endswith(".git"):
        normalized = normalized[:-4]
    normalized = normalized.rstrip("/")
    return normalized


def normalize_local_repo_path(input_path: str):
    return str(Path(input_path).expanduser().resolve())


def _remove_readonly(func, path, _exc_info):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def _build_clone_path(repo_name: str):
    base_path = REPOS_DIR / repo_name
    if not base_path.exists():
        return base_path

    suffix = uuid4().hex[:8]
    return REPOS_DIR / f"{repo_name}-{suffix}"


def _normalize_remote_url(remote_url: str):
    return normalize_github_url(remote_url.replace(".git", ""))


def _find_existing_local_clone(normalized_url: str):
    if not REPOS_DIR.exists():
        return None

    for candidate in REPOS_DIR.iterdir():
        git_dir = candidate / ".git"
        if not candidate.is_dir() or not git_dir.exists():
            continue

        try:
            result = subprocess.run(
                ["git", "-C", str(candidate), "remote", "get-url", "origin"],
                capture_output=True,
                text=True,
                check=True,
            )
        except subprocess.CalledProcessError:
            continue

        remote_url = result.stdout.strip()
        if remote_url and _normalize_remote_url(remote_url) == normalized_url:
            return candidate

    return None


def _build_clone_source_url(normalized_url: str, github_token: Optional[str]):
    if not github_token:
        return normalized_url

    token = quote(github_token, safe="")
    return normalized_url.replace("https://github.com/", f"https://x-access-token:{token}@github.com/", 1)


def clone_repository(github_url: str, github_token: Optional[str] = None, allow_local_reuse: bool = True):
    REPOS_DIR.mkdir(parents=True, exist_ok=True)

    normalized_url = normalize_github_url(github_url)
    repo_name = normalized_url.split("/")[-1]
    existing_local_clone = _find_existing_local_clone(normalized_url) if allow_local_reuse else None
    if existing_local_clone:
        return repo_name, str(existing_local_clone)

    local_path = _build_clone_path(repo_name)
    clone_source_url = _build_clone_source_url(normalized_url, github_token)
    clone_command = [
        "git",
        "-c",
        "http.proxy=",
        "-c",
        "https.proxy=",
        "-c",
        "credential.helper=",
        "-c",
        "core.askPass=",
        "-c",
        "credential.interactive=never",
        "clone",
        "--depth",
        "1",
        clone_source_url,
        str(local_path),
    ]

    try:
        subprocess.run(
            clone_command,
            env=build_git_env(),
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as exc:
        if local_path.exists():
            shutil.rmtree(local_path, onerror=_remove_readonly)
        stderr = (exc.stderr or "").strip()
        stdout = (exc.stdout or "").strip()
        failure_output = stderr or stdout or str(exc)

        if (
            "could not read Username for 'https://github.com'" in failure_output
            or "unable to get password from user" in failure_output
        ):
            detail = (
                "Failed to clone repository. GitHub requested authentication for this repository. "
                "Provide a GitHub token for private repositories, import it through the Local Folder flow using "
                "an existing local checkout, or make the repository publicly cloneable."
            )
        else:
            detail = f"Failed to clone repository: {failure_output}"

        raise HTTPException(status_code=400, detail=detail) from exc

    return repo_name, str(local_path)


def import_local_repository(input_path: str):
    local_path = Path(normalize_local_repo_path(input_path))
    if not local_path.exists():
        raise HTTPException(status_code=400, detail="Local folder does not exist.")
    if not local_path.is_dir():
        raise HTTPException(status_code=400, detail="Local path must be a directory.")

    repo_name = local_path.name
    return repo_name, str(local_path)
