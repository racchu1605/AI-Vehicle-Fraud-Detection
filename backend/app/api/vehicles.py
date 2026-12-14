from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import get_current_user
from app.db.database import get_connection, utc_now_iso
from app.models.schemas import VehicleCreate, VehicleUpdate
from app.services.fraud_engine import normalize_registration

router = APIRouter(prefix="/api/vehicles", tags=["Indian Vehicle Sample Database"])


@router.get("")
def list_vehicles(
    search: Optional[str] = Query(default=None),
    reg_status: Optional[str] = Query(default=None),
    vehicle_type: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    conn = get_connection()
    try:
        clauses = []
        params = []
        if search and search.strip():
            q = f"%{search.strip().upper()}%"
            clauses.append(
                "(UPPER(registration_number) LIKE ? OR UPPER(vehicle_model) LIKE ? "
                "OR UPPER(manufacturer) LIKE ? OR UPPER(rto_location) LIKE ?)"
            )
            params.extend([q, q, q, q])
        if reg_status and reg_status.upper() != "ALL":
            clauses.append("registration_status = ?")
            params.append(reg_status.upper())
        if vehicle_type and vehicle_type.upper() != "ALL":
            clauses.append("LOWER(vehicle_type) = ?")
            params.append(vehicle_type.lower())

        where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = conn.execute(
            f"SELECT * FROM vehicles {where_sql} ORDER BY id DESC;",
            params,
        ).fetchall()
        return {
            "total": len(rows),
            "disclaimer": "Local fictional SQLite sample vehicle records. Not connected to live VAHAN or RTO.",
            "items": [dict(r) for r in rows],
        }
    finally:
        conn.close()


@router.get("/{registration_number}")
def get_vehicle(
    registration_number: str,
    current_user: dict = Depends(get_current_user),
):
    norm = normalize_registration(registration_number)
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM vehicles WHERE registration_number = ?;",
            (norm,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Vehicle '{norm}' not found in local sample records.")
        return dict(row)
    finally:
        conn.close()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreate,
    current_user: dict = Depends(get_current_user),
):
    norm = normalize_registration(payload.registration_number)
    now = utc_now_iso()
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT 1 FROM vehicles WHERE registration_number = ?;",
            (norm,),
        ).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail=f"Vehicle '{norm}' already exists in local database.")

        conn.execute(
            """
            INSERT INTO vehicles (
                registration_number, vehicle_model, manufacturer, colour,
                vehicle_type, fuel_type, registration_status, rto_location,
                registration_year, is_fictional_sample, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?);
            """,
            (
                norm,
                payload.vehicle_model.strip(),
                payload.manufacturer.strip(),
                payload.colour.strip(),
                payload.vehicle_type.strip(),
                payload.fuel_type.strip(),
                payload.registration_status.upper(),
                payload.rto_location.strip(),
                payload.registration_year,
                now,
                now,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM vehicles WHERE registration_number = ?;", (norm,)).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.put("/{registration_number}")
def update_vehicle(
    registration_number: str,
    payload: VehicleUpdate,
    current_user: dict = Depends(get_current_user),
):
    norm = normalize_registration(registration_number)
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT * FROM vehicles WHERE registration_number = ?;",
            (norm,),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Vehicle '{norm}' not found.")

        updates = payload.model_dump(exclude_none=True)
        if not updates:
            return dict(existing)

        updates["updated_at"] = utc_now_iso()
        set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
        values = list(updates.values()) + [norm]
        conn.execute(f"UPDATE vehicles SET {set_clause} WHERE registration_number = ?;", values)
        conn.commit()
        row = conn.execute("SELECT * FROM vehicles WHERE registration_number = ?;", (norm,)).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.delete("/{registration_number}")
def delete_vehicle(
    registration_number: str,
    current_user: dict = Depends(get_current_user),
):
    norm = normalize_registration(registration_number)
    conn = get_connection()
    try:
        cur = conn.execute("DELETE FROM vehicles WHERE registration_number = ?;", (norm,))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail=f"Vehicle '{norm}' not found.")
        return {"message": f"Sample vehicle '{norm}' deleted."}
    finally:
        conn.close()
