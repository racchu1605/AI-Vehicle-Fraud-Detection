from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.ai.detector import get_ai_status
from app.core.security import get_current_user
from app.db.database import get_connection, utc_now_iso
from app.models.schemas import SettingsUpdateRequest
from app.services.fraud_engine import get_system_settings
from app.services.verification_service import (
    get_dashboard_stats,
    get_verification_by_id,
    list_verifications,
)

router = APIRouter(prefix="/api", tags=["Dashboard, Monitoring & Settings"])


@router.get("/dashboard/stats")
def dashboard_stats(current_user: dict = Depends(get_current_user)):
    return get_dashboard_stats()


@router.get("/verifications")
def get_verifications(
    status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user),
):
    return list_verifications(status=status, search=search, limit=limit, offset=offset)


@router.get("/verifications/{transaction_id}")
def get_single_verification(
    transaction_id: str,
    current_user: dict = Depends(get_current_user),
):
    record = get_verification_by_id(transaction_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Transaction '{transaction_id}' not found.")
    return record


@router.get("/monitoring/live")
def traffic_monitoring_feed(current_user: dict = Depends(get_current_user)):
    stats = get_dashboard_stats()
    recent = list_verifications(limit=25, offset=0)
    return {
        "active_checkpoint": get_system_settings().get("active_checkpoint"),
        "checkpoints": stats["checkpoints"],
        "feed": recent["items"],
        "summary": stats["summary"],
        "blockchain": stats["blockchain"],
    }


@router.get("/settings")
def read_settings(current_user: dict = Depends(get_current_user)):
    settings = get_system_settings()
    settings.pop("tamper_demo_backup", None)
    return {"settings": settings, "ai_status": get_ai_status()}


@router.put("/settings")
def update_settings(
    payload: SettingsUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    updates = payload.model_dump(exclude_none=True)
    if updates:
        now = utc_now_iso()
        conn = get_connection()
        try:
            for key, val in updates.items():
                conn.execute(
                    """
                    INSERT INTO settings (key, value, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at;
                    """,
                    (key, str(val), now),
                )
            conn.commit()
        finally:
            conn.close()
    settings = get_system_settings()
    settings.pop("tamper_demo_backup", None)
    return {"message": "Settings saved.", "settings": settings}


@router.get("/system/ai-status")
def system_ai_status(current_user: dict = Depends(get_current_user)):
    return get_ai_status()
