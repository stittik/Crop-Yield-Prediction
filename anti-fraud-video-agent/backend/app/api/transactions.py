"""
Transaction API endpoints
Handles incoming transaction webhooks and initiates verification
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any
import structlog
import uuid
from datetime import datetime, timedelta

from app.models.schemas import (
    TransactionWebhook,
    TransactionResponse,
    TransactionStatus,
)
from app.services.video_call_service import VideoCallService
from app.services.session_manager import SessionManager

logger = structlog.get_logger()
router = APIRouter()

video_call_service = VideoCallService()
session_manager = SessionManager()


@router.post("/webhook", response_model=TransactionResponse)
async def transaction_webhook(
    transaction: TransactionWebhook,
    background_tasks: BackgroundTasks,
):
    """
    Webhook endpoint for incoming transactions
    Triggered by bank's transaction processing system
    
    For transactions ≥ ₹50,000, initiates video verification
    """
    logger.info(
        "transaction_webhook_received",
        transaction_id=transaction.transaction_id,
        amount=transaction.amount,
        customer_id=transaction.customer_id,
    )
    
    # Check if verification is required
    if transaction.amount < 50000:
        return TransactionResponse(
            transaction_id=transaction.transaction_id,
            status=TransactionStatus.APPROVED,
            verification_required=False,
            message="Transaction below verification threshold",
        )
    
    try:
        # Create verification session
        session_id = str(uuid.uuid4())
        
        # Create video call room
        video_call_url = await video_call_service.create_room(
            session_id=session_id,
            customer_id=transaction.customer_id,
        )
        
        # Store session
        await session_manager.create_session(
            session_id=session_id,
            transaction_id=transaction.transaction_id,
            customer_id=transaction.customer_id,
            amount=transaction.amount,
            beneficiary_name=transaction.beneficiary_name,
            beneficiary_account=transaction.beneficiary_account,
        )
        
        logger.info(
            "verification_session_created",
            session_id=session_id,
            transaction_id=transaction.transaction_id,
            video_call_url=video_call_url,
        )
        
        return TransactionResponse(
            transaction_id=transaction.transaction_id,
            status=TransactionStatus.VERIFICATION_INITIATED,
            verification_required=True,
            session_id=session_id,
            video_call_url=video_call_url,
            message="Video verification required. Please join the call.",
        )
        
    except Exception as e:
        logger.error(
            "transaction_webhook_error",
            transaction_id=transaction.transaction_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to initiate verification: {str(e)}",
        )


@router.get("/{transaction_id}/status")
async def get_transaction_status(transaction_id: str) -> Dict[str, Any]:
    """Get current status of a transaction"""
    
    session = await session_manager.get_session_by_transaction(transaction_id)
    
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Transaction {transaction_id} not found",
        )
    
    return {
        "transaction_id": transaction_id,
        "session_id": session["session_id"],
        "status": session["status"],
        "created_at": session["created_at"],
        "updated_at": session["updated_at"],
    }


@router.post("/{transaction_id}/cancel")
async def cancel_transaction(transaction_id: str) -> Dict[str, Any]:
    """Cancel a pending transaction"""
    
    session = await session_manager.get_session_by_transaction(transaction_id)
    
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Transaction {transaction_id} not found",
        )
    
    if session["status"] not in [
        TransactionStatus.PENDING.value,
        TransactionStatus.VERIFICATION_INITIATED.value,
    ]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel transaction in status: {session['status']}",
        )
    
    await session_manager.update_session_status(
        session["session_id"],
        TransactionStatus.REJECTED.value,
    )
    
    logger.info(
        "transaction_cancelled",
        transaction_id=transaction_id,
        session_id=session["session_id"],
    )
    
    return {
        "transaction_id": transaction_id,
        "status": "CANCELLED",
        "message": "Transaction cancelled successfully",
    }
