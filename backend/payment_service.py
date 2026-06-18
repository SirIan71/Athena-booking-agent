import time
import uuid
import re

def validate_card(card_number: str, expiry: str, cvv: str) -> tuple[bool, str]:
    """
    Validates basic credit card formats and patterns.
    """
    # Clean card number
    cleaned_card = re.sub(r"\s+|-", "", card_number)
    
    if not cleaned_card.isdigit() or len(cleaned_card) < 13 or len(cleaned_card) > 19:
        return False, "Invalid card number format."
        
    # Expiry format MM/YY or MM/YYYY
    if not re.match(r"^(0[1-9]|1[0-2])\/?([0-9]{2}|[0-9]{4})$", expiry):
        return False, "Invalid expiry date. Use MM/YY."
        
    # CVV format 3 or 4 digits
    if not cvv.isdigit() or len(cvv) < 3 or len(cvv) > 4:
        return False, "Invalid CVV security code."
        
    return True, "Valid"

def process_secure_payment(booking_id: str, amount: float, card_number: str, expiry: str, cvv: str) -> dict:
    """
    Simulates secure payment gateway processing.
    Tokenizes the card details and returns a mock transaction receipt.
    """
    is_valid, msg = validate_card(card_number, expiry, cvv)
    if not is_valid:
        return {
            "success": False,
            "error": msg,
            "transaction_id": None
        }
    
    # Simulate API network delay
    time.sleep(0.5)
    
    # Generate mock secure details
    tx_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"
    masked_card = f"•••• •••• •••• {card_number[-4:]}"
    
    print(f"[PAYMENT GATEWAY] Processing ${amount:.2f} for booking {booking_id}...")
    print(f"[PAYMENT GATEWAY] Secure Token Generated for {masked_card}")
    print(f"[PAYMENT GATEWAY] Transaction successful. ID: {tx_id}")
    
    return {
        "success": True,
        "transaction_id": tx_id,
        "amount": amount,
        "masked_card": masked_card,
        "timestamp": time.time(),
        "status": "succeeded"
    }
