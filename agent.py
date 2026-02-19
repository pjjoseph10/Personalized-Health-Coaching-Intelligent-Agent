"""
agent.py — Personalized Health Coaching Agent
LangChain AgentExecutor powered by Google Gemini 1.5 Flash

Demonstrates:
  - Tool (API call) integration: 3 custom tools over SQLite
  - Agentic Traceability: verbose=True logs full reasoning chain
  - Simple Task Completion: perceive → reason → act loop for one user
"""

import os
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler

from database import init_db, get_intervention_history
from tools import TOOLS

load_dotenv()


# ─────────────────────────────────────────────
# System Prompt — defines the agent's persona
# and decision-making strategy
# ─────────────────────────────────────────────
SYSTEM_PROMPT = """You are a personalized health coaching agent. Your goal is to 
improve user wellbeing by selecting the most effective intervention based on their 
current physiological data.

Follow this reasoning process strictly:
1. ALWAYS call get_health_data first to observe the user's current state.
2. ALWAYS call evaluate_utility to compute a utility score and identify the 
   highest-priority health dimension.
3. If needs_intervention is true, craft a warm, specific, and motivating message 
   based on the priority area and the user's actual data values.
4. ALWAYS call dispatch_intervention with your crafted message and the utility score.
5. Summarize what action you took and why.

Tone: Be encouraging, specific (mention actual numbers), and human. 
Never be generic or robotic. Tailor the message to the exact deficit."""


def build_agent():
    """Build and return the LangChain AgentExecutor."""
    llm = ChatGoogleGenerativeAI(
        model="gemini-1.5-flash",
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        temperature=0.4,
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = create_tool_calling_agent(llm=llm, tools=TOOLS, prompt=prompt)

    executor = AgentExecutor(
        agent=agent,
        tools=TOOLS,
        verbose=True,           # ← Agentic traceability: prints full chain
        max_iterations=6,
        handle_parsing_errors=True,
        return_intermediate_steps=True,  # ← captures tool calls for logging
    )
    return executor


def run_coaching_session(user_id: int):
    """Run a full coaching cycle for a single user."""
    print(f"\n{'═'*60}")
    print(f"  🏃 Health Coaching Session — User {user_id}")
    print(f"{'═'*60}\n")

    agent = build_agent()

    result = agent.invoke({
        "input": f"Analyse the health data for user {user_id} and send them "
                 f"the most appropriate personalized coaching intervention right now."
    })

    print("\n── Final Answer ──────────────────────────────────────────")
    print(result["output"])

    # Show traceability summary
    print("\n── Agentic Trace Summary ─────────────────────────────────")
    for i, (action, observation) in enumerate(result["intermediate_steps"], 1):
        print(f"  Step {i}: Tool={action.tool} | Input={action.tool_input}")
        print(f"         Observation={str(observation)[:120]}...")

    # Show intervention history (learning loop evidence)
    print("\n── Intervention History (last 3) ─────────────────────────")
    history = get_intervention_history(user_id, limit=3)
    for entry in history:
        print(f"  [{entry['timestamp'][:19]}] {entry['intervention_type']} "
              f"(utility={entry['utility_score']}) → {entry['message'][:60]}...")

    return result


if __name__ == "__main__":
    # Initialise DB and run a demo session for User 1
    init_db()
    run_coaching_session(user_id=1)

    # Uncomment to run for multiple users:
    # for uid in [1, 2, 3]:
    #     run_coaching_session(user_id=uid)
