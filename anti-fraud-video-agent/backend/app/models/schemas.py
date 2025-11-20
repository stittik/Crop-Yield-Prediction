"""
Pydantic models for request/response validation
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class TransactionStatus(str, Enum):
    """Transaction status enum"""
    PENDING = "PENDING"
    VERIFICATION_INITIATED = "VERIFICATION_INITIATED"
    VERIFICATION_IN_PROGRESS = "VERIFICATION_IN_PROGRESS"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ESCALATED = "ESCALATED"
    TIMEOUT = "TIMEOUT"


class AgentStatus(str, Enum):
    """Individual agent status"""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    PASSED = "PASSED"
    FAILED = "FAILED"
    ERROR = "ERROR"


class AgentType(str, Enum):
    """Five security agent types"""
    LIVENESS = "LIVENESS"
    FACE_MATCH = "FACE_MATCH"
    VOICE_BIOMETRICS = "VOICE_BIOMETRICS"
    SECRET_QUESTION = "SECRET_QUESTION"
    INTENT_VERIFICATION = "INTENT_VERIFICATION"


# Transaction Models

class TransactionWebhook(BaseModel):
    """Incoming transaction webhook payload"""
    transaction_id: str = Field(..., description="Unique transaction ID")
    amount: float = Field(..., ge=0, description="Transaction amount in INR")
    currency: str = Field(default="INR", description="Currency code")
    customer_id: str = Field(..., description="Customer ID")
    beneficiary_name: str = Field(..., description="Beneficiary name")
    beneficiary_account: str = Field(..., description="Beneficiary account number")
    timestamp: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None
    
    @validator("amount")
    def validate_amount(cls, v):
        if v < 50000:
            raise ValueError("Amount must be >= ₹50,000 for verification")
        if v > 10000000:
            raise ValueError("Amount exceeds maximum limit")
        return v


class TransactionResponse(BaseModel):
    """Transaction webhook response"""
    transaction_id: str
    status: TransactionStatus
    verification_required: bool
    session_id: Optional[str] = None
    video_call_url: Optional[str] = None
    message: str


# Verification Models

class InitiateVerificationRequest(BaseModel):
    """Request to initiate video verification"""
    transaction_id: str
    customer_id: str
    force_verification: bool = False


class InitiateVerificationResponse(BaseModel):
    """Response with verification session details"""
    session_id: str
    transaction_id: str
    customer_id: str
    video_call_url: str
    video_call_token: str
    expires_at: datetime
    estimated_duration_seconds: int = 25


class AgentResult(BaseModel):
    """Result from individual security agent"""
    agent_type: AgentType
    status: AgentStatus
    confidence: float = Field(..., ge=0.0, le=1.0)
    passed: bool
    execution_time_ms: int
    details: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


class VerificationStatus(BaseModel):
    """Current verification status"""
    session_id: str
    transaction_id: str
    status: TransactionStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    agent_results: List[AgentResult] = []
    overall_confidence: Optional[float] = None
    decision: Optional[str] = None
    decision_reason: Optional[str] = None


class VerificationDecision(BaseModel):
    """Final verification decision"""
    session_id: str
    transaction_id: str
    decision: TransactionStatus  # APPROVED, REJECTED, ESCALATED
    confidence: float
    all_agents_passed: bool
    failed_agents: List[AgentType] = []
    reason: str
    timestamp: datetime


# Agent-Specific Models

class LivenessCheckResult(BaseModel):
    """Liveness detection result"""
    is_live: bool
    confidence: float
    depth_score: float
    pad_level: int = 2
    spoofing_detected: bool
    frame_count: int
    details: Optional[Dict[str, Any]] = None


class FaceMatchResult(BaseModel):
    """Face matching result"""
    matched: bool
    confidence: float
    similarity_score: float
    kyc_image_id: str
    live_image_quality: float
    details: Optional[Dict[str, Any]] = None


class VoiceBiometricsResult(BaseModel):
    """Voice biometrics result"""
    matched: bool
    confidence: float
    speaker_score: float
    enrollment_id: str
    audio_quality: float
    duration_seconds: float
    details: Optional[Dict[str, Any]] = None


class SecretQuestionResult(BaseModel):
    """Secret question verification result"""
    correct: bool
    confidence: float
    question_id: str
    response_time_seconds: float
    semantic_similarity: Optional[float] = None
    details: Optional[Dict[str, Any]] = None


class IntentVerificationResult(BaseModel):
    """Intent verification result"""
    intent_clear: bool
    confidence: float
    beneficiary_confirmed: bool
    purpose_stated: bool
    red_flags: List[str] = []
    transcript: str
    sentiment_score: float
    details: Optional[Dict[str, Any]] = None


# Admin Models

class AdminDashboardStats(BaseModel):
    """Dashboard statistics"""
    total_verifications_today: int
    approved_count: int
    rejected_count: int
    escalated_count: int
    average_duration_seconds: float
    fraud_detection_rate: float
    active_sessions: int
    agent_success_rates: Dict[str, float]


class LiveSession(BaseModel):
    """Live verification session info"""
    session_id: str
    transaction_id: str
    customer_id: str
    amount: float
    started_at: datetime
    current_status: TransactionStatus
    elapsed_seconds: int
    agents_completed: int
    agents_total: int = 5


# WebSocket Messages

class WebSocketMessage(BaseModel):
    """WebSocket message structure"""
    type: str
    session_id: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class VideoFrameMessage(BaseModel):
    """Video frame data"""
    type: str = "video_frame"
    frame_data: str  # Base64 encoded
    frame_number: int
    timestamp: float


class AudioChunkMessage(BaseModel):
    """Audio chunk data"""
    type: str = "audio_chunk"
    audio_data: str  # Base64 encoded
    chunk_number: int
    timestamp: float
    sample_rate: int = 16000


class AnswerMessage(BaseModel):
    """Answer to question"""
    type: str = "answer"
    question_type: str  # "secret" or "intent"
    answer: str
    timestamp: float


# Health Check

class HealthCheck(BaseModel):
    """Health check response"""
    status: str
    version: str
    timestamp: datetime
    services: Dict[str, str]
