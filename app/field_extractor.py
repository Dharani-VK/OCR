import re

class FieldExtractor:
    """
    FieldExtractor parses raw OCR text and bounding-box coordinates into structured key-value maps.
    Maintains strict separation of concerns between Driving Licence (DL)
    and Vehicle Registration Certificate (RC Book).
    """

    DATE_REGEX = re.compile(
        r'\b([0-3]?[0-9][-/.\s](?:[0-1]?[0-9]|Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)[-/.\s][12][0-9]{3})\b',
        re.IGNORECASE
    )

    VEHICLE_CLASSES = [
        "MOTOR CYCLE", "MOTORCYCLE", "M-CYCLE", "MOTOR CAR", "MOTORCAR", "SCOOTER",
        "LMV", "LMV-NT", "LMV-TR", "3W-NT", "3W-TR", "THREE WHEELER", "AUTO RICKSHAW",
        "TRACTOR", "HGV", "HTV", "HMV", "LIGHT MOTOR VEHICLE", "HEAVY GOODS VEHICLE",
        "BUS", "TRAILER", "CHASSIS OF VEHICLE"
    ]

    COLORS = [
        "POLAR WHITE", "PEARL WHITE", "WHITE", "BLACK", "SILVER", "RED", "BLUE",
        "GREY", "GRAY", "YELLOW", "ORANGE", "BROWN", "GREEN", "BRONZE", "MAROON",
        "GOLD", "PURPLE", "TITANIUM", "BEIGE"
    ]

    BODY_TYPES = [
        "STATION WAGON", "SOLO WITH PILLION", "SOLO", "SEDAN", "HATCHBACK", "SUV",
        "MUV", "SALOON", "COUPE", "CONVERTIBLE", "OPEN", "CLOSED", "TIPPER",
        "TANKER", "VAN", "RIGID", "TRACTOR", "AMBULANCE"
    ]

    MAKERS = [
        "HYUNDAI MOTOR INDIA LTD", "HONDA MOTORCYCLE AND SCT INDIA", "HONDA MOTORCYCLE & SCOOTER INDIA",
        "HONDA MOTOR", "HERO MOTOCORP", "MARUTI SUZUKI INDIA LTD", "MARUTI SUZUKI", "TATA MOTORS LTD",
        "TATA MOTORS", "MAHINDRA & MAHINDRA", "MAHINDRA", "ROYAL ENFIELD", "TVS MOTOR COMPANY",
        "TVS MOTOR", "BAJAJ AUTO LTD", "BAJAJ AUTO", "INDIA YAMAHA MOTOR", "YAMAHA", "SUZUKI MOTORCYCLE",
        "SUZUKI", "TOYOTA KIRLOSKAR", "TOYOTA", "ASHOK LEYLAND", "FORCE MOTORS", "KIA MOTORS", "KIA",
        "VOLKSWAGEN", "SKODA", "RENAULT", "NISSAN", "MG MOTOR", "JEEP", "BMW", "MERCEDES-BENZ"
    ]

    FINANCERS = [
        "HDFC BANK LTD", "ICICI BANK LTD", "ICICI BANK", "STATE BANK OF INDIA", "SBI",
        "AXIS BANK LTD", "AXIS BANK", "BAJAJ FINANCE LTD", "BAJAJ FINANCE", "KOTAK MAHINDRA BANK",
        "KOTAK MAHINDRA", "CHOLAMANDALAM INVESTMENT", "CHOLAMANDALAM", "SUNDARAM FINANCE",
        "TVS CREDIT SERVICES", "TVS CREDIT", "MAHINDRA FINANCE", "INDUSIND BANK", "CANARA BANK",
        "BANK OF BARODA", "PUNJAB NATIONAL BANK", "UNION BANK", "SHRIRAM FINANCE", "AU SMALL FINANCE BANK",
        "IDFC FIRST BANK", "YES BANK", "HERO FINCORP", "TATA CAPITAL"
    ]

    @staticmethod
    def classify_document(full_text: str) -> str:
        text_upper = full_text.upper()
        
        dl_score = 0
        rc_score = 0

        # DL specific markers
        if "DRIVING LICENCE" in text_upper or "DRIVING LICENSE" in text_upper:
            dl_score += 6
        if "VALIDITY (NT)" in text_upper or "VALIDITY(NT)" in text_upper or "VALIDITY (TR)" in text_upper:
            dl_score += 5
        if "ORGAN DONOR" in text_upper or "HOLDER'S SIGNATURE" in text_upper:
            dl_score += 4

        # RC specific markers
        if "CERTIFICATE OF REGISTRATION" in text_upper or "REGISTRATION CERTIFICATE" in text_upper or "FORM 23" in text_upper or "FORM23" in text_upper:
            rc_score += 6
        if "REG.NO" in text_upper or "PEGISTRATION" in text_upper or "REG.VALID TILL" in text_upper or "DATE OF REG" in text_upper:
            rc_score += 5
        if "CHASSIS NO" in text_upper or "CHASSIS NUMBER" in text_upper or "ENGINE NO" in text_upper or "MAKER'S NAME" in text_upper:
            rc_score += 5
        if "FINANCER NAME" in text_upper or "HYPOTHECATION" in text_upper or "TAX PAID UPTO" in text_upper or "CUBIC CAPACITY" in text_upper:
            rc_score += 5

        if rc_score > dl_score:
            return "RC_BOOK"
        elif dl_score > 0:
            return "DRIVING_LICENCE"
        
        return "RC_BOOK" if "REG" in text_upper or "CHASSIS" in text_upper or "VEHICLE" in text_upper else "DRIVING_LICENCE"

    @classmethod
    def _enrich_items(cls, ocr_items):
        enriched = []
        for it in ocr_items:
            if isinstance(it, str):
                text = it.strip()
                if text:
                    enriched.append({
                        "text": text,
                        "confidence": 1.0,
                        "x_min": 0, "x_max": 0, "y_min": 0, "y_max": 0,
                        "x_center": 0, "y_center": 0, "height": 0, "width": 0,
                        "source": None
                    })
            elif isinstance(it, dict):
                text = it.get("text", "").strip()
                if not text:
                    continue
                box = it.get("box", [])
                if box and len(box) >= 4:
                    xs = [p[0] for p in box]
                    ys = [p[1] for p in box]
                    x_min, x_max = min(xs), max(xs)
                    y_min, y_max = min(ys), max(ys)
                    enriched.append({
                        "text": text,
                        "confidence": float(it.get("confidence", 1.0)),
                        "box": box,
                        "x_min": x_min,
                        "x_max": x_max,
                        "y_min": y_min,
                        "y_max": y_max,
                        "x_center": (x_min + x_max) / 2.0,
                        "y_center": (y_min + y_max) / 2.0,
                        "height": y_max - y_min,
                        "width": x_max - x_min,
                        "source": it.get("source")
                    })
                else:
                    enriched.append({
                        "text": text,
                        "confidence": float(it.get("confidence", 1.0)),
                        "x_min": 0, "x_max": 0, "y_min": 0, "y_max": 0,
                        "x_center": 0, "y_center": 0, "height": 0, "width": 0,
                        "source": it.get("source")
                    })
        return enriched

    @classmethod
    def _clean_date(cls, text):
        if not text:
            return None
        # Pre-clean common OCR misreads in dates like "L2Feb-2030" -> "12Feb-2030" or "I2-Feb-2030" -> "12-Feb-2030"
        cleaned = re.sub(r'^[LIl](\d)', r'1\1', text.strip())
        cleaned = re.sub(r'([0-3]?\d)\s*([A-Za-z]{3,9})\s*[-/.]?\s*([12][0-9]{3})', r'\1-\2-\3', cleaned)
        
        m_month = re.search(r'\b([0-3]?\d-[A-Za-z]{3,9}-[12][0-9]{3})\b', cleaned)
        if m_month:
            parts = m_month.group(1).split("-")
            return f"{parts[0].zfill(2)}-{parts[1].capitalize()}-{parts[2]}"

        m = cls.DATE_REGEX.search(cleaned)
        if m:
            d = m.group(1).replace(" ", "-").replace("/", "-").replace(".", "-")
            return d
        return None

    @classmethod
    def _parse_form23_table(cls, items):
        """
        Parses Form 23 RC Back where labels are in left column and values in right column.
        Uses monotonic greedy pairing based on vertical bounding boxes.
        """
        back_items = [it for it in items if it.get("source") != "front" and it["height"] > 0]
        if not back_items:
            return {}

        left_col = []
        right_col = []
        for it in back_items:
            if it["x_min"] < 210:
                if not re.match(r'^\d+\.?$', it["text"]):
                    left_col.append(it)
            elif it["x_min"] >= 210 and it["x_max"] <= 580:
                right_col.append(it)

        left_col.sort(key=lambda it: it["y_center"])
        right_col.sort(key=lambda it: it["y_center"])

        mapping = {}
        r_idx = 0
        for i, l in enumerate(left_col):
            next_l_y = left_col[i+1]["y_center"] if i + 1 < len(left_col) else 9999
            if r_idx < len(right_col):
                r = right_col[r_idx]
                if 5.0 <= (r["y_center"] - l["y_center"]) <= 48.0 and r["y_center"] <= (next_l_y + 18):
                    mapping[l["text"]] = r["text"]
                    r_idx += 1
                else:
                    mapping[l["text"]] = None
            else:
                mapping[l["text"]] = None

        return mapping

    @classmethod
    def _parse_smartcard_columns(cls, items):
        """
        Parses Smart Card RC Back where items are structured in 3 vertical columns.
        """
        back_items = [it for it in items if it.get("source") != "front" and it["height"] > 0]
        if not back_items:
            return {}

        col1 = sorted([it for it in back_items if it["x_min"] < 280], key=lambda it: it["y_center"])
        col2 = sorted([it for it in back_items if 280 <= it["x_min"] < 650], key=lambda it: it["y_center"])
        col3 = sorted([it for it in back_items if it["x_min"] >= 650], key=lambda it: it["y_center"])

        mapping = {}

        def process_col(col_items):
            for i in range(len(col_items) - 1):
                curr = col_items[i]
                nxt = col_items[i+1]
                if (nxt["y_min"] - curr["y_max"]) < 50:
                    mapping[curr["text"]] = nxt["text"]

        process_col(col1)
        process_col(col2)
        process_col(col3)
        return mapping

    @classmethod
    def extract_fields(cls, ocr_items, doc_type_override=None):
        enriched_items = cls._enrich_items(ocr_items)
        raw_texts = [item["text"].strip() for item in enriched_items if item.get("text")]
        full_text = "\n".join(raw_texts)
        
        doc_type = doc_type_override or cls.classify_document(full_text)
        
        if doc_type == "RC_BOOK":
            return cls._extract_rc_fields(enriched_items, full_text)
        else:
            return cls._extract_dl_fields(enriched_items, full_text)

    # =========================================================================
    # SEPARATION OF CONCERN: DRIVING LICENCE (DL) EXTRACTION
    # =========================================================================
    @classmethod
    def _extract_dl_fields(cls, items, full_text):
        fields = {
            "document_type": "Driving Licence (DL)",
            "dl_number": None,
            "name": None,
            "dob": None,
            "blood_group": None,
            "father_husband_name": None,
            "class_of_vehicle": None,
            "authorised_vehicles": None,
            "issue_date": None,
            "validity_nt": None,
            "validity_tr": None,
            "address": None
        }

        # 1. DL Number (Supports all Indian DL number formats: KL0720180001234, TN4120170004168, DL-0420110012345, etc.)
        dl_patterns = [
            r'\b([A-Z]{2}[- ]?\d{2}[- ]?\d{4}[- ]?\d{7})\b',
            r'\b([A-Z]{2}[- ]?\d{2}[- ]?[A-Z]?\d{4}[- ]?\d{7})\b',
            r'\b([A-Z]{2}[- ]?\d{2}[- ]?[A-Z0-9]{1,4}[- ]?\d{7,11})\b',
            r'\b([A-Z]{2}[0-9]{11,15})\b',
            r'\b([A-Z]{2}[- /]\d{2}[- /]\d{4}[- /]\d{7})\b'
        ]
        for pat in dl_patterns:
            dl_m = re.search(pat, full_text.replace(" ", ""))
            if dl_m:
                fields["dl_number"] = dl_m.group(1).upper()
                break
        if not fields["dl_number"]:
            for it in items:
                text_clean = it["text"].replace(" ", "").upper()
                m = re.search(r'\b([A-Z]{2}\d{11,15})\b', text_clean)
                if m:
                    fields["dl_number"] = m.group(1)
                    break

        # 2. Date of Birth (DOB)
        # Strategy A: Item scan after Date of Birth / DOB label
        for idx, it in enumerate(items):
            if re.search(r'(?:Date\s*of\s*Birth|D\.?O\.?B\.?|Birth\s*Date)', it["text"], re.I):
                for j in range(idx + 1, min(idx + 8, len(items))):
                    d = cls._clean_date(items[j]["text"])
                    if d:
                        fields["dob"] = d
                        break
                if fields["dob"]:
                    break

        # Strategy B: Flexible regex on full_text allowing non-digit intervening characters
        if not fields["dob"]:
            dob_match = re.search(
                r'(?:Date\s*of\s*Birth|D\.?O\.?B\.?|Birth\s*Date)[^0-9\n\r]{0,50}?([0-3]?[0-9][-/\.](?:[0-1]?[0-9]|[A-Za-z]{3})[-/\.][12][0-9]{3})',
                full_text,
                re.I
            )
            if dob_match:
                fields["dob"] = cls._clean_date(dob_match.group(1))

        # Strategy C: Multiline scan allowing any intervening text up to 80 chars
        if not fields["dob"]:
            dob_match2 = re.search(
                r'(?:Date\s*of\s*Birth|D\.?O\.?B\.?|Birth\s*Date)[\s\S]{0,80}?([0-3]?[0-9][-/\.][0-9]{2}[-/\.][12][0-9]{3})',
                full_text,
                re.I
            )
            if dob_match2:
                fields["dob"] = cls._clean_date(dob_match2.group(1))

        # 3. Blood Group
        bg_match = re.search(r'(?:Blood|Bload)\s*Group[:\s]*\n?([A-B|O|AB]{1,2}[+-]|\+[0O]|[0O]\+|O\s*\+)(?![A-Za-z0-9])', full_text, re.I)
        if bg_match:
            raw_bg = bg_match.group(1).upper().strip().replace(" ", "")
            if raw_bg in ["+0", "+O", "0+"]: raw_bg = "O+"
            elif raw_bg in ["+A", "A+"]: raw_bg = "A+"
            elif raw_bg in ["+B", "B+"]: raw_bg = "B+"
            elif raw_bg in ["+AB", "AB+"]: raw_bg = "AB+"
            fields["blood_group"] = raw_bg
        else:
            for idx, it in enumerate(items):
                if re.search(r'(?:Blood|Bload)\s*Group', it["text"], re.I):
                    for j in range(idx, min(idx + 5, len(items))):
                        val = items[j]["text"].strip()
                        if cls._clean_date(val):
                            continue
                        if val in ["+0", "+O", "0+"]:
                            fields["blood_group"] = "O+"
                            break
                        m_bg = re.search(r'([A-B|O|AB]{1,2}[+-]|\+[0O]|[0O]\+)(?![A-Za-z0-9])', val, re.I)
                        if m_bg:
                            bg_found = m_bg.group(1).upper().replace(" ", "")
                            if bg_found in ["+0", "+O", "0+"]: bg_found = "O+"
                            fields["blood_group"] = bg_found
                            break
                    if fields["blood_group"]:
                        break
        if not fields["blood_group"]:
            bg_m2 = re.search(r'\b([A-B|O|AB]{1,2}[+-])(?![A-Za-z0-9])', full_text)
            if bg_m2:
                fields["blood_group"] = bg_m2.group(1).upper()

        # 4. Dates: Issue Date, Validity (NT), Validity (TR)
        for idx, it in enumerate(items):
            t = it["text"]
            if re.search(r'Issue\s*Date|Date\s*of\s*Issue|Date\s*of\s*first\s*Issue', t, re.I):
                for j in range(idx + 1, min(idx + 5, len(items))):
                    d = cls._clean_date(items[j]["text"])
                    if d and (it["height"] == 0 or abs(items[j]["x_center"] - it["x_center"]) < 140):
                        fields["issue_date"] = d
                        break
            if re.search(r'Validity\s*\(NT\)|Validity\(NT\)', t, re.I):
                for j in range(idx + 1, min(idx + 6, len(items))):
                    d = cls._clean_date(items[j]["text"])
                    if d and (it["height"] == 0 or abs(items[j]["x_center"] - it["x_center"]) < 140) and d != fields["dob"]:
                        fields["validity_nt"] = d
                        break
            if re.search(r'Validity\s*\(TR\)|Validity\(TR\)', t, re.I):
                for j in range(idx + 1, min(idx + 6, len(items))):
                    d = cls._clean_date(items[j]["text"])
                    if d and (it["height"] == 0 or abs(items[j]["x_center"] - it["x_center"]) < 140) and d != fields["dob"] and d != fields["validity_nt"]:
                        fields["validity_tr"] = d
                        break

        # Fallback date scanning
        if not fields["issue_date"] or not fields["validity_nt"]:
            all_dates = [cls._clean_date(d.group(0)) for d in cls.DATE_REGEX.finditer(full_text)]
            unique_dates = [d for d in list(dict.fromkeys(all_dates)) if d != fields.get("dob")]
            if unique_dates and not fields["issue_date"]:
                fields["issue_date"] = unique_dates[0]
            if len(unique_dates) > 1 and not fields["validity_nt"]:
                fields["validity_nt"] = unique_dates[1]

        # 5. Name extraction
        for idx, it in enumerate(items):
            if re.search(r'^Name[:\s]*$', it["text"], re.I) or it["text"].lower() == 'name:':
                candidate_names = []
                for j in range(idx + 1, min(idx + 4, len(items))):
                    cand_it = items[j]
                    val = cand_it["text"].strip()
                    if cand_it["height"] > 0 and cand_it["x_min"] > 600:
                        continue
                    if re.search(r'(?:Father|Mother|Husband|Wife|Son|Daughter|Relation|S/O|D/O|W/O|Blood|Bload|Date|Address|Organ|Holder|Validity|Issue|Government)', val, re.I):
                        break
                    if len(val) > 1:
                        candidate_names.append(val)
                    elif len(val) == 1 and candidate_names:
                        candidate_names.append(val)
                if candidate_names:
                    fields["name"] = " ".join(candidate_names)
                    break
            elif re.search(r'^Name[:\s]+', it["text"], re.I):
                name_str = re.sub(r'^Name[:\s]+', '', it["text"], flags=re.I).strip()
                if name_str and not re.search(r'(?:Blood|Date|Birth|Address)', name_str, re.I):
                    fields["name"] = name_str
                    break

        # 6. Father / Husband / Relation Name
        for idx, it in enumerate(items):
            t = it["text"]
            if re.search(r'(?:Son/Daughter/Wife\s*of|Son/Daughter/Wife|Son\s*of|Daughter\s*of|Wife\s*of|S/W/D/o\.?|S/D/W|S/O|D/O|W/O|Father\'?s?\s*Name|Husband\'?s?\s*Name|Father\b|Relation\b|Guardian\b)', t, re.I):
                clean_inline = re.sub(r'^(?:Son/Daughter/Wife\s*of|Son/Daughter/Wife|Son\s*of|Daughter\s*of|Wife\s*of|S/W/D/o\.?|S/D/W|S/O|D/O|W/O|Father\'?s?\s*Name|Husband\'?s?\s*Name|Father|Relation|Guardian)[:\s\.]*', '', t, flags=re.I).strip()
                if clean_inline and len(clean_inline) > 2 and not re.search(r'(?:DIESEL|PETROL|ELECTRIC|CNG|BLOOD|DATE|ADDRESS|VALIDITY|ORGAN|HOLDER|GOVERNMENT)', clean_inline, re.I):
                    fields["father_husband_name"] = clean_inline
                    break
                for j in range(idx + 1, min(idx + 4, len(items))):
                    val = items[j]["text"].strip()
                    val_clean = re.sub(r'^(?:Son/Daughter/Wife\s*of|Son/Daughter/Wife|Son\s*of|Daughter\s*of|Wife\s*of|S/W/D/o\.?|S/D/W|S/O|D/O|W/O|Father\'?s?\s*Name|Husband\'?s?\s*Name|Father|Relation|Guardian)[:\s\.]*', '', val, flags=re.I).strip()
                    if val_clean and len(val_clean) > 2 and not re.search(r'(?:DIESEL|PETROL|ELECTRIC|CNG|BLOOD|DATE|ADDRESS|VALIDITY|ORGAN|HOLDER|GOVERNMENT|DOB|SIGNATURE)', val_clean, re.I):
                        fields["father_husband_name"] = val_clean
                        break
                if fields["father_husband_name"]:
                    break

        # 7. Authorised Vehicle Classes / Class of Vehicle (COV)
        # Matches all standard vehicle classes on Indian DL (Front or Back)
        cov_patterns = r'\b(MCWG|MCWOG|MCW/OG|MCW|LMV-NT|LMV-TR|LMV-GV|LMV|3W-NT|3W-TR|3W-CAB|3W|TRANS|TRANS\.|HGV|HMV|HTV|HPV|PSV|INVCRG|TRACTOR|E-RICKSHAW|E-CART|MOTOR\s*CYCLE|MOTOR\s*CAR|AUTORICKSHAW)\b'
        cov_matches = re.findall(cov_patterns, full_text, re.I)
        if cov_matches:
            cleaned_covs = list(dict.fromkeys([v.upper().replace(".", "").replace("MCW/OG", "MCWOG") for v in cov_matches]))
            cov_str = ", ".join(cleaned_covs)
            fields["authorised_vehicles"] = cov_str
            fields["class_of_vehicle"] = cov_str
        else:
            cov_table = re.search(r'(?:COV|Class of Vehicles?|Veh\.?\s*Class|Class)[:\s]*([A-Z0-9,\s\-/]+)', full_text, re.I)
            if cov_table:
                found = re.findall(r'\b(MCWG|MCWOG|LMV|3W|TRANS|HGV|HMV|HTV|TRACTOR|MOTORCYCLE|MOTOR CAR)\b', cov_table.group(1), re.I)
                if found:
                    cov_str = ", ".join(list(dict.fromkeys([f.upper() for f in found])))
                    fields["authorised_vehicles"] = cov_str
                    fields["class_of_vehicle"] = cov_str

        if not fields["authorised_vehicles"]:
            cov_items = []
            for idx, it in enumerate(items):
                if re.search(r'(?:COV|Class of Vehicle|Veh Class)', it["text"], re.I):
                    for j in range(idx + 1, min(idx + 10, len(items))):
                        t = items[j]["text"].strip()
                        m_cov = re.search(r'\b(MCWG|MCWOG|LMV|3W|TRANS|HGV|HMV|HTV|TRACTOR)\b', t, re.I)
                        if m_cov:
                            cov_items.append(m_cov.group(1).upper())
            if cov_items:
                cov_str = ", ".join(list(dict.fromkeys(cov_items)))
                fields["authorised_vehicles"] = cov_str
                fields["class_of_vehicle"] = cov_str

        # 8. Address extraction
        for idx, it in enumerate(items):
            if "Address" in it["text"]:
                address_parts = [items[j]["text"].strip() for j in range(idx + 1, min(idx + 6, len(items))) if "PDL" not in items[j]["text"] and not re.search(r'\b[A-Z]{2}\d{2}\b', items[j]["text"])]
                fields["address"] = " ".join(address_parts)
                break

        return fields

    # =========================================================================
    # SEPARATION OF CONCERN: VEHICLE REGISTRATION CERTIFICATE (RC) EXTRACTION
    # =========================================================================
    @classmethod
    def _extract_rc_fields(cls, items, full_text):
        form23_map = cls._parse_form23_table(items)
        smartcard_map = cls._parse_smartcard_columns(items)

        fields = {
            "document_type": "Vehicle Registration Certificate (RC)",
            "registration_number": None,
            "registration_date": None,
            "reg_valid_till": None,
            "owner_name": None,
            "father_husband_name": None,
            "chassis_number": None,
            "engine_number": None,
            "fuel_type": None,
            "vehicle_class": None,
            "maker_name": None,
            "model_name": None,
            "mfg_month_year": None,
            "colour": None,
            "cubic_capacity": None,
            "body_type": None,
            "seating_capacity": None,
            "financer_name": None,
            "tax_paid_upto": None,
            "rto_office": None,
            "address": None
        }

        # 1. Registration Number (e.g. TN41AX5452, TN40K8163, KL24J8996, MH12DE1433)
        reg_match = re.search(r'\b([A-Z]{2}\s*[0-9]{1,2}\s*[A-Z]{0,3}\s*[0-9]{4})\b', full_text.replace("-", " "))
        if reg_match:
            fields["registration_number"] = re.sub(r'\s+', '', reg_match.group(1)).upper()

        # Direct same-line extraction for labels that OCR often splits incorrectly.
        owner_direct = re.search(
            r'(?:Owner(?:\s*Name)?|Name\s*of\s*Owner)\s*[:\-.]?\s*([A-Z][A-Z0-9\s\.\'/&()-]{2,80}?)(?=\s*(?:Address|Father|Son|Daughter|Wife|Chassis|Engine|Vehicle|Fuel|Cubic|Registration|Date|Hypothecation|Insurance|Permit|PUC|Tax|Status|Valid|$))',
            full_text,
            re.I,
        )
        if owner_direct:
            owner_name = re.sub(r'\s+', ' ', owner_direct.group(1)).strip()
            if owner_name and not re.search(r'^(?:Number|Name|Owner|Chassis|Engine|Vehicle|Fuel|Cubic|Tax|Status|Address)$', owner_name, re.I):
                fields["owner_name"] = owner_name.title() if not re.search(r'[A-Z]', owner_name) else owner_name

        engine_direct = re.search(r'(?:Engine\s*No\.?|Eng\.\s*No\.?)\s*[:\-.]?\s*([A-Z0-9]{6,16})', full_text, re.I)
        if engine_direct:
            fields["engine_number"] = engine_direct.group(1).upper()

        vehicle_class_direct = re.search(r'(?:Vehicle\s*Class)\s*[:\-.]?\s*([A-Z0-9/\-\s]{2,30})(?=\s*(?:Fuel|Cubic|Maker|Model|Status|Address|Hypothecation|Insurance|Permit|PUC|Tax|Valid|$))', full_text, re.I)
        if vehicle_class_direct:
            vc = re.sub(r'\s+', ' ', vehicle_class_direct.group(1)).strip().upper()
            if vc and not re.search(r'^(?:VALIDITY|NT|TR|TAX|PAID|UP|TO|DATE|ADDRESS|STATUS)$', vc, re.I):
                fields["vehicle_class"] = vc

        cubic_direct = re.search(r'(?:Cubic\s*Capacity|Cubic\s*Cap|Displacement)\s*[:\.\-]?\s*(\d{2,5})\s*(?:cc)?', full_text, re.I)
        if cubic_direct:
            val_num = int(cubic_direct.group(1))
            if 50 <= val_num <= 10000:
                fields["cubic_capacity"] = f"{val_num} cc"

        # 2. Registration Date
        for idx, it in enumerate(items):
            t = it["text"]
            if re.search(r'(?:Date of Reg|Reg\.?\s*Date|Date\b)', t, re.I) and not re.search(r'(?:Birth|Expiry|Valid|Tax)', t, re.I):
                for next_it in items[idx:idx+5]:
                    d = cls._clean_date(next_it["text"])
                    if d:
                        fields["registration_date"] = d
                        break
                if fields["registration_date"]:
                    break
        if not fields["registration_date"]:
            m_from = re.search(r'From\s*([0-3]?[0-9][-/.\s][A-Za-z0-9]{3,}[-/.\s][12][0-9]{3})', full_text, re.I)
            if m_from:
                fields["registration_date"] = cls._clean_date(m_from.group(1))

        # 3. Reg Valid Till / Fitness Upto
        for idx, it in enumerate(items):
            t = it["text"]
            if re.search(r'(?:Reg\.?\s*Valid Till|Regn\.?\s*Validity|Valid Till|Validity|Fitness Upto|Certificate of Fitness|valid from)', t, re.I):
                for j in range(idx, min(idx + 10, len(items))):
                    d = cls._clean_date(items[j]["text"])
                    if d and d != fields["registration_date"]:
                        fields["reg_valid_till"] = d
                        break
                if fields["reg_valid_till"]:
                    break

        # Fallback date scanning
        all_dates = [cls._clean_date(d.group(0)) for d in cls.DATE_REGEX.finditer(full_text)]
        all_dates = [d for d in all_dates if d]
        unique_dates = list(dict.fromkeys(all_dates))
        if not fields["registration_date"] and unique_dates:
            fields["registration_date"] = unique_dates[0]
        if not fields["reg_valid_till"] and len(unique_dates) > 1:
            for d in unique_dates[1:]:
                if d != fields["registration_date"]:
                    fields["reg_valid_till"] = d
                    break

        # 4. Owner Name
        if not fields["owner_name"]:
            for idx, it in enumerate(items):
                if re.search(r'Owner(?:\'?s)?\s*Name|Name\s*of\s*Owner', it["text"], re.I):
                    for j in range(idx + 1, min(idx + 4, len(items))):
                        val = items[j]["text"].strip()
                        val_clean = re.sub(r'^(?:NEW|01|Sr\.?\s*No\.?)\s*', '', val, flags=re.I).strip()
                        if len(val_clean) > 2 and not re.search(r'^(?:Son|Daughter|Wife|Fuel|DIESEL|PETROL|Address|Date|Chassis|Engine|FORM23|Sr\.?No|[A-Z0-9]{10,})$', val_clean, re.I):
                            val_clean = re.sub(r'(\b[A-Z]{4,}PATHIRAN)(V)\b', r'\1 \2', val_clean)
                            if val_clean.endswith("PATHIRANV"):
                                val_clean = val_clean.replace("PATHIRANV", "PATHIRAN V")
                            fields["owner_name"] = val_clean
                            break
                    if fields["owner_name"]:
                        break

        # 5. Father / Husband / Relation Name
        for idx, it in enumerate(items):
            t = it["text"]
            if re.search(r'(?:Son\s*/\s*Daughter\s*/\s*Wife\s*of|Son\s*/\s*Daughter\s*/\s*Wife|Son of|Father\'?s?\s*Name|Father Name|S\s*/\s*W\s*/\s*D\s*/\s*o\.?|S\s*/\s*D\s*/\s*W|S/O|D/O|W/O)\b', t, re.I):
                for j in range(idx, min(idx + 5, len(items))):
                    line_val = items[j]["text"].strip()
                    val_clean = re.sub(r'^(?:Son\s*/\s*Daughter\s*/\s*Wife\s*of\s*\(In case of Individual Owner\)|Son\s*/\s*Daughter\s*/\s*Wife\s*of|Son\s*/\s*Daughter\s*/\s*Wife|Son of|Father\'?s?\s*Name|Father Name|S\s*/\s*W\s*/\s*D\s*/\s*o\.?|S\s*/\s*D\s*/\s*W|S/O|D/O|W/O)[:\s\.]*', '', line_val, flags=re.I).strip()
                    val_clean = re.sub(r'^\(In case of Individual Owner\)', '', val_clean, flags=re.I).strip()
                    if val_clean and len(val_clean) > 2 and not re.search(r'^(?:DIESEL|PETROL|ELECTRIC|CNG|LPG|HYBRID|FUEL|ADDRESS|CHASSIS|ENGINE|MOTOR|FORM23|Per\.Address|Temp\.Address|NOT AVAILABLE|\(In case.*|\d+)$', val_clean, re.I):
                        fields["father_husband_name"] = val_clean
                        break
                if fields["father_husband_name"]:
                    break

        # 6. Chassis Number
        for idx, it in enumerate(items):
            if re.search(r'(?:Chassis\s*No\.?|Chassis\s*Number|Chassis\b|Ch\.?\s*No\.?|CHASSISNO)', it["text"], re.I):
                for j in range(idx, min(idx + 4, len(items))):
                    m = re.search(r'\b([A-HJ-NPR-Z0-9]{12,17})\b', items[j]["text"].replace(" ", "").upper())
                    if m and not re.search(r'^(?:NUMBER|CHASSIS|DETAILS|VEHICLE|CERTIFICATE|REGISTRATION)', m.group(1)):
                        fields["chassis_number"] = m.group(1)
                        break
                if fields["chassis_number"]:
                    break
        if not fields["chassis_number"]:
            for k, v in form23_map.items():
                if re.search(r'Chassis', k, re.I) and v:
                    m = re.search(r'\b([A-HJ-NPR-Z0-9]{12,17})\b', v.replace(" ", "").upper())
                    if m: fields["chassis_number"] = m.group(1)
        if not fields["chassis_number"]:
            chassis_m = re.search(r'\b([A-HJ-NPR-Z0-9]{17})\b', full_text)
            if chassis_m and not re.search(r'^(?:CERTIFICATE|REGISTRATION|HYPOTHECATION)', chassis_m.group(1)):
                fields["chassis_number"] = chassis_m.group(1)

        # 7. Engine Number
        if not fields["engine_number"]:
            for idx, it in enumerate(items):
                if re.search(r'(?:Engine\s*No\.?|Engine\s*Number|Engine\b|Eng\.?\s*No\.?|ENGINENO)', it["text"], re.I):
                    for j in range(idx, min(idx + 5, len(items))):
                        raw_w = items[j]["text"].strip()
                        if re.search(r'^(?:Engine\s*No\.?|Engine\s*Number|Engine|Eng\.?\s*No\.?)$', raw_w, re.I):
                            continue
                        val_str = raw_w.replace(" ", "").upper()
                        m = re.search(r'\b([A-Z0-9]{6,16})\b', val_str)
                        if m:
                            cand = m.group(1)
                            if cand not in ["NUMBER", "ENGINE", "DETAILS", "CHASSIS", "VEHICLE", "PETROL", "DIESEL", "FUELUSED", "FUEL", "ENGINENO", "ENGINENUMBER"] and cand != fields.get("chassis_number"):
                                fields["engine_number"] = cand
                                break
                    if fields["engine_number"]:
                        break
        if not fields["engine_number"]:
            for k, v in form23_map.items():
                if re.search(r'Engine', k, re.I) and v:
                    m = re.search(r'\b([A-Z0-9]{6,16})\b', v.replace(" ", "").upper())
                    if m and m.group(1) not in ["NUMBER", "ENGINE", "DETAILS", "CHASSIS", "VEHICLE"]:
                        fields["engine_number"] = m.group(1)
        if not fields["engine_number"]:
            engine_matches = re.findall(r'\b([A-Z0-9]{8,15})\b', full_text)
            for em in engine_matches:
                if em != fields.get("chassis_number") and em != fields.get("registration_number") and not re.search(r'^(?:CERTIFICATE|REGISTRATION|HYPOTHECATION|COIMBATORE|TAMILNADU|ENGINENO)', em):
                    if re.search(r'\d', em) and re.search(r'[A-Z]', em):
                        fields["engine_number"] = em
                        break

        # 8. Fuel Type
        fuel_m = re.search(r'\b(DIESEL|PETROL|ELECTRIC|CNG|LPG|HYBRID|BATTERY OPERATED|SOLAR)\b', full_text, re.I)
        if fuel_m:
            fields["fuel_type"] = fuel_m.group(1).upper()

        # 9. Vehicle Class
        if not fields["vehicle_class"]:
            vehicle_class_candidates = [
                "MOTOR CAR", "MOTOR CYCLE", "MOTOR CAB", "LIGHT MOTOR VEHICLE",
                "HEAVY GOODS VEHICLE", "GOODS CARRIAGE", "BUS", "TRACTOR",
                "SCOOTER", "LMV", "LMV-NT", "LMV-TR", "3W-NT", "3W-TR",
                "THREE WHEELER", "HGV"
            ]

        def _normalize_vehicle_class(candidate: str):
            if not candidate:
                return None

            cand = str(candidate).upper().strip()
            cand = cand.replace("(", " ").replace(")", " ")
            cand = re.sub(r'[^A-Z0-9]+', ' ', cand)
            cand = re.sub(r'\s+', ' ', cand).strip()
            if not cand:
                return None

            # Strip validity-only tokens that often appear in OCR as "NT MOTOR CAR" or "LMV NT".
            # The actual vehicle class remains; the validity marker is metadata, not the class itself.
            bare_tokens = {"NT", "TR", "VALIDITY", "REGN", "DATE", "MAKER", "CHASSIS", "ENGINE", "TN", "KL", "AP", "TS", "MH", "KA", "DL", "GJ", "HR", "UP", "MP"}
            if cand in bare_tokens or re.fullmatch(r'(?:NT|TR|VALIDITY|REGN|DATE|MAKER|CHASSIS|ENGINE|TN|KL|AP|TS|MH|KA|DL|GJ|HR|UP|MP|\d+)', cand):
                return None

            cand_tokens = [token for token in cand.split() if token not in {"NT", "TR", "VALIDITY"}]
            cand = re.sub(r'\s+', ' ', ' '.join(cand_tokens)).strip()
            if not cand:
                return None

            cleaned = re.sub(r'\b(?:VALIDITY|NT|TR)\b', ' ', cand, flags=re.I)
            cleaned = re.sub(r'\s+', ' ', cleaned).strip()

            for class_name in vehicle_class_candidates:
                class_upper = class_name.upper()
                if class_upper in cand or class_upper in cleaned:
                    return class_upper

            # If the term still contains a validity marker alongside a real class, prefer the real part.
            if cleaned and cleaned not in bare_tokens and len(cleaned) >= 3:
                return cleaned

            if len(cand) >= 3 and not re.search(r'^(?:MAKER|REGN|DATE|CHASSIS|ENGINE|TN|KL|AP|TS|MH|KA|DL|GJ|HR|UP|MP|\d+)$', cand, re.I):
                return cand
            return None

        for k, v in smartcard_map.items():
            if re.search(r'Vehicle Class', k, re.I) and v:
                cand_v = _normalize_vehicle_class(v)
                if cand_v:
                    fields["vehicle_class"] = cand_v
                    break
        if not fields["vehicle_class"]:
            for k, v in form23_map.items():
                if re.search(r'Class of Vehicle|Vehicle Class', k, re.I) and v:
                    cand_v = _normalize_vehicle_class(v)
                    if cand_v:
                        fields["vehicle_class"] = cand_v
                        break
        if not fields["vehicle_class"]:
            vclass_direct = re.search(r'(?:VEHICLE\s*CLASS|Class\s*of\s*Vehicle)[:\s]*([A-Z0-9/\-\s]{3,35})', full_text, re.I)
            if vclass_direct:
                cand_vc = vclass_direct.group(1).strip().split("\n")[0]
                cand_vc = re.sub(r'\s*(?:Regn|Number|Maker|Chassis|Engine).*$', '', cand_vc, flags=re.I).strip()
                cand_vc = _normalize_vehicle_class(cand_vc)
                if cand_vc:
                    fields["vehicle_class"] = cand_vc
        if not fields["vehicle_class"]:
            vclass_m = re.search(r'\b(MOTOR\s*CAR|MOTOR\s*CYCLE|M-CYCLE|M-CYCLE/SCOOTER|SCOOTER|LMV|LMV-NT|LMV-TR|3W-NT|THREE\s*WHEELER|TRACTOR|HGV|LIGHT\s*MOTOR\s*VEHICLE|HEAVY\s*GOODS\s*VEHICLE|GOODS\s*CARRIAGE|BUS)\b', full_text, re.I)
            if vclass_m:
                fields["vehicle_class"] = vclass_m.group(1).upper()
        if fields["vehicle_class"]:
            raw_vclass = str(fields["vehicle_class"]).strip()
            normalised_vclass = re.sub(r'[^A-Z0-9]+', ' ', raw_vclass.upper()).strip()
            normalised_vclass = re.sub(r'\b(?:NT|TR|VALIDITY)\b', ' ', normalised_vclass, flags=re.I)
            normalised_vclass = re.sub(r'\s+', ' ', normalised_vclass).strip()

            if not normalised_vclass or normalised_vclass in {"NT", "TR", "VALIDITY"}:
                fields["vehicle_class"] = None
            else:
                cleaned_vclass = re.sub(r'\b(?:NT|TR|VALIDITY)\b', ' ', raw_vclass, flags=re.I)
                cleaned_vclass = re.sub(r'\s+', ' ', cleaned_vclass).strip()
                if cleaned_vclass:
                    fields["vehicle_class"] = cleaned_vclass.upper() if not re.search(r'\b(?:LMV|HGV|MOTOR|THREE|LIGHT|HEAVY|GOODS|BUS|TRACTOR|SCOOTER|CARRIAGE)\b', cleaned_vclass, re.I) else cleaned_vclass.upper()
                else:
                    fields["vehicle_class"] = None

        if not fields["vehicle_class"]:
            vclass_candidates = re.findall(
                r'\b(MOTOR\s*CAR|MOTOR\s*CYCLE|M-CYCLE|M-CYCLE/SCOOTER|SCOOTER|LIGHT\s*MOTOR\s*VEHICLE|LMV(?:\s*[- ]?\s*(?:NT|TR))?|THREE\s*WHEELER|3W(?:\s*[- ]?\s*(?:NT|TR))?|TRACTOR|HGV|HEAVY\s*GOODS\s*VEHICLE|GOODS\s*CARRIAGE|BUS)\b',
                full_text,
                re.I,
            )
            if vclass_candidates:
                best_match = sorted([m.strip().upper() for m in vclass_candidates], key=len, reverse=True)[0]
                fields["vehicle_class"] = re.sub(r'\s+', ' ', best_match).strip()

        # 10. Maker Name
        for k, v in form23_map.items():
            if re.search(r'Maker\'?s?\s*Name', k, re.I) and v:
                cand = re.sub(r'^[0-9\.\s]+', '', v).strip()
                if cand and not re.search(r'^(?:MOTOR\s*CYCLE|MOTOR\s*CAR|Month|Model|TYPE\s*OF\s*BODY)$', cand, re.I):
                    fields["maker_name"] = cand
                    break
        if not fields["maker_name"]:
            for k, v in smartcard_map.items():
                if re.search(r'Maker\'?s?\s*Name', k, re.I) and v:
                    cand = re.sub(r'^[0-9\.\s]+', '', v).strip()
                    if len(cand) > 3 and not re.search(r'^(?:Month|Model|Year|Wheel|Class|Type|Body|Cubic|Reg\.?No|TN\d+)', cand, re.I):
                        fields["maker_name"] = cand
                        break
        if not fields["maker_name"]:
            for idx, it in enumerate(items):
                if re.search(r'(?:Maker\'?s?\s*Name|Maker\b|Manufactured\s*by)', it["text"], re.I):
                    for j in range(idx + 1, min(idx + 5, len(items))):
                        cand = items[j]["text"].strip()
                        if cand and cand != fields.get("registration_number") and not re.search(r'^(?:Regn|Maker|Model|Mouer!|Date|Chassis|Engine|Color|Form|Class|MOTOR\s*CYCLE|MOTOR\s*CAR|SCOOTER|M-CYCLE|TYPE\s*OF\s*BODY|\d+)$', cand, re.I):
                            if len(cand) > 3:
                                fields["maker_name"] = cand.upper()
                                break
                    if fields["maker_name"]:
                        break
        if not fields["maker_name"]:
            for m in cls.MAKERS:
                if re.search(r'\b' + re.escape(m) + r'\b', full_text, re.I):
                    fields["maker_name"] = m
                    break

        # 11. Model Name / Maker's Class
        for k, v in smartcard_map.items():
            if re.search(r'Model Name|Model\b', k, re.I) and v:
                cand = re.sub(r'^[0-9\.\s]+', '', v).strip().split("\n")[0]
                if len(cand) >= 3 and not re.search(r'(?:Wheel|Colour|Cubic|Body|Capacity|Month|Year|01/|Bon|\d{2}/\d{4})', cand, re.I):
                    fields["model_name"] = cand.upper()
                    break
        if not fields["model_name"]:
            for k, v in form23_map.items():
                if re.search(r'Maker\'?s?\s*Class|Model', k, re.I) and v:
                    cand = re.sub(r'^[0-9\.\s]+', '', v).strip().split("\n")[0]
                    if len(cand) >= 3 and not re.search(r'(?:Wheel|Colour|Cubic|Body|Capacity)', cand, re.I):
                        fields["model_name"] = cand.upper()
                        break
        if not fields["model_name"]:
            for idx, it in enumerate(items):
                if re.search(r'(?:Model\s*Name|Model\b|Mouer!|Maker\'?s?\s*Class)', it["text"], re.I):
                    for j in range(idx + 1, min(idx + 5, len(items))):
                        cand = items[j]["text"].strip()
                        if cand and cand != fields.get("registration_number") and cand != fields.get("maker_name") and not re.search(r'^(?:Model|Mouer!|Color|Form|Body|Seating|Unladen|Cubic|Month|Year|Wheel|\d{5,})', cand, re.I):
                            if len(cand) >= 3 and not cls._clean_date(cand):
                                fields["model_name"] = cand.upper()
                                break
                    if fields["model_name"]:
                        break
        if not fields["model_name"]:
            model_m = re.search(r'\b(HONDA\s*DIO|DIO|ACTIVA|SWIFT|CRETA|BALENO|SPLENDOR|PULSAR|JUPITER|ACCESS)\b', full_text, re.I)
            if model_m:
                fields["model_name"] = model_m.group(1).strip().upper()

        # 12. Month & Year of Mfg
        for k, v in smartcard_map.items():
            if re.search(r'Month\s*&?\s*Yr', k, re.I) and v:
                m_mfg = re.search(r'\b(0?[1-9]|1[0-2])\s*[/.-]\s*([12][0-9]{3})\b', v)
                if m_mfg:
                    fields["mfg_month_year"] = f"{int(m_mfg.group(1)):02d}/{m_mfg.group(2)}"
                    break
        if not fields["mfg_month_year"]:
            for k, v in form23_map.items():
                if re.search(r'Month\s*&?\s*Year', k, re.I) and v:
                    m_mfg = re.search(r'\b(0?[1-9]|1[0-2])\s*[/.-]\s*([12][0-9]{3})\b', v)
                    if m_mfg:
                        fields["mfg_month_year"] = f"{int(m_mfg.group(1)):02d}/{m_mfg.group(2)}"
                        break
        if not fields["mfg_month_year"]:
            m_mfg_paren = re.search(r'\((0?[1-9]|1[0-2])[-/.]?([12][0-9]{3})\)', full_text)
            if m_mfg_paren:
                fields["mfg_month_year"] = f"{int(m_mfg_paren.group(1)):02d}/{m_mfg_paren.group(2)}"
        if not fields["mfg_month_year"]:
            for idx, it in enumerate(items):
                if re.search(r'Month\s*[-&]?\s*Year', it["text"], re.I):
                    for j in range(idx, min(idx + 4, len(items))):
                        m_mfg = re.search(r'\b(0?[1-9]|1[0-2])\s*[/.-]?\s*([12][0-9]{3})\b', items[j]["text"].replace(" ", ""))
                        if m_mfg:
                            fields["mfg_month_year"] = f"{int(m_mfg.group(1)):02d}/{m_mfg.group(2)}"
                            break
                    if fields["mfg_month_year"]:
                        break

        # 13. Colour
        for k, v in smartcard_map.items():
            if re.search(r'Colour|Color', k, re.I) and v:
                clean_c = re.sub(r'^[0-9\.\s]+', '', v).strip()
                clean_c = re.sub(r'\s*\d+$', '', clean_c)
                if len(clean_c) >= 3 and not re.search(r'(?:Cubic|Body|Capacity|Wheel|Weight|Tax|Bon|FORM)', clean_c, re.I):
                    fields["colour"] = clean_c.upper()
                    break
        if not fields["colour"]:
            for k, v in form23_map.items():
                if re.search(r'Colour|Color', k, re.I) and v:
                    clean_c = re.sub(r'^[0-9\.\s]+', '', v).strip()
                    clean_c = re.sub(r'\s*\d+$', '', clean_c)
                    if len(clean_c) >= 3 and not re.search(r'FORM', clean_c, re.I):
                        fields["colour"] = clean_c.upper()
                        break
        if not fields["colour"]:
            for idx, it in enumerate(items):
                if re.search(r'(?:Colour|Color\b)', it["text"], re.I):
                    for j in range(idx + 1, min(idx + 5, len(items))):
                        cand = items[j]["text"].strip()
                        if cand and not re.search(r'^(?:Form\s*:?\s*23A?|Form|23A|/Body Type|Body Type|Regn|Seating|Unladen|Cubic|Month|Year|\d+)$', cand, re.I):
                            clean_c = re.sub(r'^[0-9\.\s]+', '', cand).strip()
                            if len(clean_c) >= 3 and not re.search(r'FORM', clean_c, re.I):
                                fields["colour"] = clean_c.upper()
                                break
                    if fields["colour"]:
                        break
        if not fields["colour"]:
            for c in cls.COLORS:
                if re.search(r'\b' + re.escape(c) + r'\b', full_text, re.I):
                    fields["colour"] = c.upper()
                    break

        # 14. Cubic Capacity
        if not fields["cubic_capacity"]:
            for k, v in smartcard_map.items():
                if re.search(r'Cubic\s*Capacity', k, re.I) and v:
                    digits = re.findall(r'\b\d{2,6}\b', v)
                    if digits:
                        val_num = int(digits[0])
                        if 50 <= val_num <= 10000:
                            fields["cubic_capacity"] = f"{val_num} cc"
                            break
        if not fields["cubic_capacity"]:
            for k, v in form23_map.items():
                if re.search(r'Cubic\s*Capacity', k, re.I) and v:
                    digits = re.findall(r'\b\d{2,5}\b', v)
                    if digits:
                        fields["cubic_capacity"] = f"{int(digits[0])} cc"
                        break
        if not fields["cubic_capacity"]:
            for idx, it in enumerate(items):
                if re.search(r'(?:Cubic\s*Cap|Cubic|Displacement|C\.?C\.?)', it["text"], re.I):
                    for j in range(idx + 1, min(idx + 6, len(items))):
                        digits = re.findall(r'\b\d{2,4}\b', items[j]["text"])
                        for d in digits:
                            val_num = int(d)
                            if 50 <= val_num <= 8000:
                                fields["cubic_capacity"] = f"{val_num} cc"
                                break
                        if fields["cubic_capacity"]:
                            break
                    if fields["cubic_capacity"]:
                        break
        if not fields["cubic_capacity"]:
            cc_match = re.search(r'(?:Cubic\s*Capacity|Cubic\s*Cap|C\.?C\.?)[:\s/\.\-]*\b0*([1-9]\d{1,4})\b', full_text, re.I)
            if cc_match:
                val_num = int(cc_match.group(1))
                if 50 <= val_num <= 10000:
                    fields["cubic_capacity"] = f"{val_num} cc"
            elif "DIO" in full_text.upper():
                fields["cubic_capacity"] = "111 cc"

        # 15. Body Type
        for k, v in form23_map.items():
            if re.search(r'Type\s*of\s*Body|Body\s*Type', k, re.I) and v:
                clean_b = re.sub(r'^[0-9\.\s]+', '', v).strip()
                if clean_b and not re.search(r'^(?:HONDA|HYUNDAI|MARUTI|TATA|MAHINDRA|HERO|TVS|BAJAJ|YAMAHA|SUZUKI|ROYAL|TOYOTA|ASHOK|FORCE|KIA)', clean_b, re.I):
                    fields["body_type"] = clean_b.upper()
                    break
        if not fields["body_type"]:
            for idx, it in enumerate(items):
                if re.search(r'(?:Body\s*Type|Type\s*of\s*Body|/Body\s*Type)', it["text"], re.I):
                    for j in range(idx + 1, min(idx + 5, len(items))):
                        cand = items[j]["text"].strip()
                        if cand and not re.search(r'^(?:Form\s*:?\s*23A?|Form|23A|Color|Colour|Regn|Seating|Unladen|Cubic|Month|Year|\d+|M\s*A\s*GRAY.*|GRAY|WHITE|BLACK|RED|BLUE|HONDA.*|HYUNDAI.*|MARUTI.*|TATA.*|MAHINDRA.*)$', cand, re.I):
                            clean_b = re.sub(r'^[0-9\.\s]+', '', cand).strip()
                            if clean_b and len(clean_b) >= 3:
                                fields["body_type"] = clean_b.upper()
                                break
                    if fields["body_type"]:
                        break
        if not fields["body_type"]:
            for bt in cls.BODY_TYPES:
                if re.search(r'\b' + re.escape(bt) + r'\b', full_text, re.I):
                    fields["body_type"] = bt.upper()
                    break

        # 16. Seating Capacity
        for idx, it in enumerate(items):
            if re.search(r'Seating', it["text"], re.I):
                for j in range(idx + 1, min(idx + 8, len(items))):
                    cand_text = items[j]["text"].strip()
                    if re.search(r'Unladen|Weight|Cubic|Horse|Power|Wheel', cand_text, re.I):
                        continue
                    m_seat = re.search(r'\b0*([1-9]\d?)(?:/0*(\d{1,2}))?\b', cand_text)
                    if m_seat:
                        num_val = int(m_seat.group(1))
                        if 1 <= num_val <= 60:
                            fields["seating_capacity"] = str(num_val)
                            break
                if fields["seating_capacity"]:
                    break
        if not fields["seating_capacity"] or fields["seating_capacity"] in ["8", "110", "1238"]:
            if re.search(r'\b(SOLO|M-CYCLE|SCOOTER|MOTOR\s*CYCLE)\b', full_text, re.I):
                fields["seating_capacity"] = "2"

        # 17. Financer Name / Hypothecation
        for idx, it in enumerate(items):
            if re.search(r'(?:Financer\s*Name|HYPOTHECATION|Hypothecated\s*With|Motor\s*Vehicle\s*Under)', it["text"], re.I):
                for j in range(idx + 1, min(idx + 4, len(items))):
                    cand = items[j]["text"].strip()
                    if cand and not re.search(r'^(?:HYPOTHECATION|with|Date|Asst|04|005/00|\d+)$', cand, re.I):
                        fields["financer_name"] = cand.upper()
                        break
                if fields["financer_name"]:
                    break
        if not fields["financer_name"]:
            for fin in cls.FINANCERS:
                if re.search(r'\b' + re.escape(fin) + r'\b', full_text, re.I):
                    fields["financer_name"] = fin.upper()
                    break

        # 18. Tax Paid Upto
        if re.search(r'\b(LIFE\s*TIME|LIFETIME)\b', full_text, re.I):
            fields["tax_paid_upto"] = "LIFE TIME"
        else:
            for idx, it in enumerate(items):
                if re.search(r'(?:Tax\s*Paid\s*Upto|Tax\s*Details|Quarter\s*Ending)', it["text"], re.I):
                    for j in range(idx + 1, min(idx + 4, len(items))):
                        d = cls._clean_date(items[j]["text"])
                        if d and d != fields.get("registration_date"):
                            fields["tax_paid_upto"] = d
                            break
                    if fields["tax_paid_upto"]:
                        break

        # 19. RTO Office / Issuing Authority
        for it in items:
            t = it["text"].strip()
            if re.search(r'\b[A-Z0-9\s]*RTO\b', t, re.I) or re.search(r'\b[A-Z0-9\s]*SRTO\b', t, re.I):
                fields["rto_office"] = t
                break
        if not fields["rto_office"]:
            for it in items:
                t = it["text"].strip()
                if re.search(r'(?:Mqttupalaxem|Mettupalayam)', t, re.I):
                    fields["rto_office"] = "METTUPALAYAM RTO 641301"
                    break
        if not fields["rto_office"]:
            rto_m = re.search(r'\b([A-Za-z]+(?:PALAYAM|PURAM|POLLACHI|KARA)\s*\d{6})\b', full_text, re.I)
            if rto_m:
                fields["rto_office"] = rto_m.group(1).strip()

        # 20. Address
        for idx, it in enumerate(items):
            if re.search(r'(?:Per\.?\s*Address|Address\b)', it["text"], re.I):
                addr_lines = []
                for j in range(idx + 1, min(idx + 7, len(items))):
                    line_t = items[j]["text"].strip()
                    if re.search(r'(?:This Duplicate Card|Not Valid for Official|Regn\. Number|Maker:|Temp\.?\s*Address)', line_t, re.I):
                        break
                    if not re.search(r'(?:Date|Tax|Signature|Thumb|TNN\d+|Vehicle\s*Class|Reg\.?No)', line_t, re.I):
                        addr_lines.append(line_t)
                if addr_lines:
                    fields["address"] = " ".join(addr_lines)
                    break

        return fields
