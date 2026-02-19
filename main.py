"""
main.py — FastAPI REST API for the Health Coaching Agent

Endpoints:
  POST /coach/{user_id}         — Run a coaching session for a user
  GET  /history/{user_id}       — Get intervention history for a user
  POST /feedback                — Submit user feedback (closes learning loop)
  GET  /health                  — Health check
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

from database import init_db, get_latest_health_data, get_intervention_history, get_connection
from agent import build_agent

app = FastAPI(
    title="Personalized Health Coaching Agent",
    description="LangChain + Gemini powered health coaching agent with agentic traceability.",
    version="0.1.0"
)


# ─────────────────────────────────────────────
# Startup: initialise database
# ─────────────────────────────────────────────
@app.on_event("startup")
def startup_event():
    init_db()
    print("[API] Database ready.")


# ─────────────────────────────────────────────
# Request / Response Models
# ─────────────────────────────────────────────
class CoachingResponse(BaseModel):
    user_id: int
    final_answer: str
    trace_steps: list
    intervention_dispatched: bool


class FeedbackRequest(BaseModel):
    intervention_id: int
    user_response: str  # "clicked", "ignored", "completed"


class FeedbackResponse(BaseModel):
    message: str
    intervention_id: int
    user_response: str


# ─────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────
@app.get("/health")
def health_check():
    return {"status": "ok", "agent": "Health Coaching Agent v0.1"}


@app.get("/users/{user_id}/data")
def get_user_health_data(user_id: int):
    """Get the latest health snapshot for a user (sensor data)."""
    data = get_latest_health_data(user_id)
    if "error" in data:
        raise HTTPException(status_code=404, detail=data["error"])
    return data


@app.post("/coach/{user_id}", response_model=CoachingResponse)
def run_coaching_session(user_id: int):
    """
    Run a full agentic coaching cycle for the given user.
    The agent will: perceive health data → evaluate utility → dispatch intervention.
    Returns the full reasoning trace for traceability.
    """
    try:
        agent = build_agent()
        result = agent.invoke({
            "input": f"Analyse the health data for user {user_id} and send them "
                     f"the most appropriate personalized coaching intervention right now."
        })

        # Extract trace for response
        trace_steps = [
            {
                "step": i + 1,
                "tool": action.tool,
                "input": action.tool_input,
                "observation": str(obs)[:300]
            }
            for i, (action, obs) in enumerate(result.get("intermediate_steps", []))
        ]

        return CoachingResponse(
            user_id=user_id,
            final_answer=result["output"],
            trace_steps=trace_steps,
            intervention_dispatched=any(
                step["tool"] == "dispatch_intervention" for step in trace_steps
            )
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/history/{user_id}")
def get_user_history(user_id: int, limit: int = 10):
    """Get intervention history for a user — supports learning loop analysis."""
    history = get_intervention_history(user_id, limit=limit)
    return {"user_id": user_id, "history": history}


@app.post("/feedback", response_model=FeedbackResponse)
def submit_feedback(feedback: FeedbackRequest):
    """
    Submit user feedback on an intervention (clicked / ignored / completed).
    This closes the learning loop — feedback will be used to update utility
    weights in Deliverable 3.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE interventions SET user_response = ? WHERE id = ?",
        (feedback.user_response, feedback.intervention_id)
    )
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Intervention not found.")
    conn.commit()
    conn.close()

    return FeedbackResponse(
        message="Feedback recorded. Utility weights will adapt in next session.",
        intervention_id=feedback.intervention_id,
        user_response=feedback.user_response,
    )
