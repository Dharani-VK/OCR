import os
from paddleocr import PaddleOCR

class OCRService:
    def __init__(self, lang='en', use_angle_cls=True):
        try:
            self.ocr = PaddleOCR(use_angle_cls=use_angle_cls, lang=lang, show_log=False)
        except (TypeError, ValueError):
            self.ocr = PaddleOCR(use_angle_cls=use_angle_cls, lang=lang)

    def extract_text(self, image_path: str):
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")

        results = self.ocr.ocr(image_path, cls=True)
        extracted_data = []

        if results and results[0]:
            for line in results[0]:
                box = line[0]
                text, confidence = line[1][0], line[1][1]
                extracted_data.append({
                    "box": box,
                    "text": text,
                    "confidence": float(confidence)
                })

        return extracted_data
