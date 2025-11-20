"""
LangGraph Orchestrator for 5 Parallel Security Agents
Manages the state machine and agent execution flow
"""

from typing import TypedDict, Annotated, List, Dict, Any
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolExecutor
import asyncio
import structlog
from datetime import datetime

from app.models.schemas import (
    AgentType, AgentStatus, AgentResult, TransactionStatus,
    VerificationDecision
)
from app.agents.liveness_agent import LivenessAgent
from app.agents.face_match_agent import FaceMatchAgent
from app.agents.voice_agent import VoiceBiometricsAgent
from app.agents.secret_question_agent import SecretQuestionAgent
from app.agents.intent_agent import IntentVerificationAgent
from app.core.config import settings

logger = structlog.get_logger()


class VerificationState(TypedDict):
    """State for verification workflow"""
    session_id: str
    transaction_id: str
    customer_id: str
    amount: float
    beneficiary_name: str
    
    # Agent results
    liveness_result: Dict[str, Any]
    face_match_result: Dict[str, Any]
    voice_result: Dict[str, Any]
    secret_question_result: Dict[str, Any]
    intent_result: Dict[str, Any]
    
    # Overall status
    agent_results: List[AgentResult]
    all_passed: bool
    overall_confidence: float
    decision: str
    decision_reason: str
    
    # Metadata
    started_at: datetime
    completed_at: datetime
    execution_time_ms: int
    errors: List[str]


class AntiFraudOrchestrator:
    """
    Main orchestrator using LangGraph to coordinate 5 parallel security agents
    """
    
    def __init__(self):
        self.liveness_agent = LivenessAgent()
        self.face_match_agent = FaceMatchAgent()
        self.voice_agent = VoiceBiometricsAgent()
        self.secret_question_agent = SecretQuestionAgent()
        self.intent_agent = IntentVerificationAgent()
        
        self.graph = self._build_graph()
        
    def _build_graph(self) -> StateGraph:
        """Build LangGraph state machine"""
        
        workflow = StateGraph(VerificationState)
        
        # Add nodes
        workflow.add_node("initialize", self._initialize_verification)
        workflow.add_node("run_parallel_agents", self._run_parallel_agents)
        workflow.add_node("make_decision", self._make_decision)
        workflow.add_node("escalate", self._escalate_to_human)
        workflow.add_node("finalize", self._finalize_verification)
        
        # Define edges
        workflow.set_entry_point("initialize")
        workflow.add_edge("initialize", "run_parallel_agents")
        workflow.add_edge("run_parallel_agents", "make_decision")
        
        # Conditional edges from decision
        workflow.add_conditional_edges(
            "make_decision",
            self._should_escalate,
            {
                "escalate": "escalate",
                "finalize": "finalize",
            }
        )
        
        workflow.add_edge("escalate", "finalize")
        workflow.add_edge("finalize", END)
        
        return workflow.compile()
    
    async def _initialize_verification(self, state: VerificationState) -> VerificationState:
        """Initialize verification session"""
        logger.info(
            "initializing_verification",
            session_id=state["session_id"],
            transaction_id=state["transaction_id"],
        )
        
        state["started_at"] = datetime.utcnow()
        state["agent_results"] = []
        state["errors"] = []
        state["all_passed"] = False
        state["overall_confidence"] = 0.0
        
        return state
    
    async def _run_parallel_agents(self, state: VerificationState) -> VerificationState:
        """
        Execute all 5 security agents in parallel
        This is the core of the fraud detection system
        """
        logger.info(
            "running_parallel_agents",
            session_id=state["session_id"],
        )
        
        start_time = datetime.utcnow()
        
        # Run all agents concurrently
        tasks = [
            self._run_liveness_agent(state),
            self._run_face_match_agent(state),
            self._run_voice_agent(state),
            self._run_secret_question_agent(state),
            self._run_intent_agent(state),
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        agent_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(
                    "agent_execution_error",
                    agent_index=i,
                    error=str(result),
                )
                state["errors"].append(f"Agent {i} failed: {str(result)}")
            else:
                agent_results.append(result)
        
        state["agent_results"] = agent_results
        
        execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        state["execution_time_ms"] = int(execution_time)
        
        logger.info(
            "parallel_agents_completed",
            session_id=state["session_id"],
            execution_time_ms=execution_time,
            agents_passed=sum(1 for r in agent_results if r.passed),
        )
        
        return state
    
    async def _run_liveness_agent(self, state: VerificationState) -> AgentResult:
        """Run liveness detection agent"""
        start_time = datetime.utcnow()
        
        try:
            result = await self.liveness_agent.verify(
                session_id=state["session_id"],
                customer_id=state["customer_id"],
            )
            
            state["liveness_result"] = result.dict()
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return AgentResult(
                agent_type=AgentType.LIVENESS,
                status=AgentStatus.PASSED if result.is_live else AgentStatus.FAILED,
                confidence=result.confidence,
                passed=result.is_live and result.confidence >= settings.LIVENESS_THRESHOLD,
                execution_time_ms=int(execution_time),
                details=result.dict(),
            )
        except Exception as e:
            logger.error("liveness_agent_error", error=str(e))
            return AgentResult(
                agent_type=AgentType.LIVENESS,
                status=AgentStatus.ERROR,
                confidence=0.0,
                passed=False,
                execution_time_ms=0,
                error_message=str(e),
            )
    
    async def _run_face_match_agent(self, state: VerificationState) -> AgentResult:
        """Run face matching agent"""
        start_time = datetime.utcnow()
        
        try:
            result = await self.face_match_agent.verify(
                session_id=state["session_id"],
                customer_id=state["customer_id"],
            )
            
            state["face_match_result"] = result.dict()
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return AgentResult(
                agent_type=AgentType.FACE_MATCH,
                status=AgentStatus.PASSED if result.matched else AgentStatus.FAILED,
                confidence=result.confidence,
                passed=result.matched and result.confidence >= settings.FACE_MATCH_THRESHOLD,
                execution_time_ms=int(execution_time),
                details=result.dict(),
            )
        except Exception as e:
            logger.error("face_match_agent_error", error=str(e))
            return AgentResult(
                agent_type=AgentType.FACE_MATCH,
                status=AgentStatus.ERROR,
                confidence=0.0,
                passed=False,
                execution_time_ms=0,
                error_message=str(e),
            )
    
    async def _run_voice_agent(self, state: VerificationState) -> AgentResult:
        """Run voice biometrics agent"""
        start_time = datetime.utcnow()
        
        try:
            result = await self.voice_agent.verify(
                session_id=state["session_id"],
                customer_id=state["customer_id"],
            )
            
            state["voice_result"] = result.dict()
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return AgentResult(
                agent_type=AgentType.VOICE_BIOMETRICS,
                status=AgentStatus.PASSED if result.matched else AgentStatus.FAILED,
                confidence=result.confidence,
                passed=result.matched and result.confidence >= settings.VOICE_MATCH_THRESHOLD,
                execution_time_ms=int(execution_time),
                details=result.dict(),
            )
        except Exception as e:
            logger.error("voice_agent_error", error=str(e))
            return AgentResult(
                agent_type=AgentType.VOICE_BIOMETRICS,
                status=AgentStatus.ERROR,
                confidence=0.0,
                passed=False,
                execution_time_ms=0,
                error_message=str(e),
            )
    
    async def _run_secret_question_agent(self, state: VerificationState) -> AgentResult:
        """Run secret question agent"""
        start_time = datetime.utcnow()
        
        try:
            result = await self.secret_question_agent.verify(
                session_id=state["session_id"],
                customer_id=state["customer_id"],
            )
            
            state["secret_question_result"] = result.dict()
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return AgentResult(
                agent_type=AgentType.SECRET_QUESTION,
                status=AgentStatus.PASSED if result.correct else AgentStatus.FAILED,
                confidence=result.confidence,
                passed=result.correct and result.confidence >= 0.85,
                execution_time_ms=int(execution_time),
                details=result.dict(),
            )
        except Exception as e:
            logger.error("secret_question_agent_error", error=str(e))
            return AgentResult(
                agent_type=AgentType.SECRET_QUESTION,
                status=AgentStatus.ERROR,
                confidence=0.0,
                passed=False,
                execution_time_ms=0,
                error_message=str(e),
            )
    
    async def _run_intent_agent(self, state: VerificationState) -> AgentResult:
        """Run intent verification agent"""
        start_time = datetime.utcnow()
        
        try:
            result = await self.intent_agent.verify(
                session_id=state["session_id"],
                customer_id=state["customer_id"],
                beneficiary_name=state["beneficiary_name"],
                amount=state["amount"],
            )
            
            state["intent_result"] = result.dict()
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            passed = (
                result.intent_clear and
                result.beneficiary_confirmed and
                result.confidence >= 0.85 and
                len(result.red_flags) == 0
            )
            
            return AgentResult(
                agent_type=AgentType.INTENT_VERIFICATION,
                status=AgentStatus.PASSED if passed else AgentStatus.FAILED,
                confidence=result.confidence,
                passed=passed,
                execution_time_ms=int(execution_time),
                details=result.dict(),
            )
        except Exception as e:
            logger.error("intent_agent_error", error=str(e))
            return AgentResult(
                agent_type=AgentType.INTENT_VERIFICATION,
                status=AgentStatus.ERROR,
                confidence=0.0,
                passed=False,
                execution_time_ms=0,
                error_message=str(e),
            )
    
    async def _make_decision(self, state: VerificationState) -> VerificationState:
        """
        Make final decision based on all agent results
        ALL agents must pass for approval
        """
        agent_results = state["agent_results"]
        
        # Check if all agents passed
        all_passed = all(result.passed for result in agent_results)
        failed_agents = [
            result.agent_type for result in agent_results if not result.passed
        ]
        
        # Calculate overall confidence (average of all agents)
        if agent_results:
            overall_confidence = sum(r.confidence for r in agent_results) / len(agent_results)
        else:
            overall_confidence = 0.0
        
        state["all_passed"] = all_passed
        state["overall_confidence"] = overall_confidence
        
        # Decision logic
        if all_passed and overall_confidence >= settings.CONFIDENCE_THRESHOLD:
            state["decision"] = TransactionStatus.APPROVED.value
            state["decision_reason"] = "All security checks passed with high confidence"
        elif overall_confidence < 0.70 or len(failed_agents) >= 3:
            state["decision"] = TransactionStatus.REJECTED.value
            state["decision_reason"] = f"Multiple security checks failed: {', '.join(failed_agents)}"
        else:
            state["decision"] = TransactionStatus.ESCALATED.value
            state["decision_reason"] = f"Confidence below threshold or some checks failed: {', '.join(failed_agents)}"
        
        logger.info(
            "decision_made",
            session_id=state["session_id"],
            decision=state["decision"],
            confidence=overall_confidence,
            all_passed=all_passed,
        )
        
        return state
    
    def _should_escalate(self, state: VerificationState) -> str:
        """Determine if human escalation is needed"""
        if state["decision"] == TransactionStatus.ESCALATED.value:
            return "escalate"
        return "finalize"
    
    async def _escalate_to_human(self, state: VerificationState) -> VerificationState:
        """Escalate to human agent for review"""
        logger.info(
            "escalating_to_human",
            session_id=state["session_id"],
            reason=state["decision_reason"],
        )
        
        # In production, this would:
        # 1. Create ticket in support system
        # 2. Notify available human agents
        # 3. Transfer video call to human agent
        # 4. Provide all context and agent results
        
        state["decision_reason"] += " - Escalated to human agent for review"
        
        return state
    
    async def _finalize_verification(self, state: VerificationState) -> VerificationState:
        """Finalize verification and cleanup"""
        state["completed_at"] = datetime.utcnow()
        
        logger.info(
            "verification_finalized",
            session_id=state["session_id"],
            decision=state["decision"],
            execution_time_ms=state["execution_time_ms"],
        )
        
        return state
    
    async def verify_transaction(
        self,
        session_id: str,
        transaction_id: str,
        customer_id: str,
        amount: float,
        beneficiary_name: str,
    ) -> VerificationDecision:
        """
        Main entry point to verify a transaction
        Runs the complete LangGraph workflow
        """
        logger.info(
            "starting_verification",
            session_id=session_id,
            transaction_id=transaction_id,
            amount=amount,
        )
        
        # Initialize state
        initial_state: VerificationState = {
            "session_id": session_id,
            "transaction_id": transaction_id,
            "customer_id": customer_id,
            "amount": amount,
            "beneficiary_name": beneficiary_name,
            "liveness_result": {},
            "face_match_result": {},
            "voice_result": {},
            "secret_question_result": {},
            "intent_result": {},
            "agent_results": [],
            "all_passed": False,
            "overall_confidence": 0.0,
            "decision": "",
            "decision_reason": "",
            "started_at": datetime.utcnow(),
            "completed_at": datetime.utcnow(),
            "execution_time_ms": 0,
            "errors": [],
        }
        
        # Run the graph
        final_state = await self.graph.ainvoke(initial_state)
        
        # Create decision object
        decision = VerificationDecision(
            session_id=session_id,
            transaction_id=transaction_id,
            decision=TransactionStatus(final_state["decision"]),
            confidence=final_state["overall_confidence"],
            all_agents_passed=final_state["all_passed"],
            failed_agents=[
                r.agent_type for r in final_state["agent_results"] if not r.passed
            ],
            reason=final_state["decision_reason"],
            timestamp=final_state["completed_at"],
        )
        
        return decision


# Singleton instance
orchestrator = AntiFraudOrchestrator()
