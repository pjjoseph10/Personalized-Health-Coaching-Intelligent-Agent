# Personalized Health Coaching Agent
## Deliverable 2 — Initial Implementation

### Setup

```bash
pip install langchain langchain-google-genai fastapi uvicorn sqlalchemy python-dotenv
```

### Configure API Key
Create a `.env` file in the project root:
```
GOOGLE_API_KEY=your_gemini_api_key_here
```
Get your free key at: https://aistudio.google.com/app/apikey

### Run the Agent (CLI demo)
```bash
python agent.py
```

### Run the API Server
```bash
uvicorn main:app --reload
```
Then visit: http://localhost:8000/docs

### Project Structure
```
health_coach_agent/
├── .env                  # API keys (never commit this)
├── README.md
├── database.py           # SQLite setup and mock data seeding
├── tools.py              # LangChain tools (get_health_data, evaluate_utility, dispatch_intervention)
├── agent.py              # LangChain AgentExecutor with Gemini — CLI demo
└── main.py               # FastAPI server exposing the agent via REST
```

### Sample Output (LangChain Trace)
When you run `agent.py`, you will see verbose LangChain tracing like:

```
> Entering new AgentExecutor chain...
Thought: I need to check the user's health data first.
Action: get_health_data
Action Input: {"user_id": 1}
Observation: {"steps": 3200, "sleep_hours": 5.5, "water_glasses": 4, "habit_streak": 2}
Thought: Sleep is critically low and steps are below target. I should prioritize sleep.
Action: evaluate_utility
Action Input: {"steps": 3200, "sleep_hours": 5.5, "water_glasses": 4, "habit_streak": 2}
Observation: {"priority": "sleep", "utility_score": 0.38, "recommendation": "sleep_intervention"}
Thought: I now have enough to dispatch a personalized intervention.
Action: dispatch_intervention
Action Input: {"user_id": 1, "message": "You've only had 5.5 hours of sleep. Try to wind down by 10pm tonight — your body recovers best with 7-8 hours.", "intervention_type": "sleep"}
Observation: Intervention dispatched and logged successfully.
Final Answer: Sent a sleep-focused intervention to User 1 based on low sleep (5.5h) and below-target steps (3200).
> Finished chain.
```
