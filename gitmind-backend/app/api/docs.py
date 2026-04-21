from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app import models, schemas
from app.api.deps import get_accessible_repo, get_current_user, get_db
from app.services.docs_service import analyze_repository
from app.services.export_service import (
    build_docx_bytes,
    build_human_readable_payload,
    build_json_bytes,
    build_pdf_bytes,
    build_zip_bytes,
)

router = APIRouter(prefix="/docs-analysis", tags=["Docs"])


def build_analysis_payload(repo: models.Repo):
    analysis = analyze_repository(repo.local_path)
    return {
        **analysis,
        "overview": repo.user_overview or analysis["overview"],
        "repo_title": repo.user_repo_title or analysis["repo_title"],
        "purpose": repo.user_purpose or analysis["purpose"],
        "architecture_summary": repo.user_architecture_summary or analysis["architecture_summary"],
        "generated_overview": analysis["overview"],
        "generated_repo_title": analysis["repo_title"],
        "generated_purpose": analysis["purpose"],
        "generated_architecture_summary": analysis["architecture_summary"],
        "user_overview": repo.user_overview,
        "user_repo_title": repo.user_repo_title,
        "user_purpose": repo.user_purpose,
        "user_architecture_summary": repo.user_architecture_summary,
    }


def normalize_override(value: str, generated_value: str):
    cleaned = value.strip()
    if not cleaned or cleaned == generated_value:
        return None
    return cleaned


def build_export_payload(repo: models.Repo):
    analysis = build_analysis_payload(repo)
    files = [
        {
            "id": file.id,
            "file_path": file.file_path,
            "language": file.language,
            "summary": file.user_summary or file.summary,
            "generated_summary": file.summary,
            "user_summary": file.user_summary,
        }
        for file in repo.files
    ]
    return build_human_readable_payload(repo, analysis, files)


@router.get("/{repo_id}", response_model=schemas.RepoAnalysisResponse)
def get_repo_docs(
    repo_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    repo = get_accessible_repo(repo_id, current_user, db)
    return build_analysis_payload(repo)


@router.put("/{repo_id}", response_model=schemas.RepoAnalysisResponse)
def update_repo_docs(
    repo_id: int,
    payload: schemas.RepoAnalysisUpdateRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    repo = get_accessible_repo(repo_id, current_user, db)
    analysis = analyze_repository(repo.local_path)
    repo.user_repo_title = normalize_override(payload.repo_title, analysis["repo_title"])
    repo.user_overview = normalize_override(payload.overview, analysis["overview"])
    repo.user_purpose = normalize_override(payload.purpose, analysis["purpose"])
    repo.user_architecture_summary = normalize_override(payload.architecture_summary, analysis["architecture_summary"])

    file_map = {
        file.id: file
        for file in db.query(models.CodeFile).filter(models.CodeFile.repo_id == repo_id).all()
    }
    for item in payload.file_summaries:
        file = file_map.get(item.id)
        if file:
            file.user_summary = normalize_override(item.summary, file.summary or "")

    db.commit()
    db.refresh(repo)
    return build_analysis_payload(repo)


@router.get("/{repo_id}/export")
def export_repo_docs(
    repo_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    repo = get_accessible_repo(repo_id, current_user, db)
    payload = build_export_payload(repo)
    file_name = f"{repo.name or 'repo'}-index.json"
    return Response(
        content=build_json_bytes(payload),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )


@router.get("/{repo_id}/export/docx")
def export_repo_docs_docx(
    repo_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    repo = get_accessible_repo(repo_id, current_user, db)
    payload = build_export_payload(repo)
    file_name = f"{repo.name or 'repo'}-docs.docx"
    return Response(
        content=build_docx_bytes(payload),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )


@router.get("/{repo_id}/export/pdf")
def export_repo_docs_pdf(
    repo_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    repo = get_accessible_repo(repo_id, current_user, db)
    payload = build_export_payload(repo)
    file_name = f"{repo.name or 'repo'}-docs.pdf"
    return Response(
        content=build_pdf_bytes(payload),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )


@router.get("/{repo_id}/export/all")
def export_repo_docs_all(
    repo_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    repo = get_accessible_repo(repo_id, current_user, db)
    payload = build_export_payload(repo)
    base_name = repo.name or "repo-docs"
    file_name = f"{base_name}-exports.zip"
    return Response(
        content=build_zip_bytes(base_name, payload),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )
