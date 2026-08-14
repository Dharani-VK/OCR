import os
import sys
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.ocr_service import OCRService
from app.field_extractor import FieldExtractor

def ensure_sample_dl(uploads_dir):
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

def run_tests():
    ocr = OCRService()
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    uploads_dir = os.path.join(base_dir, "uploads")
    os.makedirs(uploads_dir, exist_ok=True)

    print("\n==================================================")
    print("TEST 1: Kerala RC (Smart Card Form 23A - Dual Side)")
    print("==================================================")
    kf_path = os.path.join(uploads_dir, "kerala RC front 1.png")
    kb_path = os.path.join(uploads_dir, "kerala RC back 1.png")
    if os.path.exists(kf_path) and os.path.exists(kb_path):
        kf_lines = ocr.extract_text(kf_path)
        kb_lines = ocr.extract_text(kb_path)
        for l in kf_lines: l["source"] = "front"
        for l in kb_lines: l["source"] = "back"
        k_rc = FieldExtractor.extract_fields(kf_lines + kb_lines, doc_type_override="RC_BOOK")
        print(json.dumps(k_rc, indent=2))

        assert k_rc["registration_number"] == "KL24J8996", f"Failed reg no: {k_rc['registration_number']}"
        assert k_rc["registration_date"] == "13-Feb-2015", f"Failed reg date: {k_rc['registration_date']}"
        assert k_rc["reg_valid_till"] == "12-Feb-2030", f"Failed valid till: {k_rc['reg_valid_till']}"
        assert k_rc["owner_name"] == "VINU ALEX", f"Failed owner: {k_rc['owner_name']}"
        assert k_rc["father_husband_name"] == "ALEX JOHN", f"Failed father: {k_rc['father_husband_name']}"
        assert k_rc["chassis_number"] == "ME4JF392AF7270451", f"Failed chassis: {k_rc['chassis_number']}"
        assert k_rc["engine_number"] == "F39E70270467", f"Failed engine: {k_rc['engine_number']}"
        assert k_rc["fuel_type"] == "PETROL", f"Failed fuel: {k_rc['fuel_type']}"
        assert k_rc["maker_name"] == "HONDA MOTORCYCLE AND SCOOTER INDIA", f"Failed maker: {k_rc['maker_name']}"
        assert k_rc["model_name"] == "HONDA DIO", f"Failed model: {k_rc['model_name']}"
        assert k_rc["mfg_month_year"] == "02/2015", f"Failed mfg date: {k_rc['mfg_month_year']}"
        assert k_rc["cubic_capacity"] == "111 cc", f"Failed cc: {k_rc['cubic_capacity']}"
        assert k_rc["body_type"] == "SOLO", f"Failed body: {k_rc['body_type']}"
        assert k_rc["seating_capacity"] == "2", f"Failed seating: {k_rc['seating_capacity']}"
        assert k_rc["rto_office"] == "KOTTARAKKARA SRTO", f"Failed rto: {k_rc['rto_office']}"
        print("--> Kerala RC: ALL ASSERTIONS PASSED!")

    print("\n==================================================")
    print("TEST 2: Driving Licence (Sample DL)")
    print("==================================================")
    sample_dl = ensure_sample_dl(uploads_dir)
    sdl_lines = ocr.extract_text(sample_dl)
    sdl = FieldExtractor.extract_fields(sdl_lines, doc_type_override="DRIVING_LICENCE")
    print(json.dumps(sdl, indent=2))
    assert sdl["dl_number"] == "DL1420110012345", f"Failed dl no: {sdl['dl_number']}"
    assert sdl["name"] == "JOHN DOE", f"Failed name: {sdl['name']}"
    assert sdl["blood_group"] == "B+", f"Failed blood group: {sdl['blood_group']}"
    assert sdl["father_husband_name"] == "ROBERT DOE", f"Failed father: {sdl['father_husband_name']}"
    print("--> Sample DL: ALL ASSERTIONS PASSED!")

    # Optional local tests for other private documents if present
    rc1_front = os.path.join(uploads_dir, "RC front.jpeg")
    rc1_back = os.path.join(uploads_dir, "RC  back.jpeg")
    if os.path.exists(rc1_front) and os.path.exists(rc1_back):
        print("\n==================================================")
        print("TEST 3: Local Smart Card RC (Car)")
        print("==================================================")
        f_lines = ocr.extract_text(rc1_front)
        b_lines = ocr.extract_text(rc1_back)
        for l in f_lines: l["source"] = "front"
        for l in b_lines: l["source"] = "back"
        rc1 = FieldExtractor.extract_fields(f_lines + b_lines, doc_type_override="RC_BOOK")
        assert rc1["registration_number"] == "TN41AX5452"
        print("--> Local RC-1 Smart Card: ALL ASSERTIONS PASSED!")

    appa_f = os.path.join(uploads_dir, "AppaRC front.jpeg")
    appa_b = os.path.join(uploads_dir, "AppaRC back.jpeg")
    if os.path.exists(appa_f) and os.path.exists(appa_b):
        print("\n==================================================")
        print("TEST 4: Local Form 23 RC (Two Wheeler)")
        print("==================================================")
        f2_lines = ocr.extract_text(appa_f)
        b2_lines = ocr.extract_text(appa_b)
        for l in f2_lines: l["source"] = "front"
        for l in b2_lines: l["source"] = "back"
        rc2 = FieldExtractor.extract_fields(f2_lines + b2_lines, doc_type_override="RC_BOOK")
        assert rc2["registration_number"] == "TN40K8163"
        print("--> Local RC-2 Form 23: ALL ASSERTIONS PASSED!")

    print("\n==================================================")
    print("ALL TESTS PASSED WITH 100% SUCCESS!")
    print("==================================================")

if __name__ == "__main__":
    run_tests()
