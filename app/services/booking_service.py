from typing import List, Optional, Dict
from app.schemas.bookings import BookingDetails, CancelBooking, RoomAvailability, RoomTypeSuggestion
import os
import json
import requests
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger
from app.core.exceptions import BookingAPIError
from datetime import datetime

load_dotenv()

BOOKING_API_URL = os.getenv("BOOKING_API_URL")
BOOKING_API_TOKEN = os.getenv("BOOKING_API_TOKEN")

# Load room types data
ROOM_TYPES_FILE = Path(__file__).parent.parent / "data" / "room_types.json"

def _load_room_types() -> Dict[int, List[Dict]]:
    """Load room types data from JSON file."""
    try:
        with open(ROOM_TYPES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Convert string keys to integers
            return {int(hotel_id): room_types for hotel_id, room_types in data.items()}
    except Exception as e:
        logger.exception("Failed to load room types data | error={}", str(e))
        # Return empty dict if file can't be loaded
        return {}


def fetch_booking_details(
    phone_number: int,
    timeout: int = 10
) -> List[BookingDetails]:
    """
    Get booking details from the booking API.

    Args:
        phone_number: The phone number of the customer.
    """
    try:
        logger.info("Getting booking details | phone_number={}", phone_number)
        headers = {
            "Content-Type": "application/json",
            # "X-ACCESS-TOKEN": BOOKING_API_TOKEN,
        }
        response = requests.get(f"{BOOKING_API_URL}/bookings?phone={phone_number}", headers=headers, timeout=timeout)
        response.raise_for_status()
        bookings = response.json()
        logger.info("Successfully retrieved {} booking(s)", len(bookings["bookings"]))
        return [BookingDetails(**booking) for booking in bookings["bookings"]]
    
    except Exception as e:
        logger.exception("Failed to get booking details | error={}", str(e))
        return []
    

def cancel_booking_service(
    booking_id: int,
    phone: str
):
    """
    Cancel a booking.

    Args:
        booking_id: The ID of the booking to cancel.
        phone: The phone number of the customer.
    """
    try:
        logger.info("Cancelling booking | booking_id={} phone={}", booking_id, phone)
        headers = {
            "Content-Type": "application/json",
            # "X-ACCESS-TOKEN": BOOKING_API_TOKEN,
        }
        payload = {
            "booking_id": booking_id,
            "phone": phone,
        }
        response = requests.post(
            f"{BOOKING_API_URL}/bookings/cancel",
            headers=headers,
            json=payload,
            timeout=10,
        )
        logger.info(
            "Cancel booking response | booking_id={} status_code={}",
            booking_id,
            response.status_code,
        )
        return response
    except requests.RequestException as e:
        logger.exception("Booking API request failed | error={}", str(e))
        raise BookingAPIError("Failed to reach booking API", details={"error": str(e)})
    

def create_booking_service(
    name: str,
    phone: str,
    hotel_id: int,
    room_type_id: int,
    check_in: str,
    check_out: str,
    email: str = "",
):
    """
    Create a booking.
    
    Args:
        name: The name of the customer.
        phone: The phone number of the customer.
        hotel_id: The ID of the hotel.
        room_type_id: The ID of the room type.
        check_in: The check-in date.
        check_out: The check-out date.
        email: The email of the customer (optional, defaults to empty string).
    """
    try:
        logger.info("Creating booking | name={} phone={} email={} hotel_id={} room_type_id={} check_in={} check_out={}", name, phone, email, hotel_id, room_type_id, check_in, check_out)
        headers = {
            "Content-Type": "application/json",
            # "X-ACCESS-TOKEN": BOOKING_API_TOKEN,
        }
        payload = {
            "name": name,
            "phone": phone,
            "email": email,
            "hotel_id": hotel_id,
            "room_type_id": room_type_id,
            "check_in": check_in,
            "check_out": check_out,
        }
        response = requests.post(f"{BOOKING_API_URL}/bookings", headers=headers, json=payload, timeout=10)
        response.raise_for_status()
        
        # Check if response has content
        if not response.text or not response.text.strip():
            logger.error("Empty response from booking API | status_code={}", response.status_code)
            raise BookingAPIError("Empty response from booking API", details={"status_code": response.status_code, "response_text": ""})
        
        # Parse JSON once and reuse it
        try:
            response_data = response.json()
        except (ValueError, requests.exceptions.JSONDecodeError) as e:
            logger.error("Invalid JSON response from booking API | status_code={} response_text={} content_type={}", 
                        response.status_code, response.text[:500], response.headers.get("Content-Type", "unknown"))
            raise BookingAPIError("Invalid JSON response from booking API", details={
                "status_code": response.status_code, 
                "response_text": response.text[:500],
                "content_type": response.headers.get("Content-Type", "unknown")
            })
        
        logger.info("Successfully created booking | booking_id={}", response_data.get("id"))
        return BookingDetails(**response_data)
    except Exception as e:
        logger.exception("Failed to create booking | error={}", str(e))
        return "Failed to create booking"
    

def room_availability_service(
    hotel_id: int,
    room_type_id: int,
    check_in: str,
    check_out: str,
):
    """
    Get room availability.
    """
    try:
        logger.info("Getting room availability | hotel_id={} room_type_id={} check_in={} check_out={}", hotel_id, room_type_id, check_in, check_out)
        headers = {
            "Content-Type": "application/json",
            # "X-ACCESS-TOKEN": BOOKING_API_TOKEN,
        }
        response = requests.get(f"{BOOKING_API_URL}/availability?hotel_id={hotel_id}&room_type_id={room_type_id}&check_in={check_in}&check_out={check_out}", headers=headers, timeout=10)
        response.raise_for_status()
        
        # Parse JSON once and reuse it
        try:
            response_data = response.json()
        except (ValueError, requests.exceptions.JSONDecodeError) as e:
            logger.error("Invalid JSON response from booking API | status_code={} response_text={}", response.status_code, response.text[:200])
            raise BookingAPIError("Invalid JSON response from booking API", details={"status_code": response.status_code, "response_text": response.text[:200]})
        
        logger.info("Successfully retrieved room availability | available_rooms={}", response_data.get("available_rooms"))
        return RoomAvailability(**response_data)
    except Exception as e:
        logger.exception("Failed to get room availability | error={}", str(e))
        return "Failed to get room availability"


def get_room_type_suggestions_service(
    hotel_id: int,
    check_in: str,
    check_out: str,
    current_room_type_id: Optional[int] = None,
    budget_range: Optional[str] = None,
) -> List[RoomTypeSuggestion]:
    """
    Get room type suggestions with prices for a hotel.
    
    Args:
        hotel_id: The ID of the hotel
        check_in: Check-in date
        check_out: Check-out date
        current_room_type_id: Optional current room type ID to calculate price differences
        budget_range: Optional budget range filter (e.g., "low", "medium", "high")
    
    Returns:
        List of room type suggestions with prices and availability
    """
    try:
        logger.info(
            "Getting room type suggestions | hotel_id={} check_in={} check_out={} current_room_type_id={} budget_range={}",
            hotel_id, check_in, check_out, current_room_type_id, budget_range
        )
        
        # Mock implementation: Return room type suggestions
        # In a real implementation, this would call an external API
        # Calculate number of nights
        try:
            check_in_dt = datetime.fromisoformat(check_in.replace("Z", "+00:00"))
            check_out_dt = datetime.fromisoformat(check_out.replace("Z", "+00:00"))
            nights = (check_out_dt - check_in_dt).days
            if nights <= 0:
                nights = 1
        except Exception:
            nights = 2  # Default
        
        # Load room types data from JSON file
        # Hotel ID 1: Novotel Bahrain Al Dana Resort, Hotel ID 2: Seaside Inn
        mock_room_types = _load_room_types()
        
        # Get room types for the hotel, default to hotel 1 if hotel_id not found
        room_types = mock_room_types.get(hotel_id, mock_room_types.get(1, []))
        
        # Get current room price if current_room_type_id is provided
        current_price = None
        if current_room_type_id:
            for rt in room_types:
                if rt["room_type_id"] == current_room_type_id:
                    current_price = rt["price_per_night"] * nights
                    break
        
        suggestions = []
        for rt in room_types:
            total_price = rt["price_per_night"] * nights
            
            # Calculate price difference if current room type is provided
            upgrade_price_difference = None
            if current_price is not None:
                upgrade_price_difference = total_price - current_price
            
            # Filter by budget if specified
            if budget_range:
                if budget_range.lower() == "low" and total_price > 20000:
                    continue
                elif budget_range.lower() == "medium" and (total_price < 20000 or total_price > 50000):
                    continue
                elif budget_range.lower() == "high" and total_price < 50000:
                    continue
            
            suggestion = RoomTypeSuggestion(
                room_type_id=rt["room_type_id"],
                room_type=rt["room_type"],
                room_details=rt["room_details"],
                price=f"INR {total_price:,.0f}",
                bed_type=rt["bed_type"],
                amenities=rt["amenities"],
                available=True,  # Mock: assume all are available
                upgrade_price_difference=upgrade_price_difference,
                description=rt["description"],
            )
            suggestions.append(suggestion)
        
        # Sort by price (ascending)
        suggestions.sort(key=lambda x: float(x.price.replace("INR ", "").replace(",", "")))
        
        logger.info("Successfully retrieved {} room type suggestions", len(suggestions))
        return suggestions
        
    except Exception as e:
        logger.exception("Failed to get room type suggestions | error={}", str(e))
        return []