from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class UserInfo(BaseModel):
    id: int
    username: str
    full_name: str
    role: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserInfo


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6)


class VehicleBase(BaseModel):
    registration_number: str = Field(..., min_length=4, max_length=20)
    vehicle_model: str = Field(..., min_length=1)
    manufacturer: str = Field(..., min_length=1)
    colour: str = Field(..., min_length=1)
    vehicle_type: str = Field(..., min_length=1)
    fuel_type: str = Field(..., min_length=1)
    registration_status: str = Field(..., pattern="^(ACTIVE|EXPIRED|SUSPENDED|BLACKLISTED)$")
    rto_location: str = Field(..., min_length=1)
    registration_year: int = Field(..., ge=1980, le=2030)


class VehicleCreate(VehicleBase):
    pass


class VehicleUpdate(BaseModel):
    vehicle_model: Optional[str] = None
    manufacturer: Optional[str] = None
    colour: Optional[str] = None
    vehicle_type: Optional[str] = None
    fuel_type: Optional[str] = None
    registration_status: Optional[str] = Field(None, pattern="^(ACTIVE|EXPIRED|SUSPENDED|BLACKLISTED)$")
    rto_location: Optional[str] = None
    registration_year: Optional[int] = Field(None, ge=1980, le=2030)


class ManualVerificationRequest(BaseModel):
    registration_number: str = Field(..., min_length=2, max_length=25)
    checkpoint_name: Optional[str] = None
    observed_vehicle_type: Optional[str] = None
    observed_colour: Optional[str] = None
    observed_manufacturer: Optional[str] = None
    ocr_confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class CorrectOCRRequest(BaseModel):
    corrected_plate: str = Field(..., min_length=2, max_length=25)
    observed_vehicle_type: Optional[str] = None
    observed_colour: Optional[str] = None
    observed_manufacturer: Optional[str] = None
    checkpoint_name: Optional[str] = None


class SettingsUpdateRequest(BaseModel):
    ocr_confidence_threshold: Optional[str] = None
    duplicate_window_minutes: Optional[str] = None
    yolo_confidence_threshold: Optional[str] = None
    enable_ai_fallback: Optional[str] = None
    active_checkpoint: Optional[str] = None


class TamperDemoRequest(BaseModel):
    block_index: int = Field(..., ge=1)
    fake_status: str = Field(default="VERIFIED")
    fake_plate: Optional[str] = None
