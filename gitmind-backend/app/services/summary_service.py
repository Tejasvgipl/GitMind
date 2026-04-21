import os
import re


def summarize_text(text: str, max_chars: int = 320):
    normalized = " ".join(text.split())
    if not normalized:
        return "No summary available."

    preview = normalized[:max_chars].rstrip(" ,;:")
    if len(normalized) > max_chars:
        preview += "..."
    return preview


def _find_matches(pattern: str, content: str, limit: int = 6):
    matches = []
    for match in re.finditer(pattern, content, re.MULTILINE):
        value = match.group(1).strip()
        if value and value not in matches:
            matches.append(value)
        if len(matches) >= limit:
            break
    return matches


def _summarize_python(content: str):
    classes = _find_matches(r"^\s*class\s+([A-Za-z_][A-Za-z0-9_]*)", content)
    functions = _find_matches(r"^\s*def\s+([A-Za-z_][A-Za-z0-9_]*)", content)
    routers = []
    for method, route in re.findall(r'@\w+\.(get|post|put|delete|patch)\(["\']([^"\']+)["\']', content):
        item = f"{method.upper()} {route}"
        if item not in routers:
            routers.append(item)
        if len(routers) >= 6:
            break

    parts = []
    if classes:
        parts.append(f"Defines classes: {', '.join(classes)}.")
    if functions:
        parts.append(f"Key functions: {', '.join(functions[:8])}.")
    if routers:
        parts.append(f"Exposes routes: {', '.join(routers)}.")
    return " ".join(parts)


def _summarize_javascript(content: str):
    components = _find_matches(r"function\s+([A-Z][A-Za-z0-9_]*)\s*\(", content)
    hooks = []
    for hook in ["useEffect", "useState", "useReducer", "useRef", "useMemo"]:
        if hook in content:
            hooks.append(hook)
    exports = _find_matches(r"export\s+default\s+function\s+([A-Za-z_][A-Za-z0-9_]*)", content)
    routes = re.findall(r'path=["\']([^"\']+)["\']', content)

    parts = []
    names = components or exports
    if names:
        parts.append(f"Main components/modules: {', '.join(names[:6])}.")
    if hooks:
        parts.append(f"Uses React hooks: {', '.join(hooks)}.")
    if routes:
        unique_routes = []
        for route in routes:
            if route not in unique_routes:
                unique_routes.append(route)
        parts.append(f"Defines UI routes such as {', '.join(unique_routes[:6])}.")
    return " ".join(parts)


def _summarize_html(content: str):
    title_match = re.search(r"<title>(.*?)</title>", content, re.IGNORECASE | re.DOTALL)
    headings = re.findall(r"<h[1-3][^>]*>(.*?)</h[1-3]>", content, re.IGNORECASE | re.DOTALL)
    cleaned_headings = [
        re.sub(r"<[^>]+>", "", heading).strip()
        for heading in headings
        if re.sub(r"<[^>]+>", "", heading).strip()
    ]

    parts = []
    if title_match:
        parts.append(f"Page title: {re.sub(r'<[^>]+>', '', title_match.group(1)).strip()}.")
    if cleaned_headings:
        parts.append(f"Visible sections include {', '.join(cleaned_headings[:5])}.")
    return " ".join(parts)


def _summarize_css(content: str):
    selectors = _find_matches(r"^([^{]+)\{", content, limit=8)
    if selectors:
        cleaned = [selector.replace("\n", " ").strip() for selector in selectors]
        return f"Styles selectors such as {', '.join(cleaned[:6])}."
    return ""


def _summarize_json(file_path: str, content: str):
    if os.path.basename(file_path).lower() == "package.json":
        scripts = _find_matches(r'"([A-Za-z0-9:_-]+)"\s*:\s*"[^"]+"', content, limit=10)
        if scripts:
            return f"Package manifest with scripts/dependency keys including {', '.join(scripts[:8])}."
    keys = _find_matches(r'"([A-Za-z0-9:_-]+)"\s*:', content, limit=10)
    if keys:
        return f"Structured configuration/data file with keys including {', '.join(keys[:8])}."
    return ""


def build_precise_file_summary(file_path: str, content: str, language: str):
    stripped_lines = [line.strip() for line in content.splitlines() if line.strip()]
    line_count = len(content.splitlines())
    preview = summarize_text("\n".join(stripped_lines[:12]), max_chars=260)
    extension = os.path.splitext(file_path)[1].lower()

    details = ""
    if language == "Python":
        details = _summarize_python(content)
    elif language in {"JavaScript", "React", "TypeScript", "React TypeScript"}:
        details = _summarize_javascript(content)
    elif language == "HTML":
        details = _summarize_html(content)
    elif language == "CSS":
        details = _summarize_css(content)
    elif extension == ".json":
        details = _summarize_json(file_path, content)

    parts = [
        f"{file_path} is a {language} file with {line_count} lines.",
    ]
    if details:
        parts.append(details)
    parts.append(f"Opening content: {preview}")
    return " ".join(parts)


def summarize_code_file(file_path: str, content: str, language: str):
    return build_precise_file_summary(file_path, content, language)
