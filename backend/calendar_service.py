import os
from datetime import datetime
import uuid

# Create a calendar invites directory
INVITES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calendar_invites")
os.makedirs(INVITES_DIR, exist_ok=True)

def generate_ics_invite(booking: dict) -> str:
    """
    Generates an RFC 5545 compliant iCalendar string for the booking.
    """
    booking_id = booking["id"]
    hotel_name = booking["hotel_name"]
    room_type = booking["room_type"]
    guest_name = booking["guest_name"]
    check_in = booking["check_in"]
    check_out = booking["check_out"]
    
    # Parse dates (expecting YYYY-MM-DD)
    try:
        dt_start = datetime.strptime(check_in, "%Y-%m-%d").strftime("%Y%m%dT140000") # 2 PM checkin
        dt_end = datetime.strptime(check_out, "%Y-%m-%d").strftime("%Y%m%dT110000")  # 11 AM checkout
    except Exception:
        # Fallback to current time details
        dt_start = datetime.now().strftime("%Y%m%dT140000")
        dt_end = datetime.now().strftime("%Y%m%dT110000")

    dt_stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    uid = f"{booking_id}@bookingagent.ai"

    ics_content = f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Booking Agent AI//NONSGML Calendar Invite//EN
CALSCALE:GREGORIAN
METHOD:REQUEST
BEGIN:VEVENT
UID:{uid}
DTSTAMP:{dt_stamp}
DTSTART;VALUE=DATE-TIME:{dt_start}
DTEND;VALUE=DATE-TIME:{dt_end}
SUMMARY:Reservation at {hotel_name} ({booking_id})
DESCRIPTION:Dear {guest_name},\\n\\nYour reservation for a {room_type} at {hotel_name} is confirmed!\\n\\nBooking Reference: {booking_id}\\nCheck-in: {check_in} (from 14:00)\\nCheck-out: {check_out} (until 11:00)\\n\\nThank you for booking with Booking Agent AI!
LOCATION:{hotel_name}
STATUS:CONFIRMED
SEQUENCE:0
TRANSP:OPAQUE
END:VEVENT
END:VCALENDAR"""

    # Save to file
    file_path = os.path.join(INVITES_DIR, f"{booking_id}.ics")
    with open(file_path, "w") as f:
        f.write(ics_content)
        
    return file_path

def send_calendar_invites(booking: dict) -> dict:
    """
    Simulates sending calendar invitations to the guest and the hotel management.
    """
    file_path = generate_ics_invite(booking)
    guest_email = booking["guest_email"]
    hotel_email = f"reservations@{booking['hotel_id']}.com"
    
    # Simulated email logging
    print(f"[CALENDAR] ICS invite generated and saved to: {file_path}")
    print(f"[CALENDAR] Simulated email with attachment sent to Guest ({guest_email})")
    print(f"[CALENDAR] Simulated email with attachment sent to Hotel Admin ({hotel_email})")
    
    return {
        "status": "sent",
        "file_name": os.path.basename(file_path),
        "recipient_guest": guest_email,
        "recipient_hotel": hotel_email
    }
