import os
import sys
import json
from fastapi.testclient import TestClient

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.main import app

client = TestClient(app)
uploads_dir = os.path.join(BASE_DIR, "uploads")

def test_health_check():
    print("Testing /health endpoint...")
    resp = client.get("/health")
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    assert data["status"] == "healthy"
    print("-> /health OK:", data)

def test_dl_endpoint():
    print("\nTesting POST /api/ocr/dl...")
    dl_path = os.path.join(uploads_dir, "DL Pavi.jpeg")
    with open(dl_path, "rb") as f:
        resp = client.post("/api/ocr/dl", files={"file": ("DL Pavi.jpeg", f, "image/jpeg")})
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["success"] is True
    assert data["doc_type"] == "DRIVING_LICENCE"
    assert data["extracted_fields"]["dl_number"] == "TN41W20260000664"
    assert data["extracted_fields"]["name"] == "PAVITHRA A"
    print("-> POST /api/ocr/dl OK:", data["extracted_fields"]["dl_number"])

def test_rc_endpoint():
    print("\nTesting POST /api/ocr/rc (Smart Card RC)...")
    front_path = os.path.join(uploads_dir, "RC front.jpeg")
    back_path = os.path.join(uploads_dir, "RC  back.jpeg")
    with open(front_path, "rb") as f1, open(back_path, "rb") as f2:
        resp = client.post(
            "/api/ocr/rc",
            files={
                "file_front": ("RC front.jpeg", f1, "image/jpeg"),
                "file_back": ("RC back.jpeg", f2, "image/jpeg")
            }
        )
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["success"] is True
    assert data["doc_type"] == "RC_BOOK"
    assert data["extracted_fields"]["registration_number"] == "TN41AX5452"
    assert data["extracted_fields"]["owner_name"] == "THIYAGARAJAN MANI"
    assert data["extracted_fields"]["cubic_capacity"] == "1493 cc"
    print("-> POST /api/ocr/rc OK:", data["extracted_fields"]["registration_number"])

def test_unified_endpoint():
    print("\nTesting POST /api/ocr (Unified)...")
    dl_path = os.path.join(uploads_dir, "DL Pavi.jpeg")
    with open(dl_path, "rb") as f:
        resp = client.post(
            "/api/ocr",
            data={"document_type": "DL"},
            files={"file": ("DL Pavi.jpeg", f, "image/jpeg")}
        )
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    assert data["extracted_fields"]["dl_number"] == "TN41W20260000664"
    print("-> POST /api/ocr (DL) OK:", data["extracted_fields"]["dl_number"])

def test_error_handling():
    print("\nTesting Error Handling & Validation...")
    # 1. Invalid file type
    resp = client.post("/api/ocr/dl", files={"file": ("malicious.exe", b"executable_code", "application/x-msdownload")})
    assert resp.status_code == 400, f"Expected 400 for invalid file, got {resp.status_code}"
    print("-> Invalid file rejected with 400 OK")

    # 2. Missing side in RC
    resp = client.post("/api/ocr/rc", files={"file_front": ("front.jpg", b"dummy", "image/jpeg")})
    assert resp.status_code == 422, f"Expected 422 for missing required form param, got {resp.status_code}"
    print("-> Missing second RC side rejected with 422 OK")

if __name__ == "__main__":
    test_health_check()
    test_dl_endpoint()
    test_rc_endpoint()
    test_unified_endpoint()
    test_error_handling()
    print("\n==================================================")
    print("ALL API ENDPOINT & PRODUCTION TESTS PASSED!")
    print("==================================================")
