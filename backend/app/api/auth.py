from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import create_access_token, get_current_user
from app.db.database import get_connection, hash_password, verify_password
from app.models.schemas import ChangePasswordRequest, LoginRequest, LoginResponse, UserInfo

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?;",
            (payload.username.strip(),),
        ).fetchone()
    finally:
        conn.close()

    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    token = create_access_token({"sub": row["username"], "role": row["role"]})
    return LoginResponse(
        access_token=token,
        user=UserInfo(
            id=row["id"],
            username=row["username"],
            full_name=row["full_name"],
            role=row["role"],
        ),
    )


@router.get("/me", response_model=UserInfo)
def get_me(current_user: dict = Depends(get_current_user)):
    return UserInfo(
        id=current_user["id"],
        username=current_user["username"],
        full_name=current_user["full_name"],
        role=current_user["role"],
    )


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user),
):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?;",
            (current_user["username"],),
        ).fetchone()
        if not row or not verify_password(payload.current_password, row["password_hash"]):
            raise HTTPException(status_code=400, detail="Current password is incorrect.")

        conn.execute(
            "UPDATE users SET password_hash = ? WHERE username = ?;",
            (hash_password(payload.new_password), current_user["username"]),
        )
        conn.commit()
    finally:
        conn.close()
    return {"message": "Password updated successfully."}
