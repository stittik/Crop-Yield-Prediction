import hashlib
import hmac
import secrets
from cryptography.fernet import Fernet
from typing import List
import requests
from .config import settings

# Encryption utilities
def generate_key() -> bytes:
    return Fernet.generate_key()

def encrypt_data(data: str, key: bytes) -> str:
    f = Fernet(key)
    return f.encrypt(data.encode()).decode()

def decrypt_data(encrypted_data: str, key: bytes) -> str:
    f = Fernet(key)
    return f.decrypt(encrypted_data.encode()).decode()

# Hashing for secret questions
def hash_answer(answer: str, salt: str = None) -> str:
    if not salt:
        salt = secrets.token_hex(16)
    return hashlib.sha256((answer + salt).encode()).hexdigest() + ":" + salt

def verify_answer(answer: str, hashed_answer: str) -> bool:
    stored_hash, salt = hashed_answer.split(":")
    return stored_hash == hashlib.sha256((answer + salt).encode()).hexdigest()

# Mock integrations (replace with real API calls)
async def call_daily_api(action: str, **kwargs) -> dict:
    # Mock Daily.co API
    if action == "create_room":
        return {"url": f"https://daily.co/{secrets.token_hex(8)}", "token": secrets.token_hex(32)}
    return {"status": "success"}

async def call_iproov_api(video_data: bytes, selfie_hash: str) -> dict:
    # Mock iProov GPR API
    return {"liveness_passed": True, "face_match_confidence": 0.98, "pad_level": 2}

async def call_pindrop_api(audio_data: bytes, enrollment_id: str) -> dict:
    # Mock Pindrop Passport API
    return {"voice_match_confidence": 0.97, "spoof_detection": "PASS"}

async def call_deepgram_api(audio_data: bytes) -> str:
    # Mock Deepgram STT
    return "What is this money for? Confirm beneficiary name verbally."

async def call_vault_api(action: str, user_id: str, **kwargs) -> dict:
    # Mock Hashicorp Vault API
    if action == "get_secret_questions":
        return {"questions": ["What is your mother's maiden name?", "What was your first pet's name?"]}
    return {"status": "success"}

# Prometheus metrics
from prometheus_client import Counter, Histogram

REQUEST_COUNT = Counter('request_count', 'Total requests', ['method', 'endpoint'])
RESPONSE_TIME = Histogram('response_time_seconds', 'Response time', ['endpoint'])