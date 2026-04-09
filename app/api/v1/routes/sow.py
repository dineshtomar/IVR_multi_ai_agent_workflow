from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from uuid import UUID
from app.api.dependencies import get_db, get_current_tenant

router = APIRouter(prefix="/sow", tags=["sow"])


@router.post("/upload", status_code=202)
async def upload_sow(
    file: UploadFile = File(...),
    project_id: UUID = Form(...),
    tenant=Depends(get_current_tenant),
    db=Depends(get_db),
):
    allowed_types = {
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "text/plain"
    }
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {file.content_type}")

    MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB
    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 20 MB limit")
    doc_id = "doc_stub"
    return {
        "document_id": doc_id,
        "status": "processing",
        "message": "Document uploaded. Extraction in progress.",
    }
