from typing import List, Optional
from app.schemas.bookings import CabBookingDetails, CabQuote, CreateCabBooking
import os
import requests
from dotenv import load_dotenv
from loguru import logger
from app.core.exceptions import BookingAPIError
from datetime import datetime, timezone

load_dotenv()

CAB_API_URL = os.getenv("CAB_API_URL", "http://localhost:8000/api/v1")
CAB_API_TOKEN = os.getenv("CAB_API_TOKEN", "")


# Mock data storage (in-memory for demo purposes)
_mock_cab_bookings: List[dict] = []
_mock_booking_counter = 1


def get_cab_quote_service(
    pickup_location: str,
    dropoff_location: str,
    pickup_datetime: str,
) -> CabQuote:
    """
    Get a quote for a cab ride.
    
    Args:
        pickup_location: The pickup location (airport terminal, hotel, or address)
        dropoff_location: The dropoff location (airport terminal, hotel, or address)
        pickup_datetime: The pickup date and time (ISO format)
    
    Returns:
        CabQuote: Quote details including estimated price and duration
    """
    try:
        logger.info(
            "Getting cab quote | pickup={} dropoff={} datetime={}",
            pickup_location,
            dropoff_location,
            pickup_datetime,
        )
        
        # Mock implementation: calculate estimated price based on distance
        # In a real implementation, this would call an external API
        base_price = 100.0
        airport_surcharge = 25.0
        
        # Simple distance estimation (mock)
        # Airport-to-airport is most expensive, then one airport, then regular rides
        if "airport" in pickup_location.lower() and "airport" in dropoff_location.lower():
            # Both locations are airports - highest surcharge
            estimated_price = base_price + (airport_surcharge * 2) + 25.0
            estimated_duration = 30
        elif "airport" in pickup_location.lower() or "airport" in dropoff_location.lower():
            # One location is an airport - standard airport surcharge
            estimated_price = base_price + airport_surcharge
            estimated_duration = 45
        else:
            # Regular ride - no airport surcharge
            estimated_price = base_price + 120.0
            estimated_duration = 35
        
        available = True
        
        quote = CabQuote(
            pickup_location=pickup_location,
            dropoff_location=dropoff_location,
            pickup_datetime=pickup_datetime,
            estimated_price=round(estimated_price, 2),
            estimated_duration_minutes=estimated_duration,
            available=available,
        )
        
        logger.info(
            "Successfully retrieved cab quote | price={} duration={} available={}",
            quote.estimated_price,
            quote.estimated_duration_minutes,
            available,
        )
        
        return quote
        
    except Exception as e:
        logger.exception("Failed to get cab quote | error={}", str(e))
        raise BookingAPIError("Failed to get cab quote", details={"error": str(e)})


def create_cab_booking_service(
    name: str,
    phone: str,
    pickup_location: str,
    dropoff_location: str,
    pickup_datetime: str,
    number_of_passengers: int = 1,
) -> CreateCabBooking:
    """
    Create a cab booking.
    
    Args:
        name: Customer name
        phone: Customer phone number
        pickup_location: Pickup location
        dropoff_location: Dropoff location
        pickup_datetime: Pickup date and time (ISO format)
        number_of_passengers: Number of passengers (default: 1)
    
    Returns:
        CreateCabBooking: Created booking details
    """
    try:
        logger.info(
            "Creating cab booking | name={} phone={} pickup={} dropoff={} datetime={} passengers={}",
            name,
            phone,
            pickup_location,
            dropoff_location,
            pickup_datetime,
            number_of_passengers,
        )
        
        # Get quote to determine price
        quote = get_cab_quote_service(pickup_location, dropoff_location, pickup_datetime)
        
        # Passenger surcharge
        passenger_surcharge = max(0, (number_of_passengers - 1) * 5.0)
        total_price = quote.estimated_price + passenger_surcharge
        
        # Mock implementation: create booking in memory
        # In a real implementation, this would call an external API
        global _mock_booking_counter
        booking_id = _mock_booking_counter
        _mock_booking_counter += 1
        
        booking_data = {
            "id": booking_id,
            "customer_name": name,
            "customer_phone": phone,
            "pickup_location": pickup_location,
            "dropoff_location": dropoff_location,
            "pickup_datetime": pickup_datetime,
            "number_of_passengers": number_of_passengers,
            "total_price": round(total_price, 2),
            "status": "confirmed",
            "booking_date": datetime.now().isoformat(),
        }
        
        _mock_cab_bookings.append(booking_data)
        
        booking = CreateCabBooking(**booking_data)
        
        logger.info("Successfully created cab booking | booking_id={}", booking_id)
        return booking
        
    except Exception as e:
        logger.exception("Failed to create cab booking | error={}", str(e))
        raise BookingAPIError("Failed to create cab booking", details={"error": str(e)})


def get_cab_booking_details_service(
    phone: Optional[str] = None,
    booking_id: Optional[int] = None,
) -> List[CabBookingDetails]:
    """
    Get cab booking details.
    
    Args:
        phone: Customer phone number (optional)
        booking_id: Booking ID (optional)
    
    Returns:
        List of cab booking details
    """
    try:
        logger.info(
            "Getting cab booking details | phone={} booking_id={}",
            phone,
            booking_id,
        )
        
        # Mock implementation: filter from in-memory storage
        # In a real implementation, this would call an external API
        filtered_bookings = []
        
        if booking_id:
            filtered_bookings = [
                b for b in _mock_cab_bookings if b["id"] == booking_id
            ]
        elif phone:
            filtered_bookings = [
                b for b in _mock_cab_bookings if b["customer_phone"] == phone
            ]
        else:
            filtered_bookings = _mock_cab_bookings.copy()
        
        bookings = [CabBookingDetails(**b) for b in filtered_bookings]
        
        logger.info("Successfully retrieved {} cab booking(s)", len(bookings))
        return bookings
        
    except Exception as e:
        logger.exception("Failed to get cab booking details | error={}", str(e))
        return []
