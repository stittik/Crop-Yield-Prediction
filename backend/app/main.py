from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import logging
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from .config import settings
from .models import (
    WebhookPayload, APIResponse, VideoCallInitResponse,
    CheckStatusResponse, Transaction, TransactionState
)
from .agents import run_security_checks
from .utils import REQUEST_COUNT, RESPONSE_TIME

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Anti-Fraud Video Agent API for Indian Banks/UPI Apps"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to specific domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage (use Redis/PostgreSQL in production)
transaction_states = {}

@app.get("/")
async def root():
    return {"message": f"{settings.APP_NAME} v{settings.VERSION}"}

@app.post("/webhook/transaction", response_model=APIResponse)
async def transaction_webhook(payload: WebhookPayload, background_tasks: BackgroundTasks):
    REQUEST_COUNT.labels(method="POST", endpoint="/webhook/transaction").inc()

    # Validate transaction amount
    if payload.amount < 50000:
        raise HTTPException(status_code=400, detail="Transaction amount must be >= ₹50,000")

    # Create transaction state
    transaction = Transaction(
        transaction_id=payload.transaction_id,
        user_id=payload.user_id,
        amount=payload.amount,
        beneficiary_name=payload.beneficiary_name,
        beneficiary_account=payload.beneficiary_account
    )
    state = TransactionState(transaction=transaction)
    transaction_states[payload.transaction_id] = state

    # Run security checks asynchronously
    background_tasks.add_task(process_transaction, payload.transaction_id)

    logger.info(f"Received transaction webhook: {payload.transaction_id}")
    return APIResponse(
        success=True,
        message="Transaction received, security checks initiated",
        data={"transaction_id": payload.transaction_id}
    )

@app.post("/transaction/initiate", response_model=VideoCallInitResponse)
async def initiate_transaction(transaction: Transaction):
    REQUEST_COUNT.labels(method="POST", endpoint="/transaction/initiate").inc()

    if transaction.amount < 50000:
        raise HTTPException(status_code=400, detail="Transaction amount must be >= ₹50,000")

    state = TransactionState(transaction=transaction)
    transaction_states[transaction.transaction_id] = state

    # Run security checks
    updated_state = await run_security_checks(state)
    transaction_states[transaction.transaction_id] = updated_state

    if updated_state.video_room_url and updated_state.video_token:
        return VideoCallInitResponse(
            room_url=updated_state.video_room_url,
            token=updated_state.video_token,
            transaction_id=transaction.transaction_id
        )
    else:
        raise HTTPException(status_code=500, detail="Failed to initiate video call")

@app.get("/transaction/{transaction_id}/status", response_model=CheckStatusResponse)
async def get_transaction_status(transaction_id: str):
    REQUEST_COUNT.labels(method="GET", endpoint="/transaction/{transaction_id}/status").inc()

    if transaction_id not in transaction_states:
        raise HTTPException(status_code=404, detail="Transaction not found")

    state = transaction_states[transaction_id]
    duration = None
    if state.end_time and state.start_time:
        duration = state.end_time - state.start_time

    return CheckStatusResponse(
        transaction_id=transaction_id,
        status=state.overall_status,
        checks=state.checks,
        duration=duration
    )

@app.get("/metrics")
async def metrics():
    return JSONResponse(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )

async def process_transaction(transaction_id: str):
    if transaction_id in transaction_states:
        state = transaction_states[transaction_id]
        updated_state = await run_security_checks(state)
        transaction_states[transaction_id] = updated_state
        logger.info(f"Processed transaction {transaction_id}: {updated_state.overall_status}")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )