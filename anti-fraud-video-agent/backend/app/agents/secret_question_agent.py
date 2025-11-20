"""
Secret Question Agent
Asks one random question from 300+ pre-collected private questions
Answers stored encrypted in HashiCorp Vault - zero-knowledge security
"""

import asyncio
import random
from typing import Dict, Any, List
import structlog
from datetime import datetime

from app.models.schemas import SecretQuestionResult
from app.core.config import settings
from app.services.vault_service import VaultService

logger = structlog.get_logger()


class SecretQuestionAgent:
    """
    Agent 4: Secret Question Verification
    Asks private questions only the real customer knows
    300+ questions collected during onboarding, stored encrypted
    """
    
    def __init__(self):
        self.vault_service = VaultService()
        logger.info("secret_question_agent_initialized")
    
    async def verify(self, session_id: str, customer_id: str) -> SecretQuestionResult:
        """
        Verify customer using secret question
        
        In production, this would:
        1. Retrieve encrypted Q&A from Vault
        2. Select random question
        3. Ask via voice/text in video call
        4. Receive answer via STT
        5. Compare with stored answer (exact or semantic match)
        6. Calculate confidence based on similarity
        """
        logger.info(
            "secret_question_verification_started",
            session_id=session_id,
            customer_id=customer_id,
        )
        
        # Simulate processing time (includes STT and answer comparison)
        await asyncio.sleep(random.uniform(2.5, 5.0))
        
        # Get random question for customer
        question = await self._get_random_question(customer_id)
        
        # Simulate receiving answer via STT
        user_answer = await self._get_user_answer(session_id)
        
        # Verify answer
        result = await self._verify_answer(
            customer_id, question["id"], question["answer"], user_answer
        )
        
        logger.info(
            "secret_question_verification_completed",
            session_id=session_id,
            correct=result.correct,
            confidence=result.confidence,
        )
        
        return result
    
    async def _get_random_question(self, customer_id: str) -> Dict[str, Any]:
        """
        Retrieve random secret question from Vault
        
        In production:
        1. Fetch all question IDs for customer from Vault
        2. Select random question
        3. Decrypt question and answer
        """
        # Mock: simulate retrieving from Vault
        # In production: vault_service.get_secret(f"customers/{customer_id}/questions")
        
        questions = self._get_sample_questions()
        selected = random.choice(questions)
        
        return {
            "id": f"Q_{customer_id}_{random.randint(1, 300)}",
            "question": selected["question"],
            "answer": selected["answer"],
            "category": selected["category"],
        }
    
    async def _get_user_answer(self, session_id: str) -> str:
        """
        Get user's answer via speech-to-text
        
        In production:
        1. Receive audio from WebSocket
        2. Send to Deepgram/AssemblyAI for STT
        3. Return transcribed text
        """
        # Mock: simulate various answer scenarios
        scenarios = [
            "correct_exact",
            "correct_semantic",
            "incorrect",
            "unclear",
        ]
        
        scenario = random.choices(
            scenarios,
            weights=[0.60, 0.25, 0.10, 0.05],  # Weighted probabilities
            k=1
        )[0]
        
        if scenario == "correct_exact":
            return "EXACT_MATCH"
        elif scenario == "correct_semantic":
            return "SEMANTIC_MATCH"
        elif scenario == "incorrect":
            return "WRONG_ANSWER"
        else:
            return "UNCLEAR_ANSWER"
    
    async def _verify_answer(
        self,
        customer_id: str,
        question_id: str,
        correct_answer: str,
        user_answer: str,
    ) -> SecretQuestionResult:
        """
        Verify user's answer against stored answer
        Uses both exact matching and semantic similarity
        """
        response_time = random.uniform(2.0, 8.0)
        
        # Determine correctness based on mock answer
        if user_answer == "EXACT_MATCH":
            correct = True
            confidence = random.uniform(0.95, 0.99)
            semantic_similarity = 1.0
        elif user_answer == "SEMANTIC_MATCH":
            correct = True
            confidence = random.uniform(0.85, 0.94)
            semantic_similarity = random.uniform(0.80, 0.95)
        elif user_answer == "WRONG_ANSWER":
            correct = False
            confidence = random.uniform(0.30, 0.60)
            semantic_similarity = random.uniform(0.20, 0.50)
        else:  # UNCLEAR_ANSWER
            correct = False
            confidence = random.uniform(0.40, 0.70)
            semantic_similarity = random.uniform(0.30, 0.60)
        
        details = {
            "question_id": question_id,
            "answer_length": random.randint(5, 50),
            "stt_confidence": random.uniform(0.85, 0.98),
            "exact_match": user_answer == "EXACT_MATCH",
            "semantic_match": user_answer in ["EXACT_MATCH", "SEMANTIC_MATCH"],
            "response_clarity": random.uniform(0.7, 0.95),
        }
        
        return SecretQuestionResult(
            correct=correct,
            confidence=confidence,
            question_id=question_id,
            response_time_seconds=response_time,
            semantic_similarity=semantic_similarity,
            details=details,
        )
    
    def _get_sample_questions(self) -> List[Dict[str, str]]:
        """
        Sample secret questions (300+ in production)
        These are collected during customer onboarding
        """
        return [
            {
                "question": "What was the name of your first pet?",
                "answer": "fluffy",
                "category": "personal",
            },
            {
                "question": "What is your mother's maiden name?",
                "answer": "sharma",
                "category": "family",
            },
            {
                "question": "What was the name of your primary school?",
                "answer": "delhi public school",
                "category": "education",
            },
            {
                "question": "What is your favorite childhood memory location?",
                "answer": "goa beach",
                "category": "personal",
            },
            {
                "question": "What was your first job title?",
                "answer": "software engineer",
                "category": "professional",
            },
            {
                "question": "What is the name of the street you grew up on?",
                "answer": "mg road",
                "category": "personal",
            },
            {
                "question": "What is your favorite book from childhood?",
                "answer": "harry potter",
                "category": "personal",
            },
            {
                "question": "What was your childhood nickname?",
                "answer": "chotu",
                "category": "personal",
            },
            {
                "question": "What is the name of your best friend from school?",
                "answer": "rahul",
                "category": "personal",
            },
            {
                "question": "What was the make of your first vehicle?",
                "answer": "maruti suzuki",
                "category": "personal",
            },
        ]
    
    async def calculate_semantic_similarity(
        self, answer1: str, answer2: str
    ) -> float:
        """
        Calculate semantic similarity between two answers
        Uses LLM embeddings or sentence transformers
        
        In production:
        1. Generate embeddings for both answers
        2. Calculate cosine similarity
        3. Return similarity score
        """
        # Mock implementation
        # In production: use sentence-transformers or LLM embeddings
        # from sentence_transformers import SentenceTransformer
        # model = SentenceTransformer('all-MiniLM-L6-v2')
        # embeddings = model.encode([answer1, answer2])
        # similarity = cosine_similarity(embeddings[0], embeddings[1])
        
        return random.uniform(0.7, 0.95)
