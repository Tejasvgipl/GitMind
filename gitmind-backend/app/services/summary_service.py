def summarize_text(text: str):
    normalized = " ".join(text.split())
    if not normalized:
        return "No summary available."

    preview = normalized[:220].rstrip(" ,;:")
    if len(normalized) > 220:
        preview += "..."
    return preview


def summarize_code_file(file_path: str, content: str, language: str):
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    line_count = len(content.splitlines())
    preview = summarize_text("\n".join(lines[:6]))

    return (
        f"{file_path} is a {language} file with about {line_count} lines. "
        f"Opening section: {preview}"
    )
