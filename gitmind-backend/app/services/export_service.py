import io
import json
import textwrap
import zipfile
from datetime import datetime, timezone
from xml.sax.saxutils import escape


def build_human_readable_payload(repo, analysis, files):
    repo_info = {
        "id": repo.id,
        "name": repo.name,
        "source": repo.github_url,
        "local_path": repo.local_path,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    }

    documentation = {
        "title": analysis["repo_title"],
        "overview": analysis["overview"],
        "purpose": analysis["purpose"],
        "architecture_summary": analysis["architecture_summary"],
        "project_type": analysis["project_type"],
        "file_count": analysis["file_count"],
        "primary_languages": analysis["primary_languages"],
        "tools": analysis["tools"],
        "entry_points": analysis["entry_points"],
        "environment_files": analysis.get("environment_files", []),
        "config_files": analysis.get("config_files", []),
        "api_endpoints": analysis.get("api_endpoints", []),
        "frontend_routes": analysis.get("frontend_routes", []),
        "deployment_notes": analysis.get("deployment_notes", []),
        "operational_notes": analysis.get("operational_notes", []),
        "data_stores": analysis.get("data_stores", []),
        "key_modules": analysis.get("key_modules", []),
    }

    setup = {
        "install_commands": analysis["install_commands"],
        "run_commands": analysis["run_commands"],
        "scripts": analysis["scripts"],
        "documentation_commands": analysis["documentation_commands"],
    }

    readme = {
        "sections": analysis.get("readme_sections", []),
        "documentation_files": analysis["documentation_files"],
    }

    indexed_files = [
        {
            "file_path": file["file_path"],
            "language": file["language"],
            "summary": file["summary"],
        }
        for file in files
    ]

    return {
        "repo": repo_info,
        "documentation": documentation,
        "setup": setup,
        "readme": readme,
        "indexed_files": indexed_files,
        "document_text": build_document_text(repo_info, documentation, setup, readme, indexed_files),
    }


def build_document_text(repo_info, documentation, setup, readme, indexed_files):
    lines = [
        documentation["title"],
        "",
        "Repository Overview",
        documentation["overview"],
        "",
        "Purpose",
        documentation["purpose"],
        "",
        "Architecture",
        documentation["architecture_summary"],
        "",
        "Project Snapshot",
        f"Project type: {documentation['project_type']}",
        f"Indexed files: {documentation['file_count']}",
        f"Primary languages: {', '.join(documentation['primary_languages']) or 'Not detected'}",
        f"Tools: {', '.join(documentation['tools']) or 'Not detected'}",
        f"Entry points: {', '.join(documentation['entry_points']) or 'Not detected'}",
        f"Environment files: {', '.join(documentation['environment_files']) or 'Not detected'}",
        f"Config files: {', '.join(documentation['config_files']) or 'Not detected'}",
        f"Data stores: {', '.join(documentation['data_stores']) or 'Not detected'}",
        "",
        "Repository Source",
        f"Source: {repo_info['source']}",
        f"Local path: {repo_info['local_path']}",
        "",
        "Deployment Notes",
    ]

    if documentation["deployment_notes"]:
        lines.extend([f"- {item}" for item in documentation["deployment_notes"]])
    else:
        lines.append("No deployment-specific notes were derived.")

    lines.extend([
        "",
        "Operational Notes",
    ])
    if documentation["operational_notes"]:
        lines.extend([f"- {item}" for item in documentation["operational_notes"]])
    else:
        lines.append("No operational notes were derived.")

    lines.extend([
        "",
        "Setup and Run",
    ])

    if setup["install_commands"]:
        lines.append("Install commands:")
        lines.extend([f"- {item}" for item in setup["install_commands"]])
    if setup["run_commands"]:
        lines.append("Run commands:")
        lines.extend([f"- {item}" for item in setup["run_commands"]])
    if setup["scripts"]:
        lines.append("Detected scripts:")
        lines.extend([f"- {item['name']}: {item['command']}" for item in setup["scripts"]])
    if setup["documentation_commands"]:
        lines.append("Commands found in README/docs:")
        lines.extend([f"- {item}" for item in setup["documentation_commands"]])

    lines.extend(["", "README Highlights"])
    if readme["sections"]:
        for section in readme["sections"]:
            lines.append(f"{section['heading']}")
            lines.append(section["summary"])
            lines.append("")
    else:
        lines.append("No detailed README sections were detected.")
        lines.append("")

    lines.append("Documentation Files")
    if readme["documentation_files"]:
        for item in readme["documentation_files"]:
            lines.append(f"- {item['file_path']}: {item['summary'] or 'No summary available.'}")
    else:
        lines.append("No documentation files were detected.")

    lines.extend(["", "Indexed File Summaries"])
    if documentation["api_endpoints"]:
        lines.extend(["", "API Endpoints"])
        lines.extend([f"- {item}" for item in documentation["api_endpoints"]])
    if documentation["frontend_routes"]:
        lines.extend(["", "Frontend Routes"])
        lines.extend([f"- {item}" for item in documentation["frontend_routes"]])
    if documentation["key_modules"]:
        lines.extend(["", "Key Modules"])
        for item in documentation["key_modules"]:
            lines.append(f"{item['name']}")
            lines.append(item["detail"])
            lines.append("")

    if indexed_files:
        for item in indexed_files:
            lines.append(f"{item['file_path']} [{item['language'] or 'Unknown'}]")
            lines.append(item["summary"] or "No summary available.")
            lines.append("")
    else:
        lines.append("No indexed files were found.")

    return "\n".join(lines).strip() + "\n"


def build_json_bytes(payload):
    return json.dumps(payload, indent=2).encode("utf-8")


def build_docx_bytes(payload):
    paragraphs = []
    for line in payload["document_text"].splitlines():
        safe = escape(line or " ")
        paragraphs.append(
            "<w:p><w:r><w:t xml:space=\"preserve\">"
            f"{safe}"
            "</w:t></w:r></w:p>"
        )

    document_xml = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\">"
        "<w:body>"
        + "".join(paragraphs)
        + "<w:sectPr/>"
        "</w:body></w:document>"
    )

    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("word/document.xml", document_xml)
    return buffer.getvalue()


def _escape_pdf_text(value):
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf_bytes(payload):
    wrapped_lines = []
    for line in payload["document_text"].splitlines():
        text = line if line else " "
        wrapped_lines.extend(textwrap.wrap(text, width=92) or [" "])

    page_line_limit = 46
    pages = [wrapped_lines[index:index + page_line_limit] for index in range(0, len(wrapped_lines), page_line_limit)] or [[" "]]

    objects = []
    objects.append("1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj")
    kids = " ".join(f"{4 + idx * 2} 0 R" for idx in range(len(pages)))
    objects.append(f"2 0 obj << /Type /Pages /Count {len(pages)} /Kids [{kids}] >> endobj")
    objects.append("3 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj")

    for index, page_lines in enumerate(pages):
        page_id = 4 + index * 2
        content_id = page_id + 1
        objects.append(
            f"{page_id} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >> endobj"
        )

        content_lines = ["BT", "/F1 11 Tf", "50 748 Td", "14 TL"]
        for line_index, line in enumerate(page_lines):
            escaped = _escape_pdf_text(line)
            if line_index == 0:
                content_lines.append(f"({escaped}) Tj")
            else:
                content_lines.append(f"T* ({escaped}) Tj")
        content_lines.append("ET")
        stream = "\n".join(content_lines).encode("latin-1", errors="replace")
        objects.append(
            f"{content_id} 0 obj << /Length {len(stream)} >> stream\n".encode("latin-1")
            + stream
            + b"\nendstream endobj"
        )

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj if isinstance(obj, bytes) else obj.encode("latin-1"))
        pdf.extend(b"\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))
    pdf.extend(
        (
            f"trailer << /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF"
        ).encode("latin-1")
    )
    return bytes(pdf)


def build_zip_bytes(base_name, payload):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"01-{base_name}.json", build_json_bytes(payload))
        archive.writestr(f"02-{base_name}.docx", build_docx_bytes(payload))
        archive.writestr(f"03-{base_name}.pdf", build_pdf_bytes(payload))
    return buffer.getvalue()
