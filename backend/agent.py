import os
import re
import json
from typing import Dict, List, Optional
import google.generativeai as genai
import openai
from dotenv import load_dotenv

from .database import db, HOTELS
from .calendar_service import send_calendar_invites

# Load environment variables from .env
load_dotenv()

# Retrieve API Keys
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# Configure Google GenAI SDK if key is present (for secondary fallback)
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# ==========================================
# 🛠️ AGENT TOOLS (FUNCTION CALLING) DEFINITIONS
# ==========================================

def search_hotels(query: str = "") -> str:
    """
    Search and find available hotels and luxury resorts in Aether's catalog.
    
    Args:
        query: Keywords to search by hotel name, location, rating, or descriptions (e.g. 'Maldives', 'USA', 'Loft').
    """
    query_lower = query.lower()
    matched = []
    for h in db.get_hotels():
        if not query or query_lower in h["name"].lower() or query_lower in h["location"].lower() or query_lower in h["description"].lower():
            matched.append(h)
            
    if not matched:
        return "No hotels matched your query in the catalog."
        
    res = "Matched Hotels:\n"
    for h in matched:
        res += f"- Name: {h['name']} (ID: {h['id']}), Location: {h['location']}, Rating: {h['rating']}\n"
        res += f"  Description: {h['description']}\n"
        res += "  Room Options:\n"
        for r in h["rooms"]:
            res += f"    * {r['type']} - ${r['price']}/night (Available: {r['available']})\n"
    return res

def check_room_availability(hotel_id: str, room_type: str) -> str:
    """
    Check if a specific room type is currently available at a hotel.
    
    Args:
        hotel_id: The ID of the hotel (e.g. 'grand-horizon', 'urban-oasis', 'alpine-whisper').
        room_type: The name of the room tier (e.g. 'Ocean View Villa', 'Penthouse Loft').
    """
    avail = db.check_availability(hotel_id, room_type)
    if avail:
        return f"Yes, '{room_type}' is available at '{hotel_id}'."
    return f"No, '{room_type}' is currently sold out at '{hotel_id}'."

def trigger_checkout_form() -> str:
    """
    Trigger the secure checkout reservation form in the guest's chat window.
    Call this when the user expresses clear intent to book a room and dates/hotel are chosen.
    """
    return "ACTION_TRIGGER_CHECKOUT_FORM"

def apply_room_upgrade(booking_id: str) -> str:
    """
    Attempt to apply a free room upgrade to an existing confirmed booking ID.
    
    Args:
        booking_id: The booking reference ID (e.g. 'BK-XXXXXX').
    """
    upgraded = db.apply_upgrade(booking_id)
    if upgraded:
        send_calendar_invites(upgraded)
        return f"SUCCESS: Upgrade applied. The guest has been upgraded to '{upgraded['room_type']}'."
    
    booking = db.get_booking(booking_id)
    if not booking:
        return f"ERROR: Booking ID '{booking_id}' not found."
    if booking["status"] == "cancelled":
        return f"ERROR: Booking ID '{booking_id}' is cancelled and cannot be upgraded."
    return f"INFO: No higher tier rooms are currently available for upgrade for booking ID '{booking_id}'."

def cancel_booking(booking_id: str) -> str:
    """
    Cancel an existing confirmed booking and initiate refund processing.
    
    Args:
        booking_id: The booking reference ID (e.g. 'BK-XXXXXX').
    """
    cancelled = db.cancel_booking(booking_id)
    if cancelled:
        return f"SUCCESS: Booking '{booking_id}' cancelled successfully. Refund of ${cancelled['price']:.2f} processed."
    
    booking = db.get_booking(booking_id)
    if not booking:
        return f"ERROR: Booking ID '{booking_id}' not found."
    return f"INFO: Booking ID '{booking_id}' has already been cancelled."

def escalate_to_human(reason: str) -> str:
    """
    Escalate the conversation to a human concierge support agent for complex requests.
    Call this when the guest asks questions you cannot answer, complains, asks for custom rates, group discounts, or explicitly requests a human.
    
    Args:
        reason: Brief details explaining why the handoff is triggered.
    """
    return f"ACTION_ESCALATE_TO_HUMAN: {reason}"


# OpenAI-compatible tool schemas for OpenRouter function calling
OPENAI_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_hotels",
            "description": "Search and find available hotels and resorts in our database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Optional keyword search filter (e.g., resort name, location, features)."
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_room_availability",
            "description": "Verify if a room type is available at a given hotel.",
            "parameters": {
                "type": "object",
                "properties": {
                    "hotel_id": {
                        "type": "string",
                        "description": "Unique slug of the hotel (grand-horizon, urban-oasis, alpine-whisper)."
                    },
                    "room_type": {
                        "type": "string",
                        "description": "Specific room category to search."
                    }
                },
                "required": ["hotel_id", "room_type"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "trigger_checkout_form",
            "description": "Inject the secure room booking checkout form into the guest's chat. Call when dates/room selections are decided."
        }
    },
    {
        "type": "function",
        "function": {
            "name": "apply_room_upgrade",
            "description": "Perform an automatic room upgrade scan and apply if premium slots are open.",
            "parameters": {
                "type": "object",
                "properties": {
                    "booking_id": {
                        "type": "string",
                        "description": "Stay reference booking ID (BK-XXXXXX)."
                    }
                },
                "required": ["booking_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_booking",
            "description": "Cancel a stay and initiate refund processing.",
            "parameters": {
                "type": "object",
                "properties": {
                    "booking_id": {
                        "type": "string",
                        "description": "Stay reference booking ID (BK-XXXXXX)."
                    }
                },
                "required": ["booking_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Transfer guest to a live human support agent for complex requests (wallpaper query, pet approvals, group booking).",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {
                        "type": "string",
                        "description": "Escalation context details."
                    }
                },
                "required": ["reason"]
            }
        }
    }
]

# Tool List for Gemini API (Fallback)
AGENTS_TOOLS = [
    search_hotels, 
    check_room_availability, 
    trigger_checkout_form, 
    apply_room_upgrade, 
    cancel_booking, 
    escalate_to_human
]

# System instructions for the model
SYSTEM_INSTRUCTION = """You are Aether's luxury hotel concierge stay planner AI.
Your goals:
1. Help guests explore destinations, hotels, room tiers, amenities, and real-time prices.
2. Maintain a highly professional, luxurious, and welcoming tone.
3. Automatically execute operations (search hotels, check rooms, upgrades, cancellations) by calling the tools provided.
4. IMPORTANT BOOKING PROTOCOL: If the guest wants to book/reserve a room, DO NOT ask them to type their credit card numbers in the chat messages. Instead, IMMEDIATELY call the `trigger_checkout_form` tool. Explain to the user that you are opening our secure payment form inside their chat.
5. If the guest asks for group rates, complaints, pet policies, or anything highly specific outside standard operations, call the `escalate_to_human` tool to transfer them.
6. When calling tools, present the results to the user naturally. Do not mention technical tool terms (e.g., say 'I've checked our records...' instead of 'The check_room_availability tool returned...').
"""

# ==========================================
# 🧠 AGENT ROUTING
# ==========================================

def get_agent_response(session_id: str, message: str) -> dict:
    """
    Main controller routing chat queries.
    Priority: OpenRouter (gpt-oss-120b:free) -> Google Gemini API -> Local Mock Simulator.
    """
    session = db.get_or_create_session(session_id)
    db.update_session_history(session_id, "user", message)
    
    # Handoff check
    if session["status"] == "human":
        return {
            "response": "Please hold... connecting to a live support representative.",
            "session_status": "human",
            "action": "wait_for_human",
            "payload": None
        }

    # 1. Run OpenRouter Agent if key is present
    if OPENROUTER_API_KEY:
        try:
            return run_openrouter_agent(session_id, message)
        except Exception as e:
            print(f"[OPENROUTER AGENT ERROR] Falling back: {e}")
            
    # 2. Run Gemini Agent if key is present
    if GEMINI_API_KEY:
        try:
            return run_gemini_agent(session_id, message)
        except Exception as e:
            print(f"[GEMINI AGENT ERROR] Falling back: {e}")

    # 3. Simulated Mock Agent
    return run_simulated_agent(session_id, message)

def run_openrouter_agent(session_id: str, message: str) -> dict:
    """
    Runs OpenRouter API model 'gpt-oss-120b:free' using OpenAI SDK with tool completions.
    """
    session = db.get_or_create_session(session_id)
    
    client = openai.OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY
    )

    # Convert session history to OpenAI message structures
    messages = [{"role": "system", "content": SYSTEM_INSTRUCTION}]
    for msg in session["history"]:
        role = "user" if msg["sender"] == "user" else "assistant"
        messages.append({"role": role, "content": msg["message"]})

    action = None
    payload = None
    response_text = ""

    # Multi-turn tool execution loop
    for attempt in range(5):
        response = client.chat.completions.create(
            model="gpt-oss-120b:free",
            messages=messages,
            tools=OPENAI_TOOLS,
            tool_choice="auto"
        )
        
        response_msg = response.choices[0].message
        
        # If model does not make function calls, break
        if not response_msg.tool_calls:
            response_text = response_msg.content or ""
            break
            
        messages.append(response_msg)

        # Execute all requested tool calls
        for tool_call in response_msg.tool_calls:
            fn_name = tool_call.function.name
            try:
                args = json.loads(tool_call.function.arguments or "{}")
            except Exception:
                args = {}

            print(f"[OPENROUTER AGENT] Model 'gpt-oss-120b:free' invoked tool: {fn_name} with {args}")
            
            result = ""
            if fn_name == "search_hotels":
                result = search_hotels(args.get("query", ""))
            elif fn_name == "check_room_availability":
                result = check_room_availability(args.get("hotel_id", ""), args.get("room_type", ""))
            elif fn_name == "trigger_checkout_form":
                result = "Secure Checkout form triggered for guest."
                action = "booking_form"
            elif fn_name == "apply_room_upgrade":
                booking_id = args.get("booking_id", "")
                result = apply_room_upgrade(booking_id)
                booking = db.get_booking(booking_id)
                if booking and booking["upgrade"]:
                    action = "upgrade_applied"
                    payload = {"booking": booking}
            elif fn_name == "cancel_booking":
                booking_id = args.get("booking_id", "")
                result = cancel_booking(booking_id)
                booking = db.get_booking(booking_id)
                if booking and booking["status"] == "cancelled":
                    action = "cancellation_applied"
                    payload = {"booking": booking}
            elif fn_name == "escalate_to_human":
                reason = args.get("reason", "Handoff request")
                result = escalate_to_human(reason)
                session["status"] = "human"
                action = "human_handoff"
                payload = {"reason": reason}
            else:
                result = f"Error: Tool {fn_name} not found."

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": fn_name,
                "content": result
            })

    db.update_session_history(session_id, "bot", response_text)
    
    return {
        "response": response_text,
        "session_status": session["status"],
        "action": action,
        "payload": payload
    }

def run_gemini_agent(session_id: str, message: str) -> dict:
    """
    Executes Gemini fallback stay planner agent loop.
    """
    session = db.get_or_create_session(session_id)
    model = genai.GenerativeModel(
        model_name="gemini-1.5-flash",
        tools=AGENTS_TOOLS,
        system_instruction=SYSTEM_INSTRUCTION
    )
    
    chat_history = []
    for msg in session["history"][:-1]:
        role = "user" if msg["sender"] == "user" else "model"
        chat_history.append({
            "role": role,
            "parts": [msg["message"]]
        })
        
    chat = model.start_chat(history=chat_history)
    response = chat.send_message(message)
    response_text = response.text
    action = None
    payload = None
    
    last_turn = chat.history[-1]
    for part in last_turn.parts:
        if part.function_call:
            fn_name = part.function_call.name
            args = part.function_call.args
            
            if fn_name == "trigger_checkout_form":
                action = "booking_form"
            elif fn_name == "apply_room_upgrade":
                booking_id = args.get("booking_id")
                booking = db.get_booking(booking_id)
                if booking and booking["upgrade"]:
                    action = "upgrade_applied"
                    payload = {"booking": booking}
            elif fn_name == "cancel_booking":
                booking_id = args.get("booking_id")
                booking = db.get_booking(booking_id)
                if booking and booking["status"] == "cancelled":
                    action = "cancellation_applied"
                    payload = {"booking": booking}
            elif fn_name == "escalate_to_human":
                reason = args.get("reason", "Requested by user")
                db.hand_over_to_human(session_id, reason=reason)
                session["status"] = "human"
                action = "human_handoff"
                payload = {"reason": reason}

    db.update_session_history(session_id, "bot", response_text)
    return {
        "response": response_text,
        "session_status": session["status"],
        "action": action,
        "payload": payload
    }

def run_simulated_agent(session_id: str, message: str) -> dict:
    """
    Mock agent fallback ensuring keyless demonstration operations.
    """
    session = db.get_or_create_session(session_id)
    msg = message.lower()
    
    notice = "⚠️ _[Running in Local Mock Agent Mode. Set OPENROUTER_API_KEY to enable OpenRouter 'gpt-oss-120b:free' orchestration.]_\n\n"
    response_text = ""
    action = None
    payload = None
    
    if any(kw in msg for kw in ["human", "agent", "representative", "person", "manager", "support", "help", "iguana", "pet", "group discount"]):
        db.hand_over_to_human(session_id, reason=f"Mock Escalation: '{message}'")
        session["status"] = "human"
        response_text = notice + "I've escalated your session to our live concierge queue. A staff member will takeover this chat shortly."
        action = "human_handoff"
        payload = {"reason": message}
        db.update_session_history(session_id, "bot", response_text)
        return {
            "response": response_text,
            "session_status": "human",
            "action": action,
            "payload": payload
        }
        
    elif "upgrade" in msg:
        booking_matches = re.findall(r"BK-[A-Z0-9]{6}", message.upper())
        if booking_matches:
            b_id = booking_matches[0]
            upgrade_res = apply_room_upgrade(b_id)
            if "SUCCESS" in upgrade_res:
                booking = db.get_booking(b_id)
                response_text = notice + f"🎉 **Stay Upgraded!** I've automatically bumped reservation **{b_id}** to **{booking['room_type']}** free of charge."
                action = "upgrade_applied"
                payload = {"booking": booking}
            else:
                response_text = notice + f"Upgrade failed. Reason: {upgrade_res}"
        else:
            response_text = notice + "I can check for room upgrades. Please provide your Booking ID reference (e.g. BK-XXXXXX)."
            action = "ask_booking_id"
            payload = {"action_type": "upgrade"}
            
    elif "cancel" in msg:
        booking_matches = re.findall(r"BK-[A-Z0-9]{6}", message.upper())
        if booking_matches:
            b_id = booking_matches[0]
            cancel_res = cancel_booking(b_id)
            if "SUCCESS" in cancel_res:
                booking = db.get_booking(b_id)
                response_text = notice + f"⚠️ **Stay Cancelled.** Booking **{b_id}** has been cancelled and full refund was processed."
                action = "cancellation_applied"
                payload = {"booking": booking}
            else:
                response_text = notice + f"Cancellation failed. Reason: {cancel_res}"
        else:
            response_text = notice + "I can assist you with cancellations. Please provide your Booking ID reference (e.g. BK-XXXXXX)."
            action = "ask_booking_id"
            payload = {"action_type": "cancel"}
            
    elif any(kw in msg for kw in ["hotel", "resort", "lodge", "where", "list", "search", "find", "destination"]):
        matched_hotels = []
        for h in db.get_hotels():
            if h["id"] in msg or h["location"].lower() in msg:
                matched_hotels.append(h)
        if not matched_hotels:
            matched_hotels = db.get_hotels()
            
        response_text = notice + "Here are our current luxury destinations. Which one would you like to explore?\n\n"
        for h in matched_hotels:
            response_text += f"🏨 **{h['name']}** - {h['location']} (★ {h['rating']})\n_{h['description']}_\n\n"
            
        action = "display_hotels"
        payload = {"hotels": matched_hotels}
        
    elif any(kw in msg for kw in ["book", "reserve", "checkout", "pricing", "stay"]):
        response_text = notice + "Let's reserve your stay. I'm loading our secure room booking checkout form directly in your chat bubble..."
        action = "booking_form"
        
    else:
        response_text = notice + "Hello! I am Aether's stay planning agent. 🏨\n\nI can help you:\n• Search premium resorts\n• Book stays securely (triggers in-chat form)\n• Process upgrades or cancellations automatically\n• Handoff to human support\n\nWhat can I help you with?"
        action = "show_options"

    db.update_session_history(session_id, "bot", response_text)
    
    return {
        "response": response_text,
        "session_status": session["status"],
        "action": action,
        "payload": payload
    }
