import os
import shutil
import tempfile
import uuid
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, UploadFile, File, HTTPException, Form, status
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from pydantic import BaseModel, Field

from app.ocr_service import OCRService
from app.field_extractor import FieldExtractor

# =============================================================================
# CONSTANTS & CONFIGURATION
# =============================================================================
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB
ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/tiff",
    "image/bmp",
    "application/octet-stream"  # Fallback for some clients
}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tiff", ".bmp"}

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
STATIC_DIR = os.path.join(BASE_DIR, "app", "static")

os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

# =============================================================================
# APPLICATION INITIALIZATION
# =============================================================================
app = FastAPI(
    title="ClaimShield Intelligent Document OCR API",
    description="Production-grade AI extraction for Indian Driving Licences (DL) and Vehicle Registration Certificates (RC Book) using PaddleOCR and Spatial Semantic Layout Analysis.",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Initialize OCR service
ocr_service = OCRService()

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# =============================================================================
# HELPER FUNCTIONS & VALIDATION
# =============================================================================
def validate_upload_file(file: UploadFile) -> str:
    """Validates MIME type, file extension, and returns safe extension."""
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is missing or has an empty filename."
        )

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS and file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or file.content_type}'. Allowed types: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    return ext or ".jpg"

async def save_temp_file(file: UploadFile, suffix: str = ".jpg") -> str:
    """Saves UploadFile to a safe temporary file with size check."""
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    temp_path = temp_file.name

    size = 0
    try:
        while chunk := await file.read(1024 * 1024):  # Read in 1MB chunks
            size += len(chunk)
            if size > MAX_FILE_SIZE_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File exceeds maximum allowed size of {MAX_FILE_SIZE_BYTES // (1024 * 1024)}MB."
                )
            temp_file.write(chunk)
    finally:
        temp_file.close()

    return temp_path

def cleanup_temp_files(file_paths: List[Optional[str]]):
    """Guaranteed deletion of temporary files."""
    for path in file_paths:
        if path and os.path.exists(path):
            try:
                os.unlink(path)
            except Exception as e:
                print(f"[Warning] Failed to remove temp file {path}: {e}")

# =============================================================================
# HEALTH & STATIC ROUTES
# =============================================================================
@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint for monitoring, load balancers, and container orchestration."""
    return {
        "status": "healthy",
        "service": "ClaimShield Intelligent OCR & Field Extractor",
        "version": "2.0.0",
        "ocr_engine": "PaddleOCR"
    }

@app.get("/", response_class=HTMLResponse, tags=["UI"])
async def serve_ui():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>ClaimShield OCR Server Running</h1>"

@app.get("/uploads/{filename}", tags=["UI"])
async def serve_upload(filename: str):
    file_path = os.path.join(UPLOADS_DIR, filename)
    if os.path.exists(file_path):
        return FileResponse(file_path)
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

# =============================================================================
# SCHEMAS FOR SAMPLE DEMO REQUESTS
# =============================================================================
# =============================================================================
# SCHEMAS FOR SAMPLE DEMO REQUESTS
# =============================================================================
class SampleDLRequest(BaseModel):
    filename_front: Optional[str] = Field(None, example="DL Pavi.jpeg")
    filename_back: Optional[str] = Field(None, example="TN DL front.jpeg")
    filename: Optional[str] = Field(None, example="DL Pavi.jpeg")

class SampleRCRequest(BaseModel):
    filename_front: str = Field(..., example="RC front.jpeg")
    filename_back: str = Field(..., example="RC  back.jpeg")

# =============================================================================
# DL OCR EXTRACTION ENDPOINTS (DUAL SIDE / SINGLE FALLBACK)
# =============================================================================
@app.post("/api/ocr/dl", tags=["Driving Licence"])
@app.post("/api/ocr-dl", tags=["Driving Licence"], include_in_schema=False)
async def extract_driving_licence(
    file_front: Optional[UploadFile] = File(None, description="Front side of Driving Licence"),
    file_back: Optional[UploadFile] = File(None, description="Back side of Driving Licence"),
    file: Optional[UploadFile] = File(None, description="Single DL file fallback")
):
    """
    Extract structured fields from Driving Licence (DL) Front + Back images.
    Performs temporary file creation with guaranteed cleanup.
    """
    front_upload = file_front or file
    if not front_upload:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least the front side image ('file_front' or 'file') of the Driving Licence is required."
        )

    ext_f = validate_upload_file(front_upload)
    ext_b = validate_upload_file(file_back) if file_back else None

    temp_front = None
    temp_back = None

    try:
        temp_front = await save_temp_file(front_upload, suffix=ext_f)
        front_lines = ocr_service.extract_text(temp_front)
        for line in front_lines:
            line["source"] = "front"

        if file_back:
            temp_back = await save_temp_file(file_back, suffix=ext_b)
            back_lines = ocr_service.extract_text(temp_back)
            for line in back_lines:
                line["source"] = "back"
            combined_lines = front_lines + back_lines
            images = [
                {"label": "DL Front Side", "url": None},
                {"label": "DL Back Side", "url": None}
            ]
        else:
            combined_lines = front_lines
            images = [{"label": "DL Document", "url": None}]

        extracted_fields = FieldExtractor.extract_fields(combined_lines, doc_type_override="DRIVING_LICENCE")

        return {
            "success": True,
            "doc_type": "DRIVING_LICENCE",
            "images": images,
            "ocr_lines_front": front_lines,
            "ocr_lines_back": back_lines if file_back else [],
            "ocr_lines": combined_lines,
            "extracted_fields": extracted_fields
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"DL OCR processing failed: {str(e)}"
        )
    finally:
        cleanup_temp_files([temp_front, temp_back])

# =============================================================================
# RC BOOK OCR EXTRACTION ENDPOINTS (DUAL SIDE)
# =============================================================================
@app.post("/api/ocr/rc", tags=["Registration Certificate"])
@app.post("/api/ocr-rc", tags=["Registration Certificate"], include_in_schema=False)
async def extract_registration_certificate(
    file_front: UploadFile = File(..., description="Front side of Vehicle RC"),
    file_back: UploadFile = File(..., description="Back side of Vehicle RC")
):
    """
    Extract structured fields from Vehicle Registration Certificate (RC) Front + Back images.
    Performs temporary file creation with guaranteed cleanup.
    """
    ext_f = validate_upload_file(file_front)
    ext_b = validate_upload_file(file_back)

    temp_front = None
    temp_back = None

    try:
        temp_front = await save_temp_file(file_front, suffix=ext_f)
        temp_back = await save_temp_file(file_back, suffix=ext_b)

        front_lines = ocr_service.extract_text(temp_front)
        back_lines = ocr_service.extract_text(temp_back)

        for line in front_lines:
            line["source"] = "front"
        for line in back_lines:
            line["source"] = "back"

        combined_lines = front_lines + back_lines
        extracted_fields = FieldExtractor.extract_fields(combined_lines, doc_type_override="RC_BOOK")

        return {
            "success": True,
            "doc_type": "RC_BOOK",
            "images": [
                {"label": "RC Front Side", "url": None},
                {"label": "RC Back Side", "url": None}
            ],
            "ocr_lines_front": front_lines,
            "ocr_lines_back": back_lines,
            "ocr_lines": combined_lines,
            "extracted_fields": extracted_fields
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RC OCR processing failed: {str(e)}"
        )
    finally:
        cleanup_temp_files([temp_front, temp_back])

# =============================================================================
# UNIFIED OCR ENDPOINT (AUTO / DL / RC)
# =============================================================================
@app.post("/api/ocr", tags=["Unified Extraction"])
async def unified_ocr_extraction(
    document_type: str = Form("AUTO", description="'DL', 'RC', or 'AUTO'"),
    file: Optional[UploadFile] = File(None, description="Single document image (for DL or single-page)"),
    file_front: Optional[UploadFile] = File(None, description="Front Side (if dual-upload)"),
    file_back: Optional[UploadFile] = File(None, description="Back Side (if dual-upload)")
):
    """
    Unified extraction endpoint supporting both DL and RC documents.
    """
    doc_type_upper = document_type.upper().strip()

    if doc_type_upper == "RC":
        if not file_front or not file_back:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Both 'file_front' and 'file_back' are required for RC extraction."
            )
        return await extract_registration_certificate(file_front=file_front, file_back=file_back)
    
    if doc_type_upper == "DL":
        return await extract_driving_licence(file_front=file_front, file_back=file_back, file=file)

    if file_front and file_back:
        return await extract_registration_certificate(file_front=file_front, file_back=file_back)

    if not file and not file_front:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide an image file to process."
        )

    target_file = file or file_front
    return await extract_driving_licence(file=target_file)

# =============================================================================
# DEMO SAMPLE ENDPOINTS (FOR UI INTERACTIVE TESTING)
# =============================================================================
@app.post("/api/ocr-sample-dl", tags=["Demo Samples"])
async def process_sample_dl(req: SampleDLRequest):
    fname_f = req.filename_front or req.filename or "sample_dl.png"
    fname_b = req.filename_back

    front_path = os.path.join(UPLOADS_DIR, fname_f)
    if not os.path.exists(front_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Sample DL file {fname_f} not found")
    
    front_lines = ocr_service.extract_text(front_path)
    for line in front_lines:
        line["source"] = "front"

    if fname_b and os.path.exists(os.path.join(UPLOADS_DIR, fname_b)):
        back_path = os.path.join(UPLOADS_DIR, fname_b)
        back_lines = ocr_service.extract_text(back_path)
        for line in back_lines:
            line["source"] = "back"
        combined_lines = front_lines + back_lines
        images = [
            {"label": "DL Front Side", "url": f"/uploads/{fname_f}"},
            {"label": "DL Back Side", "url": f"/uploads/{fname_b}"}
        ]
    else:
        combined_lines = front_lines
        images = [{"label": "DL Document", "url": f"/uploads/{fname_f}"}]

    extracted_fields = FieldExtractor.extract_fields(combined_lines, doc_type_override="DRIVING_LICENCE")

    return {
        "success": True,
        "doc_type": "DRIVING_LICENCE",
        "images": images,
        "ocr_lines_front": front_lines,
        "ocr_lines_back": back_lines if fname_b and os.path.exists(os.path.join(UPLOADS_DIR, fname_b)) else [],
        "ocr_lines": combined_lines,
        "extracted_fields": extracted_fields
    }

@app.post("/api/ocr-sample-rc", tags=["Demo Samples"])
async def process_sample_rc(req: SampleRCRequest):
    f_front = req.filename_front or "kerala RC front 1.png"
    f_back = req.filename_back or "kerala RC back 1.png"
    front_path = os.path.join(UPLOADS_DIR, f_front)
    back_path = os.path.join(UPLOADS_DIR, f_back)

    if not os.path.exists(front_path) or not os.path.exists(back_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or both sample RC files not found")

    front_lines = ocr_service.extract_text(front_path)
    back_lines = ocr_service.extract_text(back_path)

    for line in front_lines:
        line["source"] = "front"
    for line in back_lines:
        line["source"] = "back"

    combined_lines = front_lines + back_lines
    extracted_fields = FieldExtractor.extract_fields(combined_lines, doc_type_override="RC_BOOK")

    return {
        "success": True,
        "doc_type": "RC_BOOK",
        "images": [
            {"label": "RC Front Side", "url": f"/uploads/{f_front}"},
            {"label": "RC Back Side", "url": f"/uploads/{f_back}"}
        ],
        "ocr_lines_front": front_lines,
        "ocr_lines_back": back_lines,
        "ocr_lines": combined_lines,
        "extracted_fields": extracted_fields
    }

# =============================================================================
# SERVER ENTRYPOINT
# =============================================================================
if __name__ == "__main__":
    import uvicorn
    print("Starting ClaimShield OCR Server on http://127.0.0.1:8000...")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
