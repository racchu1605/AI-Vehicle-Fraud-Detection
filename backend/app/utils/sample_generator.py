from pathlib import Path
from typing import Dict, List

import cv2
import numpy as np

from app.core.config import BASE_DIR

SAMPLE_IMAGES_DIR = BASE_DIR.parent / "sample_data" / "images"


def _draw_vehicle_with_plate(
    filepath: Path,
    plate_lines: List[str],
    body_bgr: tuple[int, int, int],
    plate_bg_bgr: tuple[int, int, int] = (245, 247, 250),
    plate_fg_bgr: tuple[int, int, int] = (18, 24, 38),
    blur_sigma: float = 0.0,
    noise_level: float = 0.0,
    vehicle_style: str = "car",
) -> None:
    w, h = 900, 560
    img = np.full((h, w, 3), (38, 48, 66), dtype=np.uint8)

    # Road surface & sky gradient
    img[:220, :] = (165, 185, 210)
    img[220:, :] = (58, 64, 74)
    cv2.line(img, (0, 310), (w, 310), (95, 105, 118), 3)

    # Car/SUV/Van silhouette
    if vehicle_style == "suv":
        pts_cabin = np.array([[220, 260], [295, 145], [605, 145], [680, 260]], np.int32)
        body_top, body_bot = 250, 455
    elif vehicle_style == "van":
        pts_cabin = np.array([[200, 255], [240, 125], [660, 125], [700, 255]], np.int32)
        body_top, body_bot = 245, 460
    else:
        pts_cabin = np.array([[240, 265], [320, 165], [580, 165], [660, 265]], np.int32)
        body_top, body_bot = 260, 445

    cv2.fillPoly(img, [pts_cabin], body_bgr)
    cv2.polylines(img, [pts_cabin], True, (25, 30, 40), 3)

    # Windshield
    pts_glass = np.array([[268, 255], [330, 180], [570, 180], [632, 255]], np.int32)
    cv2.fillPoly(img, [pts_glass], (45, 58, 76))

    # Main bumper/body
    cv2.rectangle(img, (165, body_top), (735, body_bot), body_bgr, -1)
    cv2.rectangle(img, (165, body_top), (735, body_bot), (25, 30, 40), 3)

    # Headlights & grille
    cv2.rectangle(img, (185, body_top + 28), (275, body_top + 74), (225, 240, 255), -1)
    cv2.rectangle(img, (625, body_top + 28), (715, body_top + 74), (225, 240, 255), -1)
    cv2.rectangle(img, (315, body_top + 25), (585, body_top + 72), (30, 36, 46), -1)

    # Tires
    cv2.rectangle(img, (185, body_bot - 10), (260, body_bot + 42), (20, 22, 26), -1)
    cv2.rectangle(img, (640, body_bot - 10), (715, body_bot + 42), (20, 22, 26), -1)

    # HSRP Number Plate
    px1, py1, px2, py2 = 295, body_top + 92, 605, body_top + 162
    cv2.rectangle(img, (px1 - 4, py1 - 4), (px2 + 4, py2 + 4), (20, 24, 30), -1)
    cv2.rectangle(img, (px1, py1), (px2, py2), plate_bg_bgr, -1)
    cv2.rectangle(img, (px1, py1), (px2, py2), (40, 48, 60), 2)

    # Blue IND strip
    cv2.rectangle(img, (px1 + 2, py1 + 2), (px1 + 32, py2 - 2), (170, 75, 25), -1)
    cv2.putText(img, "IND", (px1 + 4, py2 - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)

    if len(plate_lines) == 1:
        text = " ".join([plate_lines[0][:2], plate_lines[0][2:4], plate_lines[0][4:-4], plate_lines[0][-4:]]) if len(plate_lines[0]) >= 9 else plate_lines[0]
        try:
            from PIL import Image, ImageDraw, ImageFont

            font_path = None
            for cand in [
                "C:/Windows/Fonts/consolab.ttf",
                "C:/Windows/Fonts/arialbd.ttf",
                "C:/Windows/Fonts/calibrib.ttf",
            ]:
                if Path(cand).exists():
                    font_path = cand
                    break
            if font_path:
                pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
                draw = ImageDraw.Draw(pil_img)
                font = ImageFont.truetype(font_path, 38)
                rgb_fg = (plate_fg_bgr[2], plate_fg_bgr[1], plate_fg_bgr[0])
                draw.text((px1 + 40, py1 + 16), text, fill=rgb_fg, font=font)
                img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            else:
                raise RuntimeError("No TrueType font")
        except Exception:
            cv2.putText(
                img,
                text,
                (px1 + 38, py1 + 48),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.0,
                plate_fg_bgr,
                3,
                cv2.LINE_AA,
            )
    else:
        cv2.putText(img, plate_lines[0], (px1 + 65, py1 + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.85, plate_fg_bgr, 2, cv2.LINE_AA)
        cv2.putText(img, plate_lines[1], (px1 + 65, py1 + 60), cv2.FONT_HERSHEY_SIMPLEX, 0.85, plate_fg_bgr, 2, cv2.LINE_AA)

    if blur_sigma > 0:
        img = cv2.GaussianBlur(img, (15, 15), blur_sigma)
    if noise_level > 0:
        rng = np.random.default_rng(42)
        noise = rng.normal(0, noise_level, img.shape).astype(np.int16)
        img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    filepath.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(filepath), img)


SAMPLE_SPECS: List[Dict] = [
    {
        "filename": "sample_ka01ab1234_verified.jpg",
        "title": "KA01AB1234 - White Honda City (Active / Verified)",
        "expected": "VERIFIED",
        "plate_lines": ["KA01AB1234"],
        "body_bgr": (240, 242, 246),
        "vehicle_style": "car",
    },
    {
        "filename": "sample_mh12de5678_verified_ev.jpg",
        "title": "MH12DE5678 - Blue Tata Nexon EV (Active / Verified)",
        "expected": "VERIFIED",
        "plate_lines": ["MH12DE5678"],
        "body_bgr": (185, 95, 35),
        "plate_bg_bgr": (46, 145, 72),
        "plate_fg_bgr": (255, 255, 255),
        "vehicle_style": "suv",
    },
    {
        "filename": "sample_up16pq2468_blacklisted.jpg",
        "title": "UP16PQ2468 - White Van (Blacklisted / Fraud Alert)",
        "expected": "FRAUD ALERT",
        "plate_lines": ["UP16PQ2468"],
        "body_bgr": (235, 238, 242),
        "vehicle_style": "van",
    },
    {
        "filename": "sample_gj01kl8899_expired.jpg",
        "title": "GJ01KL8899 - Grey Innova (Expired / Suspicious)",
        "expected": "SUSPICIOUS",
        "plate_lines": ["GJ01KL8899"],
        "body_bgr": (115, 120, 128),
        "vehicle_style": "suv",
    },
    {
        "filename": "sample_ka09zz9999_unknown.jpg",
        "title": "KA09ZZ9999 - Unregistered Sample Plate (Unknown)",
        "expected": "UNKNOWN",
        "plate_lines": ["KA09ZZ9999"],
        "body_bgr": (185, 190, 196),
        "vehicle_style": "car",
    },
    {
        "filename": "sample_xx99zz0000_invalid.jpg",
        "title": "XX99ZZ0000 - Invalid State Prefix (Fraud Alert)",
        "expected": "FRAUD ALERT",
        "plate_lines": ["XX99ZZ0000"],
        "body_bgr": (45, 50, 195),
        "vehicle_style": "car",
    },
    {
        "filename": "sample_low_confidence_blur.jpg",
        "title": "Blurred / Low-Visibility Plate (Manual Review)",
        "expected": "MANUAL REVIEW",
        "plate_lines": ["DL04CA9012"],
        "body_bgr": (150, 155, 162),
        "blur_sigma": 6.5,
        "noise_level": 28.0,
        "vehicle_style": "suv",
    },
]


def ensure_sample_images() -> List[Dict[str, str]]:
    items: List[Dict[str, str]] = []
    for spec in SAMPLE_SPECS:
        path = SAMPLE_IMAGES_DIR / spec["filename"]
        if not path.exists():
            _draw_vehicle_with_plate(
                filepath=path,
                plate_lines=spec["plate_lines"],
                body_bgr=spec["body_bgr"],
                plate_bg_bgr=spec.get("plate_bg_bgr", (245, 247, 250)),
                plate_fg_bgr=spec.get("plate_fg_bgr", (18, 24, 38)),
                blur_sigma=spec.get("blur_sigma", 0.0),
                noise_level=spec.get("noise_level", 0.0),
                vehicle_style=spec.get("vehicle_style", "car"),
            )
        items.append(
            {
                "filename": spec["filename"],
                "title": spec["title"],
                "expected": spec["expected"],
                "image_url": f"/sample-images/{spec['filename']}",
            }
        )
    return items
