from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.core.security import get_current_user
from app.models.schemas import CorrectOCRRequest, ManualVerificationRequest
from app.services.verification_service import (
    correct_ocr_and_reverify,
    process_image_detection,
    process_manual_verification,
)
from app.utils.sample_generator import SAMPLE_IMAGES_DIR, ensure_sample_images

router = APIRouter(prefix="/api/detection", tags=["AI Detection & Verification"])


@router.get("/samples")
def list_sample_images(current_user: dict = Depends(get_current_user)):
    return {"samples": ensure_sample_images()}


@router.post("/analyze")
async def analyze_vehicle_image(
    file: UploadFile = File(...),
    checkpoint_name: Optional[str] = Form(default=None),
    observed_vehicle_type: Optional[str] = Form(default=None),
    observed_colour: Optional[str] = Form(default=None),
    observed_manufacturer: Optional[str] = Form(default=None),
    current_user: dict = Depends(get_current_user),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing image filename.")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    try:
        return process_image_detection(
            image_bytes=content,
            filename=file.filename,
            checked_by=current_user["username"],
            checkpoint_name=checkpoint_name,
            observed_vehicle_type=observed_vehicle_type,
            observed_colour=observed_colour,
            observed_manufacturer=observed_manufacturer,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/analyze-sample/{filename}")
def analyze_sample_image(
    filename: str,
    checkpoint_name: Optional[str] = Form(default=None),
    observed_vehicle_type: Optional[str] = Form(default=None),
    observed_colour: Optional[str] = Form(default=None),
    observed_manufacturer: Optional[str] = Form(default=None),
    current_user: dict = Depends(get_current_user),
):
    ensure_sample_images()
    safe_name = filename.replace("/", "").replace("\\", "")
    target = SAMPLE_IMAGES_DIR / safe_name
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"Sample image '{safe_name}' not found.")

    return process_image_detection(
        image_bytes=target.read_bytes(),
        filename=safe_name,
        checked_by=current_user["username"],
        checkpoint_name=checkpoint_name,
        observed_vehicle_type=observed_vehicle_type,
        observed_colour=observed_colour,
        observed_manufacturer=observed_manufacturer,
    )


@router.post("/manual-verify")
def manual_verify(
    payload: ManualVerificationRequest,
    current_user: dict = Depends(get_current_user),
):
    return process_manual_verification(
        registration_number=payload.registration_number,
        checked_by=current_user["username"],
        checkpoint_name=payload.checkpoint_name,
        observed_vehicle_type=payload.observed_vehicle_type,
        observed_colour=payload.observed_colour,
        observed_manufacturer=payload.observed_manufacturer,
        ocr_confidence=payload.ocr_confidence,
    )


@router.post("/correct/{transaction_id}")
def correct_ocr_plate(
    transaction_id: str,
    payload: CorrectOCRRequest,
    current_user: dict = Depends(get_current_user),
):
    try:
        return correct_ocr_and_reverify(
            original_transaction_id=transaction_id,
            corrected_plate=payload.corrected_plate,
            checked_by=current_user["username"],
            checkpoint_name=payload.checkpoint_name,
            observed_vehicle_type=payload.observed_vehicle_type,
            observed_colour=payload.observed_colour,
            observed_manufacturer=payload.observed_manufacturer,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
