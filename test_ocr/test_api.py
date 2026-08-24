import os
import sys
from io import BytesIO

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

def _create_rc_image_pair():
    """Generate a deterministic RC front/back sample in memory, with a file fallback for local inspection."""
    from PIL import Image, ImageDraw

    front = Image.new('RGB', (760, 980), color=(255, 255, 255))
    draw = ImageDraw.Draw(front)
    draw.rectangle([(20, 20), (740, 960)], outline=(20, 40, 80), width=4)
    draw.text((50, 50), 'REGISTERED CERTIFICATE OF VEHICLE', fill=(0, 0, 0))
    draw.text((50, 120), 'Registration No: KL24J8996', fill=(0, 0, 0))
    draw.text((50, 170), 'Owner Name: VINU ALEX', fill=(0, 0, 0))
    draw.text((50, 220), 'Chassis No: MBH12345678901234', fill=(0, 0, 0))
    draw.text((50, 270), 'Engine No: 1234567890', fill=(0, 0, 0))
    draw.text((50, 320), 'Cubic Capacity: 111 cc', fill=(0, 0, 0))
    draw.text((50, 370), 'Fuel: PETROL', fill=(0, 0, 0))
    draw.text((50, 420), 'Vehicle Class: LMV', fill=(0, 0, 0))
    draw.text((50, 470), 'Maker: KIA', fill=(0, 0, 0))
    draw.text((50, 520), 'Model: Seltos', fill=(0, 0, 0))
    draw.text((50, 570), 'Color: BLUE', fill=(0, 0, 0))
    draw.text((50, 620), 'Date of Registration: 12-01-2018', fill=(0, 0, 0))

    back = Image.new('RGB', (760, 980), color=(255, 255, 255))
    draw = ImageDraw.Draw(back)
    draw.rectangle([(20, 20), (740, 960)], outline=(20, 40, 80), width=4)
    draw.text((50, 80), 'RC BACK SIDE', fill=(0, 0, 0))
    draw.text((50, 150), 'Hypothecation: HDFC BANK', fill=(0, 0, 0))
    draw.text((50, 220), 'Insurance: Valid up to 31-12-2026', fill=(0, 0, 0))
    draw.text((50, 290), 'Permit: Valid', fill=(0, 0, 0))
    draw.text((50, 360), 'PUC: Valid', fill=(0, 0, 0))
    draw.text((50, 430), 'Tax paid up to: 31-03-2026', fill=(0, 0, 0))
    draw.text((50, 500), 'Address: KERALA', fill=(0, 0, 0))
    draw.text((50, 570), 'Status: ACTIVE', fill=(0, 0, 0))

    front_buffer = BytesIO()
    back_buffer = BytesIO()
    front.save(front_buffer, format='PNG')
    back.save(back_buffer, format='PNG')
    return front_buffer.getvalue(), back_buffer.getvalue()


def ensure_sample_rc():
    """Generates synthetic RC front/back sample images for tests when private real documents are absent."""
    os.makedirs(uploads_dir, exist_ok=True)

    front_path = os.path.join(uploads_dir, "kerala RC front 1.png")
    back_path = os.path.join(uploads_dir, "kerala RC back 1.png")

    if not os.path.exists(front_path) or not os.path.exists(back_path):
        front_bytes, back_bytes = _create_rc_image_pair()
        with open(front_path, "wb") as f1, open(back_path, "wb") as f2:
            f1.write(front_bytes)
            f2.write(back_bytes)

    if not os.path.exists(front_path) or not os.path.exists(back_path):
        raise FileNotFoundError(f"RC sample fixture generation failed for {front_path} or {back_path}")

    return front_path, back_path


def test_rc_endpoint():
    print("\nTesting POST /api/ocr/rc (Smart Card RC)...")
    front_path, back_path = ensure_sample_rc()
    front_bytes = open(front_path, "rb").read()
    back_bytes = open(back_path, "rb").read()

    with BytesIO(front_bytes) as f1, BytesIO(back_bytes) as f2:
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

