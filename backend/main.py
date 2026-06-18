import os
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr
from typing import Optional, List

from .database import db
from .agent import get_agent_response
from .payment_service import process_secure_payment
from .calendar_service import send_calendar_invites, INVITES_DIR

app = FastAPI(title="Booking Agent AI Service")

# Allow CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class ChatRequest(BaseModel):
    session_id: str
    message: str

class HumanMessageRequest(BaseModel):
    message: str

class BookingRequest(BaseModel):
    hotel_id: str
    room_type: str
    guest_name: str
    guest_email: EmailStr
    check_in: str
    check_out: str
    card_number: str
    card_expiry: str
    cvv: str
    amount: float

# Endpoints
@app.get("/api/hotels")
def get_hotels():
    return db.get_hotels()

@app.get("/api/hotels/{hotel_id}")
def get_hotel(hotel_id: str):
    hotel = db.get_hotel(hotel_id)
    if not hotel:
        raise HTTPException(status_code=404, detail="Hotel not found")
    return hotel

@app.post("/api/chat")
def chat(payload: ChatRequest):
    try:
        response = get_agent_response(payload.session_id, payload.message)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/booking")
def create_booking(payload: BookingRequest):
    # 1. Double check room availability
    if not db.check_availability(payload.hotel_id, payload.room_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The requested room type is no longer available for these dates."
        )
        
    # 2. Process Secure Payment
    payment_res = process_secure_payment(
        booking_id="PENDING", # Dummy for validation
        amount=payload.amount,
        card_number=payload.card_number,
        expiry=payload.card_expiry,
        cvv=payload.cvv
    )
    
    if not payment_res["success"]:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=payment_res["error"]
        )
        
    # 3. Create reservation in database
    booking = db.create_booking(
        hotel_id=payload.hotel_id,
        room_type=payload.room_type,
        guest_name=payload.guest_name,
        guest_email=payload.guest_email,
        check_in=payload.check_in,
        check_out=payload.check_out,
        price=payload.amount
    )
    
    # 4. Generate and send calendar invites (both guest & hotel management)
    invite_res = send_calendar_invites(booking)
    booking["calendar_status"] = invite_res
    booking["payment_tx"] = payment_res["transaction_id"]
    
    # Send system update to chat history
    session_id = f"sess-{payload.guest_email}" # Default mapping
    db.update_session_history(
        session_id, 
        "bot", 
        f"✅ **Booking Confirmed!** Reference ID: **{booking['id']}**\nWe have successfully processed your payment and sent a calendar invite to {payload.guest_email}."
    )
    
    return {
        "success": True,
        "booking": booking
    }

@app.get("/api/booking/{booking_id}")
def get_booking_details(booking_id: str):
    booking = db.get_booking(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking

@app.post("/api/booking/{booking_id}/cancel")
def cancel_booking(booking_id: str):
    booking = db.cancel_booking(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found or already cancelled")
    return {"success": True, "booking": booking}

@app.post("/api/booking/{booking_id}/upgrade")
def upgrade_booking(booking_id: str):
    booking = db.apply_upgrade(booking_id)
    if not booking:
        raise HTTPException(status_code=400, detail="Upgrade not available or booking not upgradable")
    return {"success": True, "booking": booking}

# ----------------- ADMIN/HUMAN-IN-THE-LOOP ENDPOINTS -----------------

@app.get("/api/admin/sessions")
def get_sessions():
    return list(db.sessions.values())

@app.get("/api/admin/sessions/{session_id}")
def get_session(session_id: str):
    session = db.sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

@app.post("/api/admin/sessions/{session_id}/message")
def send_human_message(session_id: str, payload: HumanMessageRequest):
    session = db.sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    # Ensure it's marked as human control
    session["status"] = "human"
    
    # Save message as human agent
    db.update_session_history(session_id, "human", payload.message)
    return {"success": True, "session": session}

@app.post("/api/admin/sessions/{session_id}/resolve")
def resolve_session(session_id: str):
    session = db.resolve_human_loop(session_id)
    # Add a bot message notifying user of handover
    db.update_session_history(session_id, "bot", "System: Live agent has left. I'm resuming automatic booking assistant mode.")
    return {"success": True, "session": session}

@app.get("/api/admin/queue")
def get_human_queue():
    return list(db.human_queue.values())

@app.get("/api/admin/download-ics/{booking_id}")
def download_ics(booking_id: str):
    file_path = os.path.join(INVITES_DIR, f"{booking_id}.ics")
    if not os.path.exists(file_path):
        # Try to regenerate if booking exists
        booking = db.get_booking(booking_id)
        if booking:
            from .calendar_service import generate_ics_invite
            file_path = generate_ics_invite(booking)
        else:
            raise HTTPException(status_code=404, detail="ICS file not found")
            
    return FileResponse(
        path=file_path, 
        filename=f"booking_{booking_id}.ics", 
        media_type="text/calendar"
    )

# Serve Frontend static files if directory exists
frontend_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
