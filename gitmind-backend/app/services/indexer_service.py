import os

from app.services.summary_service import summarize_code_file
from app.utils.file_utils import is_ignored_path, is_supported_text_file, read_text_file

EXTENSION_LANGUAGE_MAP = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "React",
    ".ts": "TypeScript",
    ".tsx": "React TypeScript",
    ".java": "Java",
    ".go": "Go",
    ".html": "HTML",
    ".css": "CSS",
}

def detect_language(file_name: str):
    _, ext = os.path.splitext(file_name)
    return EXTENSION_LANGUAGE_MAP.get(ext, "Unknown")

def summarize_file(file_path: str):
    file_name = os.path.basename(file_path)
    return f"This file is named {file_name}. It is part of the project codebase and should be reviewed for its functions, classes, or UI logic."

def scan_repo(local_path: str):
    indexed_files = []

    for root, _, files in os.walk(local_path):
        if is_ignored_path(root):
            continue

        for file in files:
            full_path = os.path.join(root, file)
            relative_path = os.path.relpath(full_path, local_path)

            # Skip unsupported or likely-binary files to keep indexing quick and readable.
            if not is_supported_text_file(relative_path):
                continue

            language = detect_language(file)
            try:
                content = read_text_file(full_path)
                summary = summarize_code_file(relative_path, content, language)
            except OSError:
                summary = summarize_file(relative_path)

            indexed_files.append({
                "file_path": relative_path,
                "language": language,
                "summary": summary
            })

    return indexed_files
