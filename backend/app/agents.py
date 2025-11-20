from langgraph import StateGraph, END
from langchain.llms import OpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from .models import TransactionState, SecurityCheck, CheckResult, TransactionStatus
from .utils import (
    call_daily_api, call_iproov_api, call_pindrop_api,
    call_deepgram_api, call_vault_api, RESPONSE_TIME
)
from .config import settings
import asyncio
import time
import logging

logger = logging.getLogger(__name__)

# Initialize LLM
llm = OpenAI(model_name=settings.LLM_MODEL, openai_api_key=settings.OPENAI_API_KEY)

# Define the state graph
workflow = StateGraph(TransactionState)

# Node functions for each check
async def initiate_video_call(state: TransactionState) -> TransactionState:
    start_time = time.time()
    room_data = await call_daily_api("create_room")
    state.video_room_url = room_data["url"]
    state.video_token = room_data["token"]
    state.start_time = start_time
    logger.info(f"Initiated video call for transaction {state.transaction.transaction_id}")
    return state

async def liveness_check(state: TransactionState) -> TransactionState:
    # Mock video data - in real implementation, this would come from the video stream
    video_data = b"mock_video_data"
    selfie_hash = "mock_selfie_hash"  # Retrieved from user profile

    result = await call_iproov_api(video_data, selfie_hash)
    check = SecurityCheck(
        check_type="liveness",
        status=CheckResult.PASS if result["liveness_passed"] else CheckResult.FAIL,
        confidence=result["face_match_confidence"],
        details=f"PAD Level {result['pad_level']}"
    )
    state.checks.append(check)
    logger.info(f"Liveness check completed: {check.status}")
    return state

async def face_match_check(state: TransactionState) -> TransactionState:
    # This is combined with liveness in iProov, but separated for clarity
    # In real implementation, face match is part of the liveness response
    check = SecurityCheck(
        check_type="face_match",
        status=CheckResult.PASS,  # Assuming it passes if liveness passes
        confidence=0.98,
        details="Face match against KYC selfie"
    )
    state.checks.append(check)
    logger.info(f"Face match check completed: {check.status}")
    return state

async def voice_biometrics_check(state: TransactionState) -> TransactionState:
    # Mock audio data
    audio_data = b"mock_audio_data"
    enrollment_id = "mock_enrollment_id"

    result = await call_pindrop_api(audio_data, enrollment_id)
    check = SecurityCheck(
        check_type="voice_biometrics",
        status=CheckResult.PASS if result["voice_match_confidence"] > 0.95 else CheckResult.FAIL,
        confidence=result["voice_match_confidence"],
        details=f"Spoof detection: {result['spoof_detection']}"
    )
    state.checks.append(check)
    logger.info(f"Voice biometrics check completed: {check.status}")
    return state

async def secret_question_check(state: TransactionState) -> TransactionState:
    vault_data = await call_vault_api("get_secret_questions", state.transaction.user_id)
    questions = vault_data["questions"]
    # Randomly select one question
    selected_question = questions[0]  # In real implementation, randomize

    # Mock user response - in real implementation, this comes from STT
    user_answer = "mock_answer"
    # Verify against stored hash
    is_correct = True  # Mock verification

    check = SecurityCheck(
        check_type="secret_question",
        status=CheckResult.PASS if is_correct else CheckResult.FAIL,
        confidence=1.0 if is_correct else 0.0,
        details=f"Question: {selected_question}"
    )
    state.checks.append(check)
    logger.info(f"Secret question check completed: {check.status}")
    return state

async def intent_verification_check(state: TransactionState) -> TransactionState:
    # Mock audio data for STT
    audio_data = b"mock_audio_data"
    transcript = await call_deepgram_api(audio_data)

    # Use LLM to verify intent
    prompt = PromptTemplate(
        template="Analyze the following transcript for transaction intent verification. "
                 "Check if the user clearly states the purpose of the money and confirms the beneficiary name. "
                 "Transaction details: Amount {amount} INR to {beneficiary}. "
                 "Transcript: {transcript}. "
                 "Respond with PASS or FAIL and confidence score (0-1).",
        input_variables=["amount", "beneficiary", "transcript"]
    )
    chain = LLMChain(llm=llm, prompt=prompt)
    result = await chain.arun(
        amount=state.transaction.amount,
        beneficiary=state.transaction.beneficiary_name,
        transcript=transcript
    )

    # Parse result
    if "PASS" in result.upper():
        status = CheckResult.PASS
        confidence = 0.95
    else:
        status = CheckResult.FAIL
        confidence = 0.1

    check = SecurityCheck(
        check_type="intent_verification",
        status=status,
        confidence=confidence,
        details=f"Transcript analysis: {transcript[:100]}..."
    )
    state.checks.append(check)
    logger.info(f"Intent verification check completed: {check.status}")
    return state

async def decision_agent(state: TransactionState) -> TransactionState:
    all_passed = all(check.status == CheckResult.PASS for check in state.checks)
    avg_confidence = sum(check.confidence or 0 for check in state.checks) / len(state.checks)

    if all_passed and avg_confidence >= 0.95:
        state.overall_status = TransactionStatus.APPROVED
    elif avg_confidence < 0.95:
        state.overall_status = TransactionStatus.ESCALATED
    else:
        state.overall_status = TransactionStatus.REJECTED

    state.end_time = time.time()
    duration = state.end_time - (state.start_time or state.end_time)
    logger.info(f"Decision made: {state.overall_status}, duration: {duration:.2f}s")
    return state

# Add nodes to the graph
workflow.add_node("initiate_video_call", initiate_video_call)
workflow.add_node("liveness_check", liveness_check)
workflow.add_node("face_match_check", face_match_check)
workflow.add_node("voice_biometrics_check", voice_biometrics_check)
workflow.add_node("secret_question_check", secret_question_check)
workflow.add_node("intent_verification_check", intent_verification_check)
workflow.add_node("decision_agent", decision_agent)

# Define edges
workflow.set_entry_point("initiate_video_call")

# Parallel execution of checks
workflow.add_edge("initiate_video_call", "liveness_check")
workflow.add_edge("initiate_video_call", "face_match_check")
workflow.add_edge("initiate_video_call", "voice_biometrics_check")
workflow.add_edge("initiate_video_call", "secret_question_check")
workflow.add_edge("initiate_video_call", "intent_verification_check")

# All checks converge to decision
workflow.add_edge("liveness_check", "decision_agent")
workflow.add_edge("face_match_check", "decision_agent")
workflow.add_edge("voice_biometrics_check", "decision_agent")
workflow.add_edge("secret_question_check", "decision_agent")
workflow.add_edge("intent_verification_check", "decision_agent")

workflow.add_edge("decision_agent", END)

# Compile the graph
agent_graph = workflow.compile()

async def run_security_checks(transaction_state: TransactionState) -> TransactionState:
    with RESPONSE_TIME.labels(endpoint="security_checks").time():
        result = await agent_graph.ainvoke(transaction_state)
        return result