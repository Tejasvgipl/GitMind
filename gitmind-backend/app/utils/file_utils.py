import os

TEXT_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".go",
    ".html",
    ".css",
    ".json",
    ".md",
    ".txt",
    ".yml",
    ".yaml",
}


def is_ignored_path(path: str):
    ignored_parts = {".git", "node_modules", "__pycache__", "dist", "build"}
    path_parts = set(path.split(os.sep))
    return bool(ignored_parts.intersection(path_parts))


def is_supported_text_file(path: str):
    _, ext = os.path.splitext(path)
    return ext.lower() in TEXT_EXTENSIONS


def read_text_file(path: str, max_chars: int = 4000):
    with open(path, "r", encoding="utf-8", errors="ignore") as file_obj:
        return file_obj.read(max_chars)
