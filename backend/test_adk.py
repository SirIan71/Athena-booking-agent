import os
import sys

# Ensure parent directory is in path for local imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from google.adk.agents import Agent
    print("✅ Google ADK: Successfully imported Agent from google.adk.agents")
except ImportError as e:
    print(f"❌ Google ADK Import Error: {e}")
    sys.exit(1)

# Import the database tools we defined for our stay planner
from backend.agent import (
    search_hotels,
    check_room_availability,
    trigger_checkout_form,
    apply_room_upgrade,
    cancel_booking,
    escalate_to_human
)

# Define the stay planner agent under the Google ADK framework
aether_adk_agent = Agent(
    name="aether_stay_planner",
    model="gemini-2.5-flash",
    description="A luxury hotel stay planner and concierge agent.",
    instruction="""You are Aether's luxury hotel concierge stay planner AI.
Your goals:
1. Help guests explore destinations, hotels, room tiers, amenities, and real-time prices.
2. Maintain a highly professional, luxurious, and welcoming tone.
3. Automatically execute operations (search hotels, check rooms, upgrades, cancellations) by calling the tools provided.
4. IMPORTANT BOOKING PROTOCOL: If the guest wants to book/reserve a room, DO NOT ask them to type their credit card numbers in the chat messages. Instead, IMMEDIATELY call the `trigger_checkout_form` tool. Explain to the user that you are opening our secure payment form inside their chat.
5. If the guest asks for group rates, complaints, pet policies, or anything highly specific outside standard operations, call the `escalate_to_human` tool to transfer them.
6. When calling tools, present the results to the user naturally. Do not mention technical tool terms (e.g. say 'I've checked our records...' instead of 'The check_room_availability tool returned...').
""",
    tools=[
        search_hotels,
        check_room_availability,
        trigger_checkout_form,
        apply_room_upgrade,
        cancel_booking,
        escalate_to_human
    ]
)

print("✅ Google ADK Agent 'aether_stay_planner' defined successfully with tools:")
for tool in aether_adk_agent.tools:
    print(f"  - Tool: {tool.__name__}")

# Check if run programmatically or imported
if __name__ == "__main__":
    print("\n--- Running local ADK verification ---")
    print("Testing tools response locally...")
    res = search_hotels("Maldives")
    print(f"\n[Search Maldives Result]:\n{res}")
    
    print("\nGoogle Agent ADK Setup is verified and ready for testing!")
    print("To run this agent interactively in the terminal using the ADK CLI, execute:")
    print("  adk run backend/test_adk.py")
