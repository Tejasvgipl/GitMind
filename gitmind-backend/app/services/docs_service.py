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

ENV_FILE_NAMES = {".env", ".env.local", ".env.development", ".env.production", ".env.example"}
CONFIG_PATTERNS = (
    "dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "package.json",
    "package-lock.json",
    "vite.config.js",
    "vite.config.ts",
    "tsconfig.json",
    "requirements.txt",
    "pyproject.toml",
    "nginx.conf",
    "vercel.json",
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
    title = ""
    purpose = ""
    lines = [line.strip() for line in cleaned.split("\n") if line.strip()]

    for line in lines:
        if line.startswith("#"):
            title = re.sub(r"^#{1,6}\s*", "", line).strip()
            break

    paragraphs = [part.strip() for part in cleaned.split("\n\n") if part.strip()]

    for paragraph in paragraphs:
        normalized = re.sub(r"^#{1,6}\s*.*$", "", paragraph, flags=re.MULTILINE).strip()
        if not purpose and normalized:
            purpose = summarize_text(normalized, max_chars=420)
            break
        if not purpose and not paragraph.startswith("#"):
            purpose = summarize_text(paragraph)
            break

    return title, purpose


def extract_readme_section_summaries(content: str):
    cleaned = content.replace("\r\n", "\n")
    lines = cleaned.split("\n")
    sections = []
    current_heading = "Introduction"
    current_lines = []

    def flush_section():
        text = "\n".join(current_lines).strip()
        if not text:
            return
        sections.append({"heading": current_heading, "summary": summarize_text(text, max_chars=420)})

    for raw_line in lines:
        line = raw_line.strip()
        if re.match(r"^#{1,6}\s+", line):
            flush_section()
            current_heading = re.sub(r"^#{1,6}\s+", "", line).strip() or "Section"
            current_lines = []
            continue
        current_lines.append(raw_line)

    flush_section()

    deduped = []
    seen = set()
    for section in sections:
        key = (section["heading"], section["summary"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(section)
    return deduped[:12]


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


def detect_api_endpoints(relative_path: str, content: str):
    endpoints = []
    if relative_path.endswith(".py"):
        for method, route in re.findall(r'@\w+\.(get|post|put|delete|patch)\(["\']([^"\']+)["\']', content):
            value = f"{method.upper()} {route}"
            if value not in endpoints:
                endpoints.append(value)
    return endpoints[:12]


def detect_frontend_routes(relative_path: str, content: str):
    if not relative_path.endswith((".js", ".jsx", ".ts", ".tsx")):
        return []

    routes = []
    for route in re.findall(r'path=["\']([^"\']+)["\']', content):
        if route not in routes:
            routes.append(route)
    return routes[:12]


def detect_key_module_detail(relative_path: str, content: str, language: str):
    interesting = []
    if language == "Python":
        funcs = re.findall(r"^\s*def\s+([A-Za-z_][A-Za-z0-9_]*)", content, re.MULTILINE)
        classes = re.findall(r"^\s*class\s+([A-Za-z_][A-Za-z0-9_]*)", content, re.MULTILINE)
        if classes:
            interesting.append(f"classes: {', '.join(classes[:4])}")
        if funcs:
            interesting.append(f"functions: {', '.join(funcs[:5])}")
    elif language in {"React", "JavaScript", "TypeScript", "React TypeScript"}:
        comps = re.findall(r"function\s+([A-Z][A-Za-z0-9_]*)\s*\(", content)
        exports = re.findall(r"export\s+default\s+function\s+([A-Za-z_][A-Za-z0-9_]*)", content)
        names = comps or exports
        if names:
            interesting.append(f"components/modules: {', '.join(names[:5])}")
    elif language == "HTML":
        title_match = re.search(r"<title>(.*?)</title>", content, re.IGNORECASE | re.DOTALL)
        if title_match:
            interesting.append(f"title: {re.sub(r'<[^>]+>', '', title_match.group(1)).strip()}")

    if not interesting:
        return None
    return {"name": relative_path, "detail": "; ".join(interesting)}


def build_architecture_summary(project_type, entry_points, tools, language_counter, api_endpoints, frontend_routes, data_stores):
    top_languages = [name for name, _ in language_counter.most_common(3)]
    parts = []

    if project_type == "frontend":
        parts.append("This repository is primarily a client-side application focused on UI delivery and browser execution.")
    elif project_type == "backend":
        parts.append("This repository is primarily a server-side application focused on APIs, services, or backend processing.")
    elif project_type == "full-stack":
        parts.append("This repository combines frontend and backend responsibilities in one codebase.")
    else:
        parts.append("This repository appears to be a general-purpose application or library.")

    if top_languages:
        parts.append(f"Main implementation languages: {', '.join(top_languages)}.")
    if entry_points:
        parts.append(f"Likely entry points: {', '.join(entry_points[:6])}.")
    if tools:
        parts.append(f"Detected tooling: {', '.join(tools[:8])}.")
    if api_endpoints:
        parts.append(f"API surface includes {', '.join(api_endpoints[:6])}.")
    if frontend_routes:
        parts.append(f"UI routes include {', '.join(frontend_routes[:6])}.")
    if data_stores:
        parts.append(f"Persistence or storage signals: {', '.join(data_stores[:4])}.")

    return " ".join(parts)


def build_overview(repo_name, project_type, language_counter, file_count, docs, api_endpoints, frontend_routes):
    top_languages = [name for name, _ in language_counter.most_common(3)]
    language_text = ", ".join(top_languages) if top_languages else "mixed technologies"
    docs_text = "Documentation files were detected." if docs else "No dedicated documentation files were detected."
    route_text = []
    if api_endpoints:
        route_text.append(f"{len(api_endpoints)} API endpoints were detected")
    if frontend_routes:
        route_text.append(f"{len(frontend_routes)} client routes were detected")
    route_summary = f" {'; '.join(route_text)}." if route_text else ""
    return (
        f"{repo_name} looks like a {project_type} project. "
        f"It contains {file_count} supported text files and is primarily built with {language_text}. "
        f"{docs_text}{route_summary}"
    )


def build_deployment_notes(project_type, tools, environment_files, config_files, install_commands, run_commands, dependencies):
    notes = []
    if environment_files:
        notes.append(f"Review environment files before deployment: {', '.join(environment_files[:6])}.")
    else:
        notes.append("No explicit environment file was detected, so runtime configuration may be hardcoded or documented elsewhere.")
    if "Docker Compose" in tools:
        notes.append("Docker Compose is available and is the most explicit full-environment startup path in this repository.")
    elif "Docker" in tools:
        notes.append("A Dockerfile is present, which suggests container deployment is supported.")
    if install_commands:
        notes.append(f"Install flow detected: {', '.join(install_commands[:4])}.")
    if run_commands:
        notes.append(f"Run flow detected: {', '.join(run_commands[:4])}.")
    if config_files:
        notes.append(f"Important config files include {', '.join(config_files[:8])}.")
    if any(dep in {"fastapi", "sqlalchemy"} for dep in dependencies):
        notes.append("Backend dependencies indicate Python API service startup and database initialization should be validated during server setup.")
    if project_type == "frontend":
        notes.append("For production hosting, verify the frontend base API URL and any build-time environment variables before deployment.")
    return notes[:8]


def build_operational_notes(api_endpoints, frontend_routes, entry_points, data_stores, readme_sections):
    notes = []
    if api_endpoints:
        notes.append(f"Operators should validate the live behavior of these API endpoints first: {', '.join(api_endpoints[:6])}.")
    if frontend_routes:
        notes.append(f"Primary user navigation paths include {', '.join(frontend_routes[:6])}.")
    if entry_points:
        notes.append(f"Startup-sensitive files include {', '.join(entry_points[:6])}.")
    if data_stores:
        notes.append(f"Check storage persistence and write permissions for {', '.join(data_stores[:4])}.")
    if readme_sections:
        section_names = [section["heading"] for section in readme_sections[:5]]
        notes.append(f"README sections worth reviewing before deployment: {', '.join(section_names)}.")
    return notes[:8]


def analyze_repository(local_path: str):
    repo_name = os.path.basename(local_path.rstrip("\\/")) or "Repository"
    language_counter = Counter()
    tools = set()
    dependencies = []
    dev_dependencies = []
    docs = []
    entry_points = []
    environment_files = []
    config_files = []
    api_endpoints = []
    frontend_routes = []
    data_stores = []
    key_modules = []
    file_count = 0
    scripts = {}
    readme_content = ""
    readme_title = ""
    purpose = ""
    readme_sections = []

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

            try:
                content = read_text_file(full_path, max_chars=20000) if is_supported_text_file(relative_path) else ""
            except OSError:
                content = ""

            if is_supported_text_file(relative_path):
                file_count += 1
                language = detect_language(file_name)
                if language:
                    language_counter[language] += 1
                    module_detail = detect_key_module_detail(relative_path, content, language)
                    if module_detail and module_detail not in key_modules:
                        key_modules.append(module_detail)

            if lowered_name in ENV_FILE_NAMES or lowered_name.startswith(".env."):
                environment_files.append(relative_path)

            if lowered_name in CONFIG_PATTERNS:
                config_files.append(relative_path)

            if lowered_name.endswith((".db", ".sqlite", ".sqlite3")) and relative_path not in data_stores:
                data_stores.append(relative_path)
            if lowered_name in {"gitmind.db", "db.sqlite3"} and relative_path not in data_stores:
                data_stores.append(relative_path)
            if "repos_storage" in relative_path and "repos_storage directory" not in data_stores:
                data_stores.append("repos_storage directory")

            if relative_path in ENTRY_POINT_CANDIDATES and relative_path not in entry_points:
                entry_points.append(relative_path)

            if content:
                for endpoint in detect_api_endpoints(relative_path, content):
                    if endpoint not in api_endpoints:
                        api_endpoints.append(endpoint)
                for route in detect_frontend_routes(relative_path, content):
                    if route not in frontend_routes:
                        frontend_routes.append(route)

            if lowered_name in DOC_FILENAMES or root_name in DOC_DIRECTORIES:
                summary = summarize_doc_file(full_path)
                docs.append({"file_path": relative_path, "summary": summary})
                if lowered_name == "readme.md" and not readme_content:
                    readme_content = content
                    readme_title, purpose = extract_readme_sections(readme_content)
                    readme_sections = extract_readme_section_summaries(readme_content)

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
    purpose_text = purpose or build_overview(
        repo_name,
        project_type,
        language_counter,
        file_count,
        docs,
        api_endpoints,
        frontend_routes,
    )
    architecture_summary = build_architecture_summary(
        project_type,
        sorted_entry_points,
        sorted_tools,
        language_counter,
        api_endpoints,
        frontend_routes,
        data_stores,
    )
    overview = build_overview(
        repo_name,
        project_type,
        language_counter,
        file_count,
        docs,
        api_endpoints,
        frontend_routes,
    )
    deployment_notes = build_deployment_notes(
        project_type,
        sorted_tools,
        sorted(environment_files),
        sorted(config_files),
        install_commands,
        run_commands,
        deduped_dependencies,
    )
    operational_notes = build_operational_notes(
        api_endpoints,
        frontend_routes,
        sorted_entry_points,
        data_stores,
        readme_sections,
    )

    return {
        "overview": overview,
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
        "readme_sections": readme_sections,
        "environment_files": sorted(environment_files)[:10],
        "config_files": sorted(config_files)[:12],
        "api_endpoints": api_endpoints[:12],
        "frontend_routes": frontend_routes[:12],
        "deployment_notes": deployment_notes,
        "operational_notes": operational_notes,
        "data_stores": data_stores[:10],
        "key_modules": key_modules[:12],
    }
