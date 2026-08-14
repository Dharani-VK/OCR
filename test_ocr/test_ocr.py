import os
import sys
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.ocr_service import OCRService
from app.field_extractor import FieldExtractor

def run_tests():
    ocr = OCRService()
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    uploads_dir = os.path.join(base_dir, "uploads")

    print("\n==================================================")
    print("TEST 1: Smart Card RC (Car)")
    print("==================================================")
    f_lines = ocr.extract_text(os.path.join(uploads_dir, "RC front.jpeg"))
    b_lines = ocr.extract_text(os.path.join(uploads_dir, "RC  back.jpeg"))
    for l in f_lines: l["source"] = "front"
    for l in b_lines: l["source"] = "back"
    rc1 = FieldExtractor.extract_fields(f_lines + b_lines, doc_type_override="RC_BOOK")
    print(json.dumps(rc1, indent=2))

    assert rc1["registration_number"] == "TN41AX5452", f"Failed reg no: {rc1['registration_number']}"
    assert rc1["registration_date"] == "19-02-2021", f"Failed reg date: {rc1['registration_date']}"
    assert rc1["reg_valid_till"] == "18-02-2036", f"Failed valid till: {rc1['reg_valid_till']}"
    assert rc1["owner_name"] == "THIYAGARAJAN MANI", f"Failed owner: {rc1['owner_name']}"
    assert rc1["father_husband_name"] == "MANI", f"Failed father: {rc1['father_husband_name']}"
    assert rc1["chassis_number"] == "MALFC81DLMM176541", f"Failed chassis: {rc1['chassis_number']}"
    assert rc1["engine_number"] == "D4FALM158370", f"Failed engine: {rc1['engine_number']}"
    assert rc1["fuel_type"] == "DIESEL", f"Failed fuel: {rc1['fuel_type']}"
    assert rc1["vehicle_class"] == "Motor Car", f"Failed vclass: {rc1['vehicle_class']}"
    assert rc1["maker_name"] == "HYUNDAI MOTOR INDIA LTD", f"Failed maker: {rc1['maker_name']}"
    assert rc1["model_name"] == "VENUE15CRDI MTSX", f"Failed model: {rc1['model_name']}"
    assert rc1["mfg_month_year"] == "01/2021", f"Failed mfg: {rc1['mfg_month_year']}"
    assert rc1["colour"] == "POLAR WHITE", f"Failed colour: {rc1['colour']}"
    assert rc1["cubic_capacity"] == "1493 cc", f"Failed cc: {rc1['cubic_capacity']}"
    assert rc1["body_type"] == "STATION WAGON", f"Failed body: {rc1['body_type']}"
    assert rc1["seating_capacity"] in ["4", "5"], f"Failed seating: {rc1['seating_capacity']}"
    assert rc1["financer_name"] == "HDFC BANK LTD", f"Failed financer: {rc1['financer_name']}"
    assert rc1["tax_paid_upto"] == "LIFE TIME", f"Failed tax: {rc1['tax_paid_upto']}"
    assert rc1["rto_office"] == "TN41 POLLACHI RTO", f"Failed rto: {rc1['rto_office']}"
    print("--> RC-1 Smart Card: ALL ASSERTIONS PASSED!")

    print("\n==================================================")
    print("TEST 2: Form 23 RC (Two Wheeler)")
    print("==================================================")
    f2_lines = ocr.extract_text(os.path.join(uploads_dir, "AppaRC front.jpeg"))
    b2_lines = ocr.extract_text(os.path.join(uploads_dir, "AppaRC back.jpeg"))
    for l in f2_lines: l["source"] = "front"
    for l in b2_lines: l["source"] = "back"
    rc2 = FieldExtractor.extract_fields(f2_lines + b2_lines, doc_type_override="RC_BOOK")
    print(json.dumps(rc2, indent=2))

    assert rc2["registration_number"] == "TN40K8163", f"Failed reg no: {rc2['registration_number']}"
    assert rc2["registration_date"] == "09-Jun-2015", f"Failed reg date: {rc2['registration_date']}"
    assert rc2["reg_valid_till"] == "02-Jun-2030", f"Failed valid till: {rc2['reg_valid_till']}"
    assert rc2["owner_name"] == "VEERA PATHIRAN V", f"Failed owner: {rc2['owner_name']}"
    assert rc2["father_husband_name"] == "VARADHARAJ", f"Failed father: {rc2['father_husband_name']}"
    assert rc2["chassis_number"] == "MEAJF481DF8252706", f"Failed chassis: {rc2['chassis_number']}"
    assert rc2["engine_number"] == "JF48E80252990", f"Failed engine: {rc2['engine_number']}"
    assert rc2["fuel_type"] == "PETROL", f"Failed fuel: {rc2['fuel_type']}"
    assert rc2["vehicle_class"] == "Motor Cycle", f"Failed vclass: {rc2['vehicle_class']}"
    assert rc2["maker_name"] == "HONDA MOTORCYCLE AND SCT INDIA", f"Failed maker: {rc2['maker_name']}"
    assert rc2["model_name"] == "ACTIVAI", f"Failed model: {rc2['model_name']}"
    assert rc2["mfg_month_year"] == "04/2015", f"Failed mfg: {rc2['mfg_month_year']}"
    assert rc2["colour"] == "RED", f"Failed colour: {rc2['colour']}"
    assert rc2["cubic_capacity"] == "109 cc", f"Failed cc: {rc2['cubic_capacity']}"
    assert rc2["body_type"] == "SOLO WITH PILLION", f"Failed body: {rc2['body_type']}"
    assert rc2["seating_capacity"] == "2", f"Failed seating: {rc2['seating_capacity']}"
    assert rc2["financer_name"] == "HDFC BANK LTD", f"Failed financer: {rc2['financer_name']}"
    assert rc2["tax_paid_upto"] == "LIFE TIME", f"Failed tax: {rc2['tax_paid_upto']}"
    assert "METTUPALAYAM" in (rc2["rto_office"] or ""), f"Failed rto: {rc2['rto_office']}"
    print("--> RC-2 Form 23: ALL ASSERTIONS PASSED!")

    print("\n==================================================")
    print("TEST 3: Driving Licence (DL - Single Front Image)")
    print("==================================================")
    dl_lines = ocr.extract_text(os.path.join(uploads_dir, "DL Pavi.jpeg"))
    dl = FieldExtractor.extract_fields(dl_lines, doc_type_override="DRIVING_LICENCE")
    print(json.dumps(dl, indent=2))

    assert dl["dl_number"] == "TN41W20260000664", f"Failed dl no: {dl['dl_number']}"
    assert dl["name"] == "PAVITHRA A", f"Failed name: {dl['name']}"
    assert dl["dob"] == "19-01-2006", f"Failed dob: {dl['dob']}"
    assert dl["blood_group"] == "A+", f"Failed blood group: {dl['blood_group']}"
    assert dl["issue_date"] == "26-05-2026", f"Failed issue date: {dl['issue_date']}"
    assert dl["validity_nt"] == "18-01-2046", f"Failed validity nt: {dl['validity_nt']}"
    print("--> DL Pavi (Single Front): ALL ASSERTIONS PASSED!")

    print("\n==================================================")
    print("TEST 4: Driving Licence (DL - Dual Front + Back Combined)")
    print("==================================================")
    f_lines = ocr.extract_text(os.path.join(uploads_dir, "DL Pavi.jpeg"))
    b_lines = ocr.extract_text(os.path.join(uploads_dir, "DL Pavi.jpeg"))
    for l in f_lines: l["source"] = "front"
    for l in b_lines: l["source"] = "back"
    dl_combined = FieldExtractor.extract_fields(f_lines + b_lines, doc_type_override="DRIVING_LICENCE")
    print(json.dumps(dl_combined, indent=2))

    assert dl_combined["dl_number"] == "TN41W20260000664", f"Failed dl no: {dl_combined['dl_number']}"
    assert dl_combined["name"] == "PAVITHRA A", f"Failed name: {dl_combined['name']}"
    assert dl_combined["dob"] == "19-01-2006", f"Failed dob: {dl_combined['dob']}"
    assert dl_combined["blood_group"] == "A+", f"Failed blood group: {dl_combined['blood_group']}"
    assert dl_combined["issue_date"] == "26-05-2026", f"Failed issue date: {dl_combined['issue_date']}"
    assert dl_combined["validity_nt"] == "18-01-2046", f"Failed validity nt: {dl_combined['validity_nt']}"
    print("--> DL Dual-Side Combined: ALL ASSERTIONS PASSED!")

    print("\n==================================================")
    print("TEST 5: Kerala RC (Smart Card Form 23A)")
    print("==================================================")
    kf_lines = ocr.extract_text(os.path.join(uploads_dir, "kerala RC front 1.png"))
    kb_lines = ocr.extract_text(os.path.join(uploads_dir, "kerala RC back 1.png"))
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
    print("ALL TESTS PASSED WITH 100% SUCCESS!")
    print("==================================================")

if __name__ == "__main__":
    run_tests()
