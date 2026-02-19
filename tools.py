"""
tools.py — LangChain Tool definitions for the Health Coaching Agent

Three tools form the agent's action space:
  1. get_health_data      → Sensor/perception layer (reads SQLite)
  2. evaluate_utility     → Reasoning layer (utility function)
  3. dispatch_intervention → Actuator layer (logs & sends notification)
"""

import json
from langchain.tools import tool
from database import get_latest_health_data, log_intervention


# ─────────────────────────────────────────────
# TOOL 1: Perception — fetch health sensor data
# ─────────────────────────────────────────────
@tool
def get_health_data(user_id: int) -> str:
    """
    Fetches the latest health snapshot for a given user from the database.
    Returns steps, sleep hours, water glasses consumed, habit streak, and goals.
    Always call this tool first before making any decisions.

    Args:
        user_id: The integer ID of the user (e.g., 1, 2, or 3).
    """
    data = get_latest_health_data(user_id)
    if "error" in data:
        return data["error"]
    return json.dumps(data, indent=2)


# ─────────────────────────────────────────────
# TOOL 2: Reasoning — utility function evaluation
# ─────────────────────────────────────────────
@tool
def evaluate_utility(
    steps: int,
    sleep_hours: float,
    water_glasses: int,
    habit_streak: int,
    step_goal: int = 8000,
    sleep_goal: float = 7.5,
    water_goal: int = 8
) -> str:
    """
    Evaluates the user's health state and computes a utility score (0.0–1.0).
    Identifies the highest-priority dimension for intervention.
    Returns the utility score, priority area, and recommended intervention type.

    Args:
        steps: Steps taken today.
        sleep_hours: Hours of sleep last night.
        water_glasses: Glasses of water consumed today.
        habit_streak: Consecutive days of habit completion.
        step_goal: Daily step target (default 8000).
        sleep_goal: Daily sleep target in hours (default 7.5).
        water_goal: Daily water target in glasses (default 8).
    """
    # Normalise each dimension to [0, 1]
    step_score = min(steps / step_goal, 1.0)
    sleep_score = min(sleep_hours / sleep_goal, 1.0)
    water_score = min(water_glasses / water_goal, 1.0)
    streak_bonus = min(habit_streak / 14, 1.0) * 0.1  # small bonus for consistency

    # Weighted utility — sleep weighted highest (health impact)
    weights = {"sleep": 0.40, "steps": 0.35, "water": 0.25}
    utility = (
        weights["sleep"] * sleep_score +
        weights["steps"] * step_score +
        weights["water"] * water_score +
        streak_bonus
    )
    utility = round(min(utility, 1.0), 3)

    # Determine priority: the most below-target dimension
    deficits = {
        "sleep": sleep_goal - sleep_hours,
        "steps": (step_goal - steps) / 1000,  # normalised
        "water": water_goal - water_glasses,
    }
    priority = max(deficits, key=lambda k: max(deficits[k], 0))

    intervention_map = {
        "sleep": "sleep_intervention",
        "steps": "activity_intervention",
        "water": "hydration_intervention",
    }

    result = {
        "utility_score": utility,
        "priority": priority,
        "recommendation": intervention_map[priority],
        "dimension_scores": {
            "sleep": round(sleep_score, 2),
            "steps": round(step_score, 2),
            "water": round(water_score, 2),
        },
        "needs_intervention": utility < 0.75,
    }
    return json.dumps(result, indent=2)


# ─────────────────────────────────────────────
# TOOL 3: Actuator — dispatch an intervention
# ─────────────────────────────────────────────
@tool
def dispatch_intervention(
    user_id: int,
    message: str,
    intervention_type: str,
    utility_score: float = 0.0
) -> str:
    """
    Dispatches a personalized health coaching message to the user.
    Logs the intervention in the database for traceability and future learning.
    Call this tool last, after you have evaluated the utility.

    Args:
        user_id: The integer ID of the user.
        message: The personalized coaching message to send.
        intervention_type: One of 'sleep_intervention', 'activity_intervention', 'hydration_intervention'.
        utility_score: The utility score computed by evaluate_utility.
    """
    # In production this would call a push notification API (e.g., FCM, Twilio)
    # For D2, we log to DB and print to console
    log_intervention(user_id, intervention_type, message, utility_score)

    print("\n" + "═" * 60)
    print(f"  📲 INTERVENTION DISPATCHED")
    print(f"  User ID   : {user_id}")
    print(f"  Type      : {intervention_type}")
    print(f"  Utility   : {utility_score}")
    print(f"  Message   : {message}")
    print("═" * 60 + "\n")

    return "Intervention dispatched and logged successfully."


# Export all tools as a list for the agent
TOOLS = [get_health_data, evaluate_utility, dispatch_intervention]
