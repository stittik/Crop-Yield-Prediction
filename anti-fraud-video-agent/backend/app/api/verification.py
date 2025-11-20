"""
Verification API endpoints
Handles verification session management and status
"""

from fastapi import APIRouter, HTTPException, WebSocket
from typing import Dict, Any
import structlog
from datetime import datetime

from app.models.schemas import (
    InitiateVerificationRequest,
    InitiateVerificationResponse,
    VerificationStatus,
    TransactionStatus,
)
from app.services.session_manager import SessionManager
from app.services.video_call_service import VideoCallService
from app.agents.orchestrator import orchestrator

logger = structlog.get_logger()
router = APIRouter()

session_manager = SessionManager()
video_call_service = VideoCallService()


@router.post("/initiate", response_model=InitiateVerificationResponse)
async def initiate_verification(request: InitiateVerificationRequest):
    """
    Initiate video verification for a transaction
    Called by mobile SDK when user is ready to start verification
    """
    logger.info(
        "initiate_verification_request",
        transaction_id=request.transaction_id,
        customer_id=request.customer_id,
    )
    
    # Get session
    session = await session_manager.get_session_by_transaction(request.transaction_id)
    
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Transaction {request.transaction_id} not found",
        )
    
    session_id = session["session_id"]
    
    # Generate video call token
    video_token = await video_call_service.generate_token(
        session_id=session_id,
        customer_id=request.customer_id,
    )
    
    # Update session status
    await session_manager.update_session_status(
        session_id,
        TransactionStatus.VERIFICATION_IN_PROGRESS.value,
    )
    
    return InitiateVerificationResponse(
        session_id=session_id,
        transaction_id=request.transaction_id,
        customer_id=request.customer_id,
        video_call_url=session["video_call_url"],
        video_call_token=video_token,
        expires_at=datetime.utcnow().replace(microsecond=0) + timedelta(minutes=5),
        estimated_duration_seconds=25,
    )


@router.get("/{session_id}/status", response_model=VerificationStatus)
async def get_verification_status(session_id: str):
    """Get current status of verification session"""
    
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Session {session_id} not found",
        )
    
    return VerificationStatus(
        session_id=session_id,
        transaction_id=session["transaction_id"],
        status=TransactionStatus(session["status"]),
        started_at=session["created_at"],
        completed_at=session.get("completed_at"),
        agent_results=session.get("agent_results", []),
        overall_confidence=session.get("overall_confidence"),
        decision=session.get("decision"),
        decision_reason=session.get("decision_reason"),
    )


@router.post("/{session_id}/start")
async def start_verification(session_id: str) -> Dict[str, Any]:
    """
    Start the verification process
    Triggers LangGraph orchestrator to run 5 parallel agents
    """
    logger.info("start_verification", session_id=session_id)
    
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Session {session_id} not found",
        )
    
    try:
        # Run verification through LangGraph orchestrator
        decision = await orchestrator.verify_transaction(
            session_id=session_id,
            transaction_id=session["transaction_id"],
            customer_id=session["customer_id"],
            amount=session["amount"],
            beneficiary_name=session["beneficiary_name"],
        )
        
        # Update session with results
        await session_manager.update_session_with_decision(session_id, decision)
        
        logger.info(
            "verification_completed",
            session_id=session_id,
            decision=decision.decision.value,
            confidence=decision.confidence,
        )
        
        return {
            "session_id": session_id,
            "status": "completed",
            "decision": decision.decision.value,
            "confidence": decision.confidence,
            "all_agents_passed": decision.all_agents_passed,
            "failed_agents": [agent.value for agent in decision.failed_agents],
            "reason": decision.reason,
        }
        
    except Exception as e:
        logger.error(
            "verification_error",
            session_id=session_id,
            error=str(e),
        )
        
        await session_manager.update_session_status(
            session_id,
            TransactionStatus.REJECTED.value,
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Verification failed: {str(e)}",
        )


@router.post("/{session_id}/complete")
async def complete_verification(session_id: str) -> Dict[str, Any]:
    """Mark verification as complete and finalize transaction"""
    
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Session {session_id} not found",
        )
    
    # Close video call room
    await video_call_service.close_room(session_id)
    
    return {
        "session_id": session_id,
        "status": session["status"],
        "message": "Verification completed",
    }


from datetime import timedelta
