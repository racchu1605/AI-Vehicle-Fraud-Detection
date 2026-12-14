import logging
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from app.core.config import ANNOTATED_DIR, CROPPED_DIR, UPLOAD_DIR, WEIGHTS_DIR

logger = logging.getLogger(__name__)

COCO_VEHICLE_CLASSES = {
    2: "Car",
    3: "Motorcycle",
    5: "Bus",
    7: "Truck",
}

_yolo_model: Any = None
_yolo_mode: str = "uninitialized"
_yolo_error: Optional[str] = None

_ocr_reader: Any = None
_ocr_mode: str = "uninitialized"
_ocr_error: Optional[str] = None


_DIGIT_FIX = {"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "Z": "2", "S": "5", "B": "8", "G": "6"}
_ALPHA_FIX = {"0": "O", "1": "I", "2": "Z", "5": "S", "8": "B", "6": "G"}


def _apply_indian_slot_correction(code: str) -> str:
    """Apply Indian Motor Vehicles Act positional letter/digit rules (AA 00 AA(A) 0000 or 00 BH 0000 AA)."""
    n = len(code)
    # Bharat series: 2 digits + BH + 4 digits + 1-2 letters (len 9 or 10)
    if n in (9, 10) and code[2:4] == "BH":
        p1 = "".join(_DIGIT_FIX.get(c, c) for c in code[:2])
        p2 = "BH"
        p3 = "".join(_DIGIT_FIX.get(c, c) for c in code[4:8])
        p4 = "".join(_ALPHA_FIX.get(c, c) for c in code[8:])
        return p1 + p2 + p3 + p4

    # Standard State RTO: 2 letters + 2 digits + 1..3 letters + 4 digits (len 9..11)
    if 9 <= n <= 11:
        state = "".join(_ALPHA_FIX.get(c, c) for c in code[:2])
        rto = "".join(_DIGIT_FIX.get(c, c) for c in code[2:4])
        series = "".join(_ALPHA_FIX.get(c, c) for c in code[4:-4])
        serial = "".join(_DIGIT_FIX.get(c, c) for c in code[-4:])
        candidate = state + rto + series + serial
        if re.match(r"^[A-Z]{2}[0-9]{2}[A-Z]{1,3}[0-9]{4}$", candidate):
            return candidate
    return code


def normalize_plate_text(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]", "", text or "").upper()
    # Strip leading HSRP "IND" hologram text if accidentally concatenated
    if cleaned.startswith("IND") and len(cleaned) >= 11:
        candidate = cleaned[3:]
        if re.match(r"^[A-Z0-9]{2}[0-9A-Z]{2}", candidate):
            cleaned = candidate
    return _apply_indian_slot_correction(cleaned)


def _load_yolo(weights_path: Optional[str] = None) -> Tuple[Any, str, Optional[str]]:
    global _yolo_model, _yolo_mode, _yolo_error
    if _yolo_mode != "uninitialized":
        return _yolo_model, _yolo_mode, _yolo_error

    try:
        from ultralytics import YOLO

        custom_path = Path(weights_path) if weights_path else (WEIGHTS_DIR / "license_plate_yolov8.pt")
        local_coco = WEIGHTS_DIR / "yolov8n.pt"

        if custom_path.exists():
            _yolo_model = YOLO(str(custom_path))
            _yolo_mode = "YOLOv8-Custom-Plate"
            _yolo_error = None
        elif local_coco.exists():
            _yolo_model = YOLO(str(local_coco))
            _yolo_mode = "YOLOv8n-Vehicle+OpenCV-Plate"
            _yolo_error = None
        else:
            # Attempt loading yolov8n.pt (downloads ~6MB if online, cached in weights/ or cwd)
            _yolo_model = YOLO(str(local_coco))
            _yolo_mode = "YOLOv8n-Vehicle+OpenCV-Plate"
            _yolo_error = None
    except Exception as exc:
        logger.warning("YOLOv8 unavailable, activating OpenCV fallback: %s", exc)
        _yolo_model = None
        _yolo_mode = "OpenCV-Morphological-Fallback"
        _yolo_error = str(exc)

    return _yolo_model, _yolo_mode, _yolo_error


def _load_easyocr() -> Tuple[Any, str, Optional[str]]:
    global _ocr_reader, _ocr_mode, _ocr_error
    if _ocr_mode != "uninitialized":
        return _ocr_reader, _ocr_mode, _ocr_error

    try:
        import easyocr

        _ocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False)
        _ocr_mode = "EasyOCR-DeepLearning"
        _ocr_error = None
    except Exception as exc:
        logger.warning("EasyOCR unavailable, activating fallback: %s", exc)
        _ocr_reader = None
        _ocr_mode = "Manual-OCR-Fallback"
        _ocr_error = str(exc)

    return _ocr_reader, _ocr_mode, _ocr_error


def get_ai_status() -> Dict[str, Any]:
    _, yolo_mode, yolo_err = _load_yolo()
    _, ocr_mode, ocr_err = _load_easyocr()
    return {
        "yolo_engine": yolo_mode,
        "yolo_available": "Fallback" not in yolo_mode,
        "yolo_fallback_reason": yolo_err,
        "ocr_engine": ocr_mode,
        "ocr_available": "Fallback" not in ocr_mode,
        "ocr_fallback_reason": ocr_err,
    }


def _estimate_dominant_colour(bgr_roi: np.ndarray) -> str:
    if bgr_roi.size == 0:
        return "Unknown"
    h, w = bgr_roi.shape[:2]
    # Focus on central body band to avoid road/sky
    crop = bgr_roi[int(h * 0.25) : int(h * 0.75), int(w * 0.15) : int(w * 0.85)]
    if crop.size == 0:
        crop = bgr_roi
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    hue = float(np.median(hsv[:, :, 0]))
    sat = float(np.median(hsv[:, :, 1]))
    val = float(np.median(hsv[:, :, 2]))

    if sat < 35:
        if val > 185:
            return "White"
        if val > 125:
            return "Silver"
        if val > 70:
            return "Grey"
        return "Black"

    if hue < 10 or hue >= 165:
        return "Red"
    if 10 <= hue < 24:
        return "Orange"
    if 24 <= hue < 36:
        return "Yellow"
    if 36 <= hue < 85:
        return "Green"
    if 85 <= hue < 130:
        return "Blue"
    return "Grey"


def _find_plate_candidates_opencv(
    image: np.ndarray, search_box: Optional[Tuple[int, int, int, int]] = None
) -> List[Tuple[int, int, int, int, float]]:
    img_h, img_w = image.shape[:2]
    if search_box is not None:
        sx1, sy1, sx2, sy2 = search_box
        sx1, sy1 = max(0, sx1), max(0, sy1)
        sx2, sy2 = min(img_w, sx2), min(img_h, sy2)
        roi = image[sy1:sy2, sx1:sx2]
        offset_x, offset_y = sx1, sy1
    else:
        roi = image
        offset_x, offset_y = 0, 0

    rh, rw = roi.shape[:2]
    if rh < 20 or rw < 40:
        return []

    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    blur = cv2.bilateralFilter(gray, 11, 17, 17)

    candidates: List[Tuple[int, int, int, int, float]] = []

    # Pipeline A: Morphological Blackhat + Sobel X gradient (strong for dark text on bright plate)
    rect_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 5))
    blackhat = cv2.morphologyEx(blur, cv2.MORPH_BLACKHAT, rect_kernel)
    grad_x = cv2.Sobel(blackhat, ddepth=cv2.CV_32F, dx=1, dy=0, ksize=-1)
    grad_x = np.absolute(grad_x)
    max_val = float(np.max(grad_x))
    if max_val > 0:
        grad_x = (255 * (grad_x / max_val)).astype("uint8")
    else:
        grad_x = np.zeros_like(gray)

    grad_x = cv2.GaussianBlur(grad_x, (5, 5), 0)
    grad_x = cv2.morphologyEx(grad_x, cv2.MORPH_CLOSE, rect_kernel)
    _, thresh_a = cv2.threshold(grad_x, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    thresh_a = cv2.dilate(thresh_a, None, iterations=2)
    thresh_a = cv2.erode(thresh_a, None, iterations=1)

    # Pipeline B: Canny edges + horizontal close (great for clean rectangular plates)
    edges = cv2.Canny(blur, 50, 170)
    close_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 5))
    thresh_b = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, close_kernel)

    roi_area = float(rh * rw)
    for mask in (thresh_a, thresh_b):
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in sorted(contours, key=cv2.contourArea, reverse=True)[:25]:
            x, y, w, h = cv2.boundingRect(cnt)
            if h <= 10 or w <= 30:
                continue
            aspect = w / float(h)
            box_area = float(w * h)
            area_ratio = box_area / roi_area
            if not (1.6 <= aspect <= 6.8):
                continue
            if not (0.003 <= area_ratio <= 0.65):
                continue

            rectangularity = cv2.contourArea(cnt) / max(box_area, 1.0)
            # Score closeness to ideal Indian plate aspect ratio (~3.8) + brightness contrast
            aspect_score = max(0.0, 1.0 - abs(aspect - 3.8) / 4.0)
            patch_gray = gray[y : y + h, x : x + w]
            contrast_score = min(1.0, float(np.std(patch_gray)) / 65.0)
            score = 0.45 * aspect_score + 0.35 * contrast_score + 0.20 * min(1.0, rectangularity + 0.3)

            pad_x = max(4, int(w * 0.04))
            pad_y = max(3, int(h * 0.08))
            bx1 = max(0, offset_x + x - pad_x)
            by1 = max(0, offset_y + y - pad_y)
            bx2 = min(img_w, offset_x + x + w + pad_x)
            by2 = min(img_h, offset_y + y + h + pad_y)
            candidates.append((bx1, by1, bx2, by2, round(min(0.95, max(0.35, score)), 4)))

    candidates.sort(key=lambda item: item[4], reverse=True)
    return candidates


def _preprocess_plate_variants(plate_bgr: np.ndarray) -> List[np.ndarray]:
    if plate_bgr.size == 0:
        return []
    h, w = plate_bgr.shape[:2]
    scale = 1.0
    if w < 420:
        scale = min(3.5, 420.0 / max(w, 1))
    resized = cv2.resize(plate_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    padded_color = cv2.copyMakeBorder(resized, 14, 14, 14, 14, cv2.BORDER_CONSTANT, value=(255, 255, 255))

    gray = cv2.cvtColor(padded_color, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    denoised = cv2.bilateralFilter(enhanced, 9, 15, 15)
    sharpen_kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
    sharpened = cv2.filter2D(denoised, -1, sharpen_kernel)

    return [padded_color, cv2.cvtColor(sharpened, cv2.COLOR_GRAY2BGR)]


def _extract_ocr_text(reader: Any, plate_bgr: np.ndarray) -> Tuple[str, float, List[Dict[str, Any]]]:
    variants = _preprocess_plate_variants(plate_bgr)
    best_plate = ""
    best_conf = 0.0
    best_score = -1.0
    best_tokens: List[Dict[str, Any]] = []

    indian_pattern = re.compile(r"^([A-Z]{2}[0-9]{2}[A-Z]{1,3}[0-9]{4}|[0-9]{2}BH[0-9]{4}[A-Z]{1,2})$")

    for variant in variants:
        results = reader.readtext(variant, detail=1, paragraph=False)
        if not results:
            continue

        # Sort tokens top-to-bottom (row bucket) then left-to-right
        parsed_tokens = []
        for bbox, text, conf in results:
            cleaned_tok = re.sub(r"[^A-Za-z0-9]", "", text).upper()
            if not cleaned_tok:
                continue
            xs = [p[0] for p in bbox]
            ys = [p[1] for p in bbox]
            cx = sum(xs) / 4.0
            cy = sum(ys) / 4.0
            bw = max(xs) - min(xs)
            bh = max(ys) - min(ys)
            # Filter out tiny blue-strip "IND" badge if separate token
            if cleaned_tok == "IND" and bw < variant.shape[1] * 0.22:
                continue
            parsed_tokens.append({"text": cleaned_tok, "conf": float(conf), "cx": cx, "cy": cy, "bh": bh})

        if not parsed_tokens:
            continue

        avg_h = max(12.0, sum(t["bh"] for t in parsed_tokens) / len(parsed_tokens))
        parsed_tokens.sort(key=lambda t: (round(t["cy"] / (avg_h * 0.65)), t["cx"]))

        combined = normalize_plate_text("".join(t["text"] for t in parsed_tokens))
        avg_conf = sum(t["conf"] for t in parsed_tokens) / len(parsed_tokens)

        pattern_bonus = 0.35 if indian_pattern.match(combined) else (0.12 if len(combined) >= 6 else 0.0)
        ranking_score = avg_conf + pattern_bonus

        if ranking_score > best_score:
            best_score = ranking_score
            best_plate = combined
            best_conf = round(avg_conf, 4)
            best_tokens = [{"text": t["text"], "confidence": round(t["conf"], 4)} for t in parsed_tokens]

    return best_plate, best_conf, best_tokens


def detect_and_extract_plate(
    image_bytes: bytes,
    original_filename: str,
    yolo_conf_threshold: float = 0.25,
    weights_path: Optional[str] = None,
) -> Dict[str, Any]:
    file_id = uuid.uuid4().hex[:12]
    ext = Path(original_filename).suffix.lower()
    if ext not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("Unsupported file format. Only JPG, JPEG, and PNG images are allowed.")

    np_arr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Could not decode uploaded image. Please upload a valid JPG/JPEG/PNG file.")

    orig_path = UPLOAD_DIR / f"{file_id}{ext}"
    orig_path.write_bytes(image_bytes)

    img_h, img_w = image.shape[:2]
    yolo_model, yolo_mode, _ = _load_yolo(weights_path)
    ocr_reader, ocr_mode, _ = _load_easyocr()

    vehicle_box: Optional[Tuple[int, int, int, int]] = None
    vehicle_conf: float = 0.0
    inferred_vehicle_type: Optional[str] = None
    inferred_colour: Optional[str] = None
    plate_box: Optional[Tuple[int, int, int, int]] = None
    plate_conf: float = 0.0

    # Stage 1: YOLOv8 detection (custom plate weights OR COCO vehicle + OpenCV plate localization)
    if yolo_model is not None:
        try:
            preds = yolo_model.predict(source=image, conf=yolo_conf_threshold, verbose=False)
            if preds and len(preds) > 0 and preds[0].boxes is not None:
                boxes = preds[0].boxes
                if yolo_mode == "YOLOv8-Custom-Plate":
                    best_p_conf = 0.0
                    for b in boxes:
                        conf = float(b.conf[0])
                        if conf > best_p_conf:
                            x1, y1, x2, y2 = [int(v) for v in b.xyxy[0].tolist()]
                            plate_box = (max(0, x1), max(0, y1), min(img_w, x2), min(img_h, y2))
                            best_p_conf = conf
                    plate_conf = round(best_p_conf, 4)
                else:
                    best_v_conf = 0.0
                    for b in boxes:
                        cls_id = int(b.cls[0])
                        conf = float(b.conf[0])
                        if cls_id in COCO_VEHICLE_CLASSES and conf > best_v_conf:
                            x1, y1, x2, y2 = [int(v) for v in b.xyxy[0].tolist()]
                            vehicle_box = (max(0, x1), max(0, y1), min(img_w, x2), min(img_h, y2))
                            best_v_conf = conf
                            inferred_vehicle_type = COCO_VEHICLE_CLASSES[cls_id]
                    vehicle_conf = round(best_v_conf, 4)
        except Exception as exc:
            logger.warning("YOLOv8 inference failed on image, falling back to OpenCV: %s", exc)
            yolo_mode = "OpenCV-Morphological-Fallback"

    if vehicle_box is not None:
        vx1, vy1, vx2, vy2 = vehicle_box
        inferred_colour = _estimate_dominant_colour(image[vy1:vy2, vx1:vx2])

    # Stage 1B: Locate license plate if not already directly localized by custom plate weights
    candidates: List[Tuple[int, int, int, int, float]] = []
    if plate_box is None:
        if vehicle_box is not None:
            vx1, vy1, vx2, vy2 = vehicle_box
            # Search primarily in lower 65% of detected vehicle box
            lower_box = (vx1, vy1 + int((vy2 - vy1) * 0.30), vx2, vy2)
            candidates = _find_plate_candidates_opencv(image, lower_box)
        if not candidates:
            candidates = _find_plate_candidates_opencv(image, None)

        if candidates:
            bx1, by1, bx2, by2, score = candidates[0]
            plate_box = (bx1, by1, bx2, by2)
            plate_conf = round(max(score, vehicle_conf * 0.85 if vehicle_conf else score), 4)
        elif vehicle_box is not None:
            # Conservative center-lower plate band inside detected vehicle
            vx1, vy1, vx2, vy2 = vehicle_box
            vw, vh = vx2 - vx1, vy2 - vy1
            plate_box = (
                vx1 + int(vw * 0.25),
                vy1 + int(vh * 0.62),
                vx1 + int(vw * 0.75),
                vy1 + int(vh * 0.88),
            )
            plate_conf = round(max(0.35, vehicle_conf * 0.6), 4)
        else:
            # Full-image fallback crop (center band)
            plate_box = (
                int(img_w * 0.12),
                int(img_h * 0.25),
                int(img_w * 0.88),
                int(img_h * 0.80),
            )
            plate_conf = 0.30

    # Stage 2: EasyOCR extraction (evaluates top candidates if first crop yields partial/empty text)
    detected_plate = ""
    ocr_conf = 0.0
    ocr_tokens: List[Dict[str, Any]] = []

    candidate_boxes_to_try: List[Tuple[int, int, int, int, float]] = [(plate_box[0], plate_box[1], plate_box[2], plate_box[3], plate_conf)]
    for cand in candidates[1:5]:
        # Skip candidates nearly identical to already queued boxes
        cx1, cy1, cx2, cy2, cscore = cand
        if all(abs(cx1 - q[0]) > 15 or abs(cy1 - q[1]) > 15 or abs(cx2 - q[2]) > 15 for q in candidate_boxes_to_try):
            candidate_boxes_to_try.append((cx1, cy1, cx2, cy2, cscore))

    if ocr_reader is not None:
        best_rank = -1.0
        for cx1, cy1, cx2, cy2, cscore in candidate_boxes_to_try:
            crop = image[max(0, cy1) : min(img_h, cy2), max(0, cx1) : min(img_w, cx2)]
            if crop.size == 0:
                continue
            try:
                cand_plate, cand_conf, cand_tokens = _extract_ocr_text(ocr_reader, crop)
                len_bonus = 0.5 if len(cand_plate) >= 8 else (0.15 if len(cand_plate) >= 5 else 0.0)
                rank = cand_conf + len_bonus
                if cand_plate and rank > best_rank:
                    best_rank = rank
                    detected_plate = cand_plate
                    ocr_conf = cand_conf
                    ocr_tokens = cand_tokens
                    plate_box = (cx1, cy1, cx2, cy2)
                    plate_conf = round(max(cscore, vehicle_conf * 0.85 if vehicle_conf else cscore), 4)
                if len(cand_plate) >= 9 and cand_conf >= 0.72:
                    break
            except Exception as exc:
                logger.warning("EasyOCR extraction error on candidate: %s", exc)
                ocr_mode = "Manual-OCR-Fallback"

        # If all tight crops yielded partial/empty OCR, try full image once
        if (not detected_plate or len(detected_plate) < 6 or ocr_conf < 0.30) and (plate_box[2] - plate_box[0]) < img_w * 0.85:
            try:
                full_plate, full_conf, full_tokens = _extract_ocr_text(ocr_reader, image)
                if len(full_plate) > len(detected_plate) or (full_conf > ocr_conf and full_plate):
                    detected_plate, ocr_conf, ocr_tokens = full_plate, full_conf, full_tokens
            except Exception:
                pass

    px1, py1, px2, py2 = plate_box
    cropped_plate = image[max(0, py1) : min(img_h, py2), max(0, px1) : min(img_w, px2)]
    if cropped_plate.size == 0:
        cropped_plate = image
        plate_box = (0, 0, img_w, img_h)
        px1, py1, px2, py2 = plate_box

    cropped_filename = f"{file_id}_plate.png"
    cropped_path = CROPPED_DIR / cropped_filename
    cv2.imwrite(str(cropped_path), cropped_plate)

    # Stage 3: Draw bounding boxes on annotated output image
    annotated = image.copy()
    if vehicle_box is not None:
        vx1, vy1, vx2, vy2 = vehicle_box
        cv2.rectangle(annotated, (vx1, vy1), (vx2, vy2), (245, 158, 11), 2)
        v_label = f"{inferred_vehicle_type or 'Vehicle'} ({vehicle_conf:.0%})"
        cv2.putText(
            annotated,
            v_label,
            (vx1, max(22, vy1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (245, 158, 11),
            2,
            cv2.LINE_AA,
        )

    cv2.rectangle(annotated, (px1, py1), (px2, py2), (16, 185, 129), 3)
    plate_label = f"PLATE: {detected_plate or 'UNREADABLE'} ({ocr_conf:.0%})"
    (tw, th), _ = cv2.getTextSize(plate_label, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
    label_y = max(th + 10, py1 - 8)
    cv2.rectangle(annotated, (px1, label_y - th - 8), (px1 + tw + 10, label_y + 4), (10, 22, 40), -1)
    cv2.putText(
        annotated,
        plate_label,
        (px1 + 5, label_y - 2),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )

    annotated_filename = f"{file_id}_annotated.jpg"
    annotated_path = ANNOTATED_DIR / annotated_filename
    cv2.imwrite(str(annotated_path), annotated)

    return {
        "file_id": file_id,
        "detected_plate": detected_plate or "UNREADABLE",
        "ocr_confidence": round(float(ocr_conf), 4),
        "detection_confidence": round(float(plate_conf), 4),
        "ai_engine": yolo_mode,
        "ocr_engine": ocr_mode,
        "inferred_vehicle_type": inferred_vehicle_type,
        "inferred_colour": inferred_colour,
        "vehicle_bbox": list(vehicle_box) if vehicle_box else None,
        "plate_bbox": [px1, py1, px2, py2],
        "ocr_tokens": ocr_tokens,
        "original_image_url": f"/media/uploads/{orig_path.name}",
        "annotated_image_url": f"/media/annotated/{annotated_filename}",
        "cropped_plate_url": f"/media/cropped/{cropped_filename}",
    }
