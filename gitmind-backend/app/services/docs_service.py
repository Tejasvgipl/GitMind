import json
import os
import re
from collections import Counter

from app.services.summary_service import summarize_text
from app.utils.file_utils import is_ignored_path, is_supported_text_file, read_text_file


DOC_FILENAMES = {"readme.md", "contributing.md", "architecture.md", "docs.md"}
DOC_DIRECTORIES = {"docs"}

LANGUAGE_HINTS = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "React",
    ".ts": "TypeScript",
    ".tsx": "React TypeScript",
    ".html": "HTML",
    ".css": "CSS",
    ".java": "Java",
    ".go": "Go",
}

TOOL_FILE_MAP = {
    "package.json": "npm",
    "package-lock.json": "npm lockfile",
    "vite.config.js": "Vite",
    "vite.config.ts": "Vite",
    "requirements.txt": "pip",
    "pyproject.toml": "Python packaging",
    "dockerfile": "Docker",
    "docker-compose.yml": "Docker Compose",
    "docker-compose.yaml": "Docker Compose",
    ".github/workflows": "GitHub Actions",
    "tailwind.config.js": "Tailwind CSS",
    "tsconfig.json": "TypeScript",
}

ENTRY_POINT_CANDIDATES = (
    "index.html",
    "src/main.jsx",
    "src/main.tsx",
    "src/index.js",
    "src/index.tsx",
    "main.py",
    "app/main.py",
    "run.py",
    "manage.py",
    "server.js",
)


def detect_language(file_name: str):
    _, ext = os.path.splitext(file_name)
    return LANGUAGE_HINTS.get(ext.lower())


def summarize_doc_file(full_path: str):
    try:
        content = read_text_file(full_path, max_chars=6000)
        return summarize_text(content)
    except OSError:
        return "Documentation file found, but it could not be read."


def parse_package_json(full_path: str):
    try:
        raw = read_text_file(full_path, max_chars=20000)
        payload = json.loads(raw)
    except (OSError, json.JSONDecodeError):
        return [], [], {}

    dependencies = sorted((payload.get("dependencies") or {}).keys())
    dev_dependencies = sorted((payload.get("devDependencies") or {}).keys())
    scripts = payload.get("scripts") or {}
    return dependencies, dev_dependencies, scripts


def parse_requirements(full_path: str):
    try:
        raw = read_text_file(full_path, max_chars=12000)
    except OSError:
        return []

    items = []
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        dep = stripped.split("==")[0].split(">=")[0].split("<=")[0].strip()
        if dep:
            items.append(dep)
    return items


def infer_project_type(tools, language_counter, entry_points):
    tool_set = set(tools)
    top_languages = {language for language, _ in language_counter.most_common(3)}

    has_frontend = bool({"React", "JavaScript", "TypeScript", "HTML", "CSS"} & top_languages) or "Vite" in tool_set
    has_backend = bool({"Python", "Java", "Go"} & top_languages) or "pip" in tool_set or "Python packaging" in tool_set

    if has_frontend and has_backend:
        return "full-stack"
    if has_frontend:
        return "frontend"
    if has_backend:
        return "backend"
    if entry_points:
        return "application"
    return "codebase"


def extract_readme_sections(content: str):
    cleaned = content.replace("\r\n", "\n")
    paragraphs = [part.strip() for part in cleaned.split("\n\n") if part.strip()]
    title = ""
    purpose = ""

    for paragraph in paragraphs:
        if paragraph.startswith("#") and not title:
            title = paragraph.lstrip("#").strip()
            continue
        if not purpose and not paragraph.startswith("#"):
            purpose = summarize_text(paragraph)
            break

    return title, purpose


def extract_commands(content: str):
    commands = []
    in_code_block = False

    for raw_line in content.replace("\r\n", "\n").split("\n"):
        line = raw_line.strip()
        if line.startswith("```"):
            in_code_block = not in_code_block
            continue
        if not line:
            continue

        looks_like_command = (
            in_code_block
            or line.startswith(("./", "npm ", "yarn ", "pnpm ", "pip ", "pip3 ", "python ", "python3 ", "uvicorn ", "docker ", "docker-compose ", "curl ", "git ", "powershell ", "bash ", "chmod ", "systemctl ", "tail ", "nano ", "iex "))
            or "&&" in line
        )

        if looks_like_command and line not in commands:
            commands.append(line)

    return commands[:20]


def infer_install_commands(project_type, tools, scripts, entry_points, dependencies):
    commands = []
    tool_set = set(tools)

    if "npm" in tool_set:
        commands.append("npm install")
    if "pip" in tool_set or any(dep in {"fastapi", "flask", "django"} for dep in dependencies):
        commands.append("pip install -r requirements.txt")
    if "Docker" in tool_set and "Docker Compose" in tool_set:
        commands.append("docker-compose up --build")
    elif "Docker" in tool_set:
        commands.append("docker build -t <image-name> .")

    if not commands and project_type in {"frontend", "full-stack"}:
        commands.append("npm install")

    return commands[:8]


def infer_run_commands(project_type, tools, scripts, entry_points):
    commands = []
    tool_set = set(tools)

    if "dev" in scripts:
        commands.append(f"npm run dev  # {scripts['dev']}")
    if "start" in scripts:
        commands.append(f"npm start  # {scripts['start']}")
    if "build" in scripts:
        commands.append(f"npm run build  # {scripts['build']}")

    if "app/main.py" in entry_points:
        commands.append("uvicorn app.main:app --reload")
    if "run.py" in entry_points:
        commands.append("python run.py")
    if "main.py" in entry_points and "app/main.py" not in entry_points:
        commands.append("python main.py")
    if "index.html" in entry_points and "npm" not in tool_set:
        commands.append("Open index.html in a browser")

    deduped = []
    for command in commands:
        if command not in deduped:
            deduped.append(command)
    return deduped[:10]


def build_architecture_summary(project_type, entry_points, tools, language_counter):
    top_languages = [name for name, _ in language_counter.most_common(3)]
    parts = []

    if project_type == "frontend":
        parts.append("This repository appears to be a client-side application focused on UI delivery.")
    elif project_type == "backend":
        parts.append("This repository appears to be a server-side application focused on APIs or backend processing.")
    elif project_type == "full-stack":
        parts.append("This repository appears to combine frontend and backend responsibilities in one codebase.")
    else:
        parts.append("This repository appears to be a general-purpose codebase.")

    if top_languages:
        parts.append(f"The main implementation languages are {', '.join(top_languages)}.")
    if entry_points:
        parts.append(f"Likely starting points include {', '.join(entry_points[:5])}.")
    if tools:
        parts.append(f"Detected tooling includes {', '.join(tools[:6])}.")

    return " ".join(parts)


def build_overview(repo_name, project_type, language_counter, file_count, docs):
    top_languages = [name for name, _ in language_counter.most_common(3)]
    language_text = ", ".join(top_languages) if top_languages else "mixed technologies"
    docs_text = "Documentation files were detected." if docs else "No dedicated documentation files were detected."
    return (
        f"{repo_name} looks like a {project_type} project. "
        f"It contains {file_count} text source files and is primarily built with {language_text}. "
        f"{docs_text}"
    )


def analyze_repository(local_path: str):
    repo_name = os.path.basename(local_path.rstrip("\\/")) or "Repository"
    language_counter = Counter()
    tools = set()
    dependencies = []
    dev_dependencies = []
    docs = []
    entry_points = []
    file_count = 0
    scripts = {}
    readme_content = ""
    readme_title = ""
    purpose = ""

    for root, _, files in os.walk(local_path):
        if is_ignored_path(root):
            continue

        root_name = os.path.basename(root).lower()
        relative_root = os.path.relpath(root, local_path)
        if relative_root == ".":
            relative_root = ""

        if relative_root.lower().replace("\\", "/") == ".github/workflows":
            tools.add("GitHub Actions")

        for file_name in files:
            full_path = os.path.join(root, file_name)
            relative_path = os.path.relpath(full_path, local_path).replace("\\", "/")
            lowered_name = file_name.lower()

            if is_supported_text_file(relative_path):
                file_count += 1
                language = detect_language(file_name)
                if language:
                    language_counter[language] += 1

            if relative_path in ENTRY_POINT_CANDIDATES and relative_path not in entry_points:
                entry_points.append(relative_path)

            if lowered_name in DOC_FILENAMES or root_name in DOC_DIRECTORIES:
                summary = summarize_doc_file(full_path)
                docs.append(
                    {
                        "file_path": relative_path,
                        "summary": summary,
                    }
                )
                if lowered_name == "readme.md" and not readme_content:
                    try:
                        readme_content = read_text_file(full_path, max_chars=20000)
                        readme_title, purpose = extract_readme_sections(readme_content)
                    except OSError:
                        pass

            tool = TOOL_FILE_MAP.get(lowered_name)
            if tool:
                tools.add(tool)

            if relative_path == "package.json":
                pkg_dependencies, pkg_dev_dependencies, pkg_scripts = parse_package_json(full_path)
                dependencies.extend(pkg_dependencies)
                dev_dependencies.extend(pkg_dev_dependencies)
                scripts.update(pkg_scripts)

            if lowered_name == "requirements.txt":
                dependencies.extend(parse_requirements(full_path))

    deduped_dependencies = sorted(dict.fromkeys(dependencies))
    deduped_dev_dependencies = sorted(dict.fromkeys(dev_dependencies))
    sorted_tools = sorted(tools)
    sorted_entry_points = sorted(entry_points)
    project_type = infer_project_type(sorted_tools, language_counter, sorted_entry_points)
    extracted_commands = extract_commands(readme_content) if readme_content else []
    install_commands = infer_install_commands(project_type, sorted_tools, scripts, sorted_entry_points, deduped_dependencies)
    run_commands = infer_run_commands(project_type, sorted_tools, scripts, sorted_entry_points)
    purpose_text = purpose or build_overview(repo_name, project_type, language_counter, file_count, docs)
    architecture_summary = build_architecture_summary(project_type, sorted_entry_points, sorted_tools, language_counter)

    return {
        "overview": build_overview(repo_name, project_type, language_counter, file_count, docs),
        "repo_title": readme_title or repo_name,
        "purpose": purpose_text,
        "architecture_summary": architecture_summary,
        "project_type": project_type,
        "file_count": file_count,
        "primary_languages": [name for name, _ in language_counter.most_common(5)],
        "dependencies": deduped_dependencies[:20],
        "dev_dependencies": deduped_dev_dependencies[:20],
        "tools": sorted_tools,
        "entry_points": sorted_entry_points[:10],
        "install_commands": install_commands,
        "run_commands": run_commands,
        "scripts": [{"name": key, "command": value} for key, value in sorted(scripts.items())[:12]],
        "documentation_commands": extracted_commands,
        "documentation_files": docs,
    }
