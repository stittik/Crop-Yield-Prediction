"""
Intent Verification Agent
Uses LLM (Grok-4/Claude-4/Gemini 2.5) to verify transaction intent
Asks: "What is this money for?" and "Confirm beneficiary name verbally"
Detects coercion, confusion, or fraud indicators
"""

import asyncio
import random
from typing import Dict, Any, List
import structlog

from app.models.schemas import IntentVerificationResult
from app.core.config import settings

logger = structlog.get_logger()


class IntentVerificationAgent:
    """
    Agent 5: Intent Verification using LLM
    Conversational AI to verify transaction purpose and detect fraud
    """
    
    def __init__(self):
        self.llm_provider = settings.LLM_PROVIDER
        logger.info("intent_verification_agent_initialized", provider=self.llm_provider)
    
    async def verify(
        self,
        session_id: str,
        customer_id: str,
        beneficiary_name: str,
        amount: float,
    ) -> IntentVerificationResult:
        """
        Verify transaction intent through conversation
        
        In production, this would:
        1. Ask "What is this money for?"
        2. Ask "Please confirm the beneficiary name"
        3. Transcribe answers via STT
        4. Analyze with LLM for:
           - Clear intent
           - Beneficiary name match
           - Signs of coercion
           - Confusion or uncertainty
           - Fraud indicators
        5. Generate confidence score
        """
        logger.info(
            "intent_verification_started",
            session_id=session_id,
            customer_id=customer_id,
            amount=amount,
        )
        
        # Simulate conversation time
        await asyncio.sleep(random.uniform(3.0, 6.0))
        
        # Simulate conversation
        conversation = await self._conduct_conversation(
            session_id, beneficiary_name, amount
        )
        
        # Analyze with LLM
        result = await self._analyze_intent(
            conversation, beneficiary_name, amount
        )
        
        logger.info(
            "intent_verification_completed",
            session_id=session_id,
            intent_clear=result.intent_clear,
            beneficiary_confirmed=result.beneficiary_confirmed,
            red_flags=len(result.red_flags),
        )
        
        return result
    
    async def _conduct_conversation(
        self, session_id: str, beneficiary_name: str, amount: float
    ) -> Dict[str, str]:
        """
        Simulate conversation with customer
        
        In production:
        1. Play questions via TTS
        2. Record answers
        3. Transcribe via STT (Deepgram/AssemblyAI)
        """
        # Mock conversation scenarios
        scenarios = [
            "clear_legitimate",
            "clear_confirmed",
            "unclear_hesitant",
            "coercion_detected",
            "wrong_beneficiary",
        ]
        
        scenario = random.choices(
            scenarios,
            weights=[0.70, 0.15, 0.08, 0.04, 0.03],
            k=1
        )[0]
        
        conversations = {
            "clear_legitimate": {
                "purpose": "I am paying for my daughter's college fees",
                "beneficiary": f"Yes, the beneficiary is {beneficiary_name}",
                "scenario": "clear_legitimate",
            },
            "clear_confirmed": {
                "purpose": "This is payment for a business invoice",
                "beneficiary": f"Confirmed, sending to {beneficiary_name}",
                "scenario": "clear_confirmed",
            },
            "unclear_hesitant": {
                "purpose": "Um... I think it's for... some payment",
                "beneficiary": "I'm not sure... maybe that's the name?",
                "scenario": "unclear_hesitant",
            },
            "coercion_detected": {
                "purpose": "Someone asked me to send this money",
                "beneficiary": "They told me to send it to this person",
                "scenario": "coercion_detected",
            },
            "wrong_beneficiary": {
                "purpose": "Payment for services",
                "beneficiary": "The beneficiary is John Smith",  # Wrong name
                "scenario": "wrong_beneficiary",
            },
        }
        
        return conversations[scenario]
    
    async def _analyze_intent(
        self,
        conversation: Dict[str, str],
        expected_beneficiary: str,
        amount: float,
    ) -> IntentVerificationResult:
        """
        Analyze conversation using LLM
        
        In production:
        1. Send conversation to LLM (Grok-4/Claude-4/Gemini)
        2. Use structured prompt for analysis
        3. Extract intent clarity, beneficiary confirmation, red flags
        4. Calculate confidence score
        """
        scenario = conversation["scenario"]
        
        # Analyze based on scenario
        if scenario == "clear_legitimate":
            intent_clear = True
            beneficiary_confirmed = True
            confidence = random.uniform(0.92, 0.99)
            red_flags = []
            sentiment_score = random.uniform(0.7, 0.9)
            
        elif scenario == "clear_confirmed":
            intent_clear = True
            beneficiary_confirmed = True
            confidence = random.uniform(0.88, 0.96)
            red_flags = []
            sentiment_score = random.uniform(0.6, 0.85)
            
        elif scenario == "unclear_hesitant":
            intent_clear = False
            beneficiary_confirmed = False
            confidence = random.uniform(0.45, 0.70)
            red_flags = ["unclear_purpose", "hesitant_response", "low_confidence"]
            sentiment_score = random.uniform(0.3, 0.6)
            
        elif scenario == "coercion_detected":
            intent_clear = False
            beneficiary_confirmed = False
            confidence = random.uniform(0.20, 0.50)
            red_flags = [
                "possible_coercion",
                "third_party_instruction",
                "suspicious_language",
                "high_risk",
            ]
            sentiment_score = random.uniform(0.1, 0.4)
            
        else:  # wrong_beneficiary
            intent_clear = True
            beneficiary_confirmed = False
            confidence = random.uniform(0.35, 0.65)
            red_flags = ["beneficiary_mismatch", "name_confusion"]
            sentiment_score = random.uniform(0.4, 0.7)
        
        # Create transcript
        transcript = f"""
Agent: What is this money for?
Customer: {conversation['purpose']}

Agent: Please confirm the beneficiary name.
Customer: {conversation['beneficiary']}
"""
        
        # LLM analysis details
        details = {
            "llm_provider": self.llm_provider,
            "llm_model": settings.LLM_MODEL,
            "purpose_clarity_score": random.uniform(0.6, 0.95) if intent_clear else random.uniform(0.2, 0.6),
            "beneficiary_match_score": random.uniform(0.85, 0.99) if beneficiary_confirmed else random.uniform(0.1, 0.5),
            "language_consistency": random.uniform(0.7, 0.95),
            "response_time_seconds": random.uniform(2.0, 8.0),
            "keywords_detected": self._extract_keywords(conversation["purpose"]),
            "sentiment_analysis": {
                "score": sentiment_score,
                "label": "positive" if sentiment_score > 0.6 else "negative" if sentiment_score < 0.4 else "neutral",
            },
            "coercion_indicators": len([f for f in red_flags if "coercion" in f]) > 0,
        }
        
        return IntentVerificationResult(
            intent_clear=intent_clear,
            confidence=confidence,
            beneficiary_confirmed=beneficiary_confirmed,
            purpose_stated=len(conversation["purpose"]) > 10,
            red_flags=red_flags,
            transcript=transcript.strip(),
            sentiment_score=sentiment_score,
            details=details,
        )
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract key phrases from text"""
        # Mock keyword extraction
        keywords = [
            "payment", "fees", "college", "business", "invoice",
            "services", "purchase", "loan", "family", "friend"
        ]
        return [kw for kw in keywords if kw in text.lower()]
    
    async def analyze_with_llm(self, prompt: str) -> Dict[str, Any]:
        """
        Call LLM for analysis
        
        In production:
        - Use LangChain to call Grok-4/Claude-4/Gemini
        - Structured output with JSON schema
        - Retry logic and error handling
        """
        # Mock LLM call
        # In production:
        # from langchain_openai import ChatOpenAI
        # from langchain_anthropic import ChatAnthropic
        # from langchain_google_genai import ChatGoogleGenerativeAI
        #
        # if self.llm_provider == "openai":
        #     llm = ChatOpenAI(model=settings.LLM_MODEL, temperature=settings.LLM_TEMPERATURE)
        # elif self.llm_provider == "anthropic":
        #     llm = ChatAnthropic(model=settings.LLM_MODEL, temperature=settings.LLM_TEMPERATURE)
        # else:
        #     llm = ChatGoogleGenerativeAI(model=settings.LLM_MODEL, temperature=settings.LLM_TEMPERATURE)
        #
        # response = await llm.ainvoke(prompt)
        # return parse_llm_response(response)
        
        return {
            "intent_clear": True,
            "confidence": 0.92,
            "red_flags": [],
        }
    
    def create_analysis_prompt(
        self, conversation: str, beneficiary: str, amount: float
    ) -> str:
        """
        Create structured prompt for LLM analysis
        """
        return f"""
You are a fraud detection AI analyzing a transaction verification conversation.

Transaction Details:
- Amount: ₹{amount:,.2f}
- Expected Beneficiary: {beneficiary}

Conversation:
{conversation}

Analyze the conversation and provide:
1. Is the transaction intent clear and legitimate? (yes/no)
2. Did the customer confirm the correct beneficiary name? (yes/no)
3. Confidence score (0.0 to 1.0)
4. Any red flags or suspicious indicators
5. Sentiment analysis (positive/neutral/negative)

Look for signs of:
- Coercion or pressure
- Confusion or uncertainty
- Beneficiary name mismatch
- Vague or evasive answers
- Third-party instructions

Respond in JSON format:
{{
    "intent_clear": boolean,
    "beneficiary_confirmed": boolean,
    "confidence": float,
    "red_flags": [string],
    "sentiment": string,
    "reasoning": string
}}
"""
