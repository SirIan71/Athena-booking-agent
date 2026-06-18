import datetime
from typing import Dict, List, Optional
import uuid

# Mock Hotel Data
HOTELS = {
    "grand-horizon": {
        "id": "grand-horizon",
        "name": "Grand Horizon Resort",
        "location": "Maldives",
        "rating": 4.9,
        "description": "An ultra-luxury overwater villa resort with private pools and direct lagoon access.",
        "image": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=800&q=80",
        "rooms": [
            {"type": "Ocean View Villa", "price": 450, "capacity": 2, "available": 3, "amenities": ["Private Pool", "Lagoon Access", "King Bed", "Minibar"]},
            {"type": "Sunset Pavilion", "price": 750, "capacity": 4, "available": 1, "amenities": ["Private Pool", "Personal Butler", "Sunset Deck", "2 Bedrooms"]},
            {"type": "Standard Beach Suite", "price": 300, "capacity": 2, "available": 5, "amenities": ["Outdoor Shower", "Beachfront Access", "Queen Bed"]}
        ]
    },
    "urban-oasis": {
        "id": "urban-oasis",
        "name": "Urban Oasis Hotel",
        "location": "New York, USA",
        "rating": 4.7,
        "description": "A stylish oasis in the heart of Manhattan featuring a rooftop garden and panoramic city views.",
        "image": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80",
        "rooms": [
            {"type": "Deluxe Queen Room", "price": 220, "capacity": 2, "available": 8, "amenities": ["City View", "Workspace", "Smart TV"]},
            {"type": "Executive King Suite", "price": 380, "capacity": 2, "available": 2, "amenities": ["Skyline View", "Bathtub", "Nespresso Machine", "Lounge Access"]},
            {"type": "Penthouse Loft", "price": 950, "capacity": 6, "available": 1, "amenities": ["Rooftop Terrace", "Private Jacuzzi", "Kitchen", "Chef on Call"]}
        ]
    },
    "alpine-whisper": {
        "id": "alpine-whisper",
        "name": "Alpine Whisper Lodge",
        "location": "Chamonix, France",
        "rating": 4.8,
        "description": "A cozy, ski-in/ski-out lodge nestled in the Alps with a world-class spa and stone fireplaces.",
        "image": "https://images.unsplash.com/photo-1502784444187-359ac186c5bb?auto=format&fit=crop&w=800&q=80",
        "rooms": [
            {"type": "Cosy Chalet Room", "price": 180, "capacity": 2, "available": 4, "amenities": ["Fireplace", "Mountain View", "Balcony"]},
            {"type": "Family Alpine Suite", "price": 320, "capacity": 4, "available": 2, "amenities": ["Kitchenette", "Fireplace", "Ski Locker", "Mountain View"]},
            {"type": "Spa Sanctuary Suite", "price": 500, "capacity": 2, "available": 1, "amenities": ["In-room Sauna", "Fireplace", "Outdoor Hot Tub", "King Bed"]}
        ]
    }
}

class Database:
    def __init__(self):
        self.bookings: Dict[str, dict] = {}
        self.sessions: Dict[str, dict] = {}
        self.human_queue: Dict[str, dict] = {}

    def get_hotels(self) -> List[dict]:
        return list(HOTELS.values())

    def get_hotel(self, hotel_id: str) -> Optional[dict]:
        return HOTELS.get(hotel_id)

    def check_availability(self, hotel_id: str, room_type: str) -> bool:
        hotel = self.get_hotel(hotel_id)
        if not hotel:
            return False
        for room in hotel["rooms"]:
            if room["type"].lower() == room_type.lower():
                return room["available"] > 0
        return False

    def create_booking(self, hotel_id: str, room_type: str, guest_name: str, guest_email: str, check_in: str, check_out: str, price: float) -> dict:
        # Decrement availability
        hotel = self.get_hotel(hotel_id)
        if hotel:
            for room in hotel["rooms"]:
                if room["type"].lower() == room_type.lower() and room["available"] > 0:
                    room["available"] -= 1
                    break

        booking_id = f"BK-{uuid.uuid4().hex[:6].upper()}"
        booking = {
            "id": booking_id,
            "hotel_id": hotel_id,
            "hotel_name": hotel["name"] if hotel else hotel_id,
            "room_type": room_type,
            "guest_name": guest_name,
            "guest_email": guest_email,
            "check_in": check_in,
            "check_out": check_out,
            "price": price,
            "status": "confirmed", # confirmed, cancelled
            "upgrade": None,
            "created_at": datetime.datetime.now().isoformat()
        }
        self.bookings[booking_id] = booking
        return booking

    def cancel_booking(self, booking_id: str) -> Optional[dict]:
        booking = self.bookings.get(booking_id)
        if not booking or booking["status"] == "cancelled":
            return None
        
        booking["status"] = "cancelled"
        
        # Restore availability
        hotel = self.get_hotel(booking["hotel_id"])
        if hotel:
            for room in hotel["rooms"]:
                if room["type"].lower() == booking["room_type"].lower():
                    room["available"] += 1
                    break
                    
        return booking

    def apply_upgrade(self, booking_id: str) -> Optional[dict]:
        booking = self.bookings.get(booking_id)
        if not booking or booking["status"] != "confirmed" or booking["upgrade"]:
            return None
            
        hotel = self.get_hotel(booking["hotel_id"])
        if not hotel:
            return None
            
        # Find more premium rooms
        current_room_index = -1
        for idx, room in enumerate(hotel["rooms"]):
            if room["type"].lower() == booking["room_type"].lower():
                current_room_index = idx
                break
                
        if current_room_index == -1:
            return None
            
        # Look for higher price and availability
        for idx, room in enumerate(hotel["rooms"]):
            if room["price"] > hotel["rooms"][current_room_index]["price"] and room["available"] > 0:
                old_room = booking["room_type"]
                new_room = room["type"]
                
                # Perform the swap in database availability
                hotel["rooms"][current_room_index]["available"] += 1
                room["available"] -= 1
                
                booking["room_type"] = new_room
                booking["upgrade"] = {
                    "original_room": old_room,
                    "upgraded_room": new_room,
                    "value_added": room["price"] - hotel["rooms"][current_room_index]["price"],
                    "status": "applied_free"
                }
                return booking
                
        return None

    def get_booking(self, booking_id: str) -> Optional[dict]:
        return self.bookings.get(booking_id)

    # Chat session management
    def get_or_create_session(self, session_id: str) -> dict:
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "session_id": session_id,
                "history": [],
                "status": "bot",  # bot, human, resolved
                "preferences": {},
                "last_active": datetime.datetime.now().isoformat()
            }
        return self.sessions[session_id]

    def update_session_history(self, session_id: str, sender: str, message: str) -> dict:
        session = self.get_or_create_session(session_id)
        session["history"].append({
            "sender": sender, # user, bot, human
            "message": message,
            "timestamp": datetime.datetime.now().isoformat()
        })
        session["last_active"] = datetime.datetime.now().isoformat()
        return session

    def hand_over_to_human(self, session_id: str, reason: str) -> dict:
        session = self.get_or_create_session(session_id)
        session["status"] = "human"
        self.human_queue[session_id] = {
            "session_id": session_id,
            "reason": reason,
            "requested_at": datetime.datetime.now().isoformat()
        }
        return session

    def resolve_human_loop(self, session_id: str) -> dict:
        session = self.get_or_create_session(session_id)
        session["status"] = "bot"
        if session_id in self.human_queue:
            del self.human_queue[session_id]
        return session

# Global db instance
db = Database()
