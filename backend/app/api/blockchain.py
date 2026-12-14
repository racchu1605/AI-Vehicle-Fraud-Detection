from fastapi import APIRouter, Depends, HTTPException, Query

from app.blockchain.ledger import (
    get_block_by_index,
    get_blockchain_history,
    restore_tamper_demo,
    simulate_tamper_demo,
    verify_chain_integrity,
)
from app.core.security import get_current_user
from app.models.schemas import TamperDemoRequest

router = APIRouter(prefix="/api/blockchain", tags=["SHA-256 Blockchain Ledger"])


@router.get("/blocks")
def list_blocks(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    order: str = Query(default="desc", pattern="^(asc|desc)$"),
    current_user: dict = Depends(get_current_user),
):
    history = get_blockchain_history(limit=limit, offset=offset, order=order)
    integrity = verify_chain_integrity()
    return {**history, "integrity": integrity}


@router.get("/blocks/{block_index}")
def get_block(block_index: int, current_user: dict = Depends(get_current_user)):
    block = get_block_by_index(block_index)
    if not block:
        raise HTTPException(status_code=404, detail=f"Block #{block_index} not found.")
    return block


@router.get("/verify")
def verify_blockchain(current_user: dict = Depends(get_current_user)):
    return verify_chain_integrity()


@router.post("/demo-tamper")
def trigger_demo_tamper(
    payload: TamperDemoRequest,
    current_user: dict = Depends(get_current_user),
):
    try:
        return simulate_tamper_demo(
            block_index=payload.block_index,
            fake_status=payload.fake_status,
            fake_plate=payload.fake_plate,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/demo-restore")
def restore_demo_tamper(current_user: dict = Depends(get_current_user)):
    return restore_tamper_demo()
