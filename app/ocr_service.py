import os
import threading

# Disable MKLDNN / PIR backend optimizations that crash on Linux CPU runner
os.environ["FLAGS_use_mkldnn"] = "0"
os.environ["FLAGS_enable_pir_api"] = "0"
os.environ["PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT"] = "0"
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"

try:
    import paddle
    import paddle.inference as inference
    from paddleocr import PaddleOCR
    PADDLE_AVAILABLE = True
except Exception:
    PADDLE_AVAILABLE = False

try:
    import pytesseract
    from PIL import Image
    PYTESSERACT_AVAILABLE = True
except Exception:
    PYTESSERACT_AVAILABLE = False


class OCRService:
    def __init__(self, lang='en', use_angle_cls=False):
        self.lang = lang
        self.use_angle_cls = use_angle_cls
        self.lock = threading.Lock()
        self.ocr = None
        self.use_paddle = False
        self._init_ocr()

    def _patch_predictor_no_ir(self, predictor_obj, model_dir):
        """Fix OneDNN fused operator bug on CPU by disabling faulty IR optimizations."""
        if not predictor_obj or not model_dir:
            return
        try:
            model_file = os.path.join(model_dir, "inference.pdmodel")
            params_file = os.path.join(model_dir, "inference.pdiparams")
            if not os.path.exists(model_file):
                model_file = os.path.join(model_dir, "model.pdmodel")
            if not os.path.exists(params_file):
                params_file = os.path.join(model_dir, "model.pdiparams")

            if os.path.exists(model_file) and os.path.exists(params_file):
                config = inference.Config(model_file, params_file)
                config.disable_gpu()
                config.disable_glog_info()
                config.switch_ir_optim(False)
                config.switch_use_feed_fetch_ops(False)
                predictor_obj.predictor = inference.create_predictor(config)
                predictor_obj.input_tensor = predictor_obj.predictor.get_input_handle(predictor_obj.predictor.get_input_names()[0])
                predictor_obj.output_tensors = [predictor_obj.predictor.get_output_handle(name) for name in predictor_obj.predictor.get_output_names()]
        except Exception as e:
            print(f"[Warning] Failed to patch predictor with no IR optim: {e}")

    def _init_ocr(self):
        # Prefer PaddleOCR if available, otherwise fall back to pytesseract when possible
        if PADDLE_AVAILABLE:
            try:
                self.ocr = PaddleOCR(use_angle_cls=self.use_angle_cls, lang=self.lang, show_log=False, enable_mkldnn=False, use_gpu=False)
                self.use_paddle = True
            except (TypeError, ValueError):
                try:
                    self.ocr = PaddleOCR(use_angle_cls=self.use_angle_cls, lang=self.lang, enable_mkldnn=False, use_gpu=False)
                    self.use_paddle = True
                except (TypeError, ValueError):
                    self.ocr = PaddleOCR(use_angle_cls=self.use_angle_cls, lang=self.lang)
                    self.use_paddle = True

            # Apply CPU OneDNN fix to sub-models
            if hasattr(self.ocr, 'text_detector') and hasattr(self.ocr, 'args') and hasattr(self.ocr.args, 'det_model_dir'):
                self._patch_predictor_no_ir(self.ocr.text_detector, self.ocr.args.det_model_dir)
            if hasattr(self.ocr, 'text_recognizer') and hasattr(self.ocr, 'args') and hasattr(self.ocr.args, 'rec_model_dir'):
                self._patch_predictor_no_ir(self.ocr.text_recognizer, self.ocr.args.rec_model_dir)
            if hasattr(self.ocr, 'text_classifier') and hasattr(self.ocr, 'args') and hasattr(self.ocr.args, 'cls_model_dir'):
                self._patch_predictor_no_ir(self.ocr.text_classifier, self.ocr.args.cls_model_dir)
        else:
            # Paddle not available; rely on pytesseract if present. Otherwise keep ocr None and allow caller to handle.
            self.ocr = None
            self.use_paddle = False

    def extract_text(self, image_path: str):
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")

        # If PaddleOCR is available and initialized, use it
        if self.use_paddle and self.ocr is not None:
            with self.lock:
                try:
                    results = self.ocr.ocr(image_path, cls=False)
                except Exception as e:
                    try:
                        results = self.ocr.ocr(image_path)
                    except Exception:
                        self._init_ocr()
                        results = self.ocr.ocr(image_path)
        else:
            # Fallback: use pytesseract if available
            if PYTESSERACT_AVAILABLE:
                try:
                    img = Image.open(image_path).convert('RGB')
                    data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
                    extracted_data = []
                    n_boxes = len(data.get('text', []))
                    for i in range(n_boxes):
                        text = data['text'][i].strip()
                        if not text:
                            continue
                        left = int(data['left'][i])
                        top = int(data['top'][i])
                        width = int(data['width'][i])
                        height = int(data['height'][i])
                        conf = float(data['conf'][i]) if data['conf'][i] not in (None, '') else 0.0
                        box = [[left, top], [left + width, top], [left + width, top + height], [left, top + height]]
                        extracted_data.append({
                            'box': box,
                            'text': text,
                            'confidence': conf / 100.0 if conf > 1 else conf
                        })
                    return extracted_data
                except Exception as e:
                    raise RuntimeError(f"Fallback pytesseract OCR failed: {e}")
            else:
                raise RuntimeError("No OCR backend available. Install 'paddleocr' or 'pytesseract' and tesseract binary.")

        # If we reached here with Paddle results processed above, convert Paddle results
        extracted_data = []
        if not results:
            return extracted_data

        if hasattr(results, "__iter__") and not isinstance(results, (dict, str)):
            results_list = list(results)
        else:
            results_list = [results]

        for item in results_list:
            if item is None:
                continue

            # Dict / PaddleX format
            if isinstance(item, dict):
                if "dt_polys" in item and "rec_texts" in item:
                    boxes = item["dt_polys"]
                    texts = item["rec_texts"]
                    scores = item.get("rec_scores", [0.99] * len(texts))
                    for b, t, s in zip(boxes, texts, scores):
                        b_list = b.tolist() if hasattr(b, "tolist") else b
                        extracted_data.append({
                            "box": b_list,
                            "text": str(t).strip(),
                            "confidence": float(s)
                        })
                elif "rec_text" in item:
                    b = item.get("dt_polys", item.get("box", []))
                    b_list = b.tolist() if hasattr(b, "tolist") else b
                    extracted_data.append({
                        "box": b_list,
                        "text": str(item["rec_text"]).strip(),
                        "confidence": float(item.get("rec_score", 0.99))
                    })
            # List / Classic PaddleOCR format
            elif isinstance(item, (list, tuple)):
                for line in item:
                    if line is None:
                        continue
                    if isinstance(line, dict):
                        b = line.get("dt_polys", line.get("box", []))
                        b_list = b.tolist() if hasattr(b, "tolist") else b
                        t = line.get("rec_text", line.get("text", ""))
                        s = line.get("rec_score", line.get("confidence", 0.99))
                        extracted_data.append({
                            "box": b_list,
                            "text": str(t).strip(),
                            "confidence": float(s)
                        })
                    elif isinstance(line, (list, tuple)) and len(line) >= 2:
                        box = line[0]
                        box_list = box.tolist() if hasattr(box, "tolist") else box
                        text_info = line[1]
                        if isinstance(text_info, (list, tuple)) and len(text_info) >= 2:
                            text, confidence = text_info[0], text_info[1]
                            extracted_data.append({
                                "box": box_list,
                                "text": str(text).strip(),
                                "confidence": float(confidence)
                            })
                        elif isinstance(text_info, str):
                            extracted_data.append({
                                "box": box_list,
                                "text": text_info.strip(),
                                "confidence": 0.99
                            })

        return extracted_data
