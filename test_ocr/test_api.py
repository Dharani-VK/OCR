import os
import sys

# Disable MKLDNN / PIR backend optimizations that cause CPU runner crashes
os.environ["FLAGS_use_mkldnn"] = "0"
os.environ["FLAGS_enable_pir_api"] = "0"
os.environ["PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT"] = "0"
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"

import json
from fastapi.testclient import TestClient

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.main import app

client = TestClient(app)
uploads_dir = os.path.join(BASE_DIR, "uploads")

def ensure_sample_dl():
    """Generates a synthetic sample DL image for testing if not present."""
    os.makedirs(uploads_dir, exist_ok=True)
    sample_path = os.path.join(uploads_dir, "sample_dl.png")
    if not os.path.exists(sample_path):
        from PIL import Image, ImageDraw
        img = Image.new('RGB', (600, 380), color=(245, 245, 245))
        draw = ImageDraw.Draw(img)
        draw.rectangle([(10, 10), (590, 60)], fill=(30, 60, 120))
        draw.text((20, 20), 'UNION OF INDIA - DRIVING LICENCE', fill=(255, 255, 255))
        draw.text((20, 40), 'FORM 7 - RULE 16(2)', fill=(220, 220, 220))
        draw.text((30, 80), 'DL No: DL1420110012345', fill=(0, 0, 0))
        draw.text((30, 110), 'Name: JOHN DOE', fill=(0, 0, 0))
        draw.text((30, 140), 'Son/Daughter/Wife of: ROBERT DOE', fill=(0, 0, 0))
        draw.text((30, 170), 'Date of Birth: 15-05-1990', fill=(0, 0, 0))
        draw.text((30, 200), 'Blood Group: B+', fill=(0, 0, 0))
        draw.text((30, 230), 'Issue Date: 10-01-2015', fill=(0, 0, 0))
        draw.text((30, 260), 'Validity (NT): 14-05-2035', fill=(0, 0, 0))
        draw.text((30, 290), 'COV: LMV, MCWG', fill=(0, 0, 0))
        draw.text((30, 320), 'Address: 123 SAMPLE STREET NEW DELHI 110001', fill=(0, 0, 0))
        img.save(sample_path)
    return sample_path

def test_health_check():
    print("Testing /health endpoint...")
    resp = client.get("/health")
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    assert data["status"] == "healthy"
    print("-> /health OK:", data)

def test_dl_endpoint():
    print("\nTesting POST /api/ocr/dl...")
    dl_path = ensure_sample_dl()
    with open(dl_path, "rb") as f:
        resp = client.post("/api/ocr/dl", files={"file": ("sample_dl.png", f, "image/png")})
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["success"] is True
    assert data["doc_type"] == "DRIVING_LICENCE"
    assert data["extracted_fields"]["dl_number"] == "DL1420110012345"
    assert data["extracted_fields"]["name"] == "JOHN DOE"
    print("-> POST /api/ocr/dl OK:", data["extracted_fields"]["dl_number"])

def test_rc_endpoint():
    print("\nTesting POST /api/ocr/rc (Smart Card RC)...")
    front_path = os.path.join(uploads_dir, "kerala RC front 1.png")
    back_path = os.path.join(uploads_dir, "kerala RC back 1.png")
    with open(front_path, "rb") as f1, open(back_path, "rb") as f2:
        resp = client.post(
            "/api/ocr/rc",
            files={
                "file_front": ("kerala RC front 1.png", f1, "image/png"),
                "file_back": ("kerala RC back 1.png", f2, "image/png")
            }
        )
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["success"] is True
    assert data["doc_type"] == "RC_BOOK"
    assert data["extracted_fields"]["registration_number"] == "KL24J8996"
    assert data["extracted_fields"]["owner_name"] == "VINU ALEX"
    assert data["extracted_fields"]["cubic_capacity"] == "111 cc"
    print("-> POST /api/ocr/rc OK:", data["extracted_fields"]["registration_number"])

def test_unified_endpoint():
    print("\nTesting POST /api/ocr (Unified)...")
    dl_path = ensure_sample_dl()
    with open(dl_path, "rb") as f:
        resp = client.post(
            "/api/ocr",
            data={"document_type": "DL"},
            files={"file": ("sample_dl.png", f, "image/png")}
        )
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    assert data["extracted_fields"]["dl_number"] == "DL1420110012345"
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

