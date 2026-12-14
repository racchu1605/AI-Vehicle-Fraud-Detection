from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response

from app.core.security import get_current_user
from app.services.report_service import (
    generate_csv_bytes,
    generate_individual_pdf_bytes,
    generate_summary_pdf_bytes,
)

router = APIRouter(prefix="/api/reports", tags=["Reports & Exports"])


@router.get("/csv")
def export_csv(
    status: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    csv_bytes = generate_csv_bytes(status_filter=status)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="traffic_verification_records.csv"'},
    )


@router.get("/pdf/summary")
def export_summary_pdf(
    status: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    pdf_bytes = generate_summary_pdf_bytes(status_filter=status)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="smart_traffic_audit_summary.pdf"'},
    )


@router.get("/pdf/{transaction_id}")
def export_individual_pdf(
    transaction_id: str,
    current_user: dict = Depends(get_current_user),
):
    try:
        pdf_bytes = generate_individual_pdf_bytes(transaction_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="verification_{transaction_id}.pdf"'},
    )
