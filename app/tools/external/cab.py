"""
Cab booking tools for airport transfers and taxi services.

This module contains tools for retrieving quotes, creating cab bookings,
and fetching cab booking details.
"""

from typing import List, Optional
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from app.schemas.bookings import CabBookingDetails, CabQuote, CreateCabBooking
from app.services.cab_service import (
    get_cab_quote_service,
    create_cab_booking_service,
    get_cab_booking_details_service,
)
from loguru import logger


def _persona_to_cab_booking_details(persona: dict) -> List[CabBookingDetails]:
    """Format demo persona dict as List[CabBookingDetails] for tool return."""
    # Check if persona has cab booking info, otherwise return empty
    cab_booking = persona.get("cab_booking")
    if cab_booking:
        return [
            CabBookingDetails(
                id=cab_booking.get("id", 1),
                customer_name=persona.get("name", ""),
                customer_phone=persona.get("phone", ""),
                pickup_location=cab_booking.get("pickup_location", ""),
                dropoff_location=cab_booking.get("dropoff_location", ""),
                pickup_datetime=cab_booking.get("pickup_datetime", ""),
                number_of_passengers=cab_booking.get("number_of_passengers", 1),
                total_price=float(cab_booking.get("total_price", 0)),
                status=cab_booking.get("status", "confirmed"),
                booking_date=cab_booking.get("booking_date", ""),
            )
        ]
    return []


@tool
def get_cab_quote(
    pickup_location: str,
    dropoff_location: str,
    pickup_datetime: str,
) -> CabQuote:
    """
    Get a quote and pricing information for an airport cab or transfer service. This tool provides quotes and suggestions only - it does NOT create bookings.

    Args:
        pickup_location: The pickup location (e.g., "JFK Airport Terminal 1", "Novotel Bahrain Al Dana Resort Hotel", "123 Main St, New York")
        dropoff_location: The dropoff location (e.g., "JFK Airport Terminal 1", "Novotel Bahrain Al Dana Resort Hotel", "123 Main St, New York")
        pickup_datetime: The pickup date and time in ISO format (e.g., "2024-03-15T10:00:00")
    
    Returns:
        cab_quote: Quote details including estimated price, duration, and availability. Use this information to provide recommendations to the user.
    """
    try:
        logger.info(
            "Getting cab quote | pickup={} dropoff={} datetime={}",
            pickup_location,
            dropoff_location,
            pickup_datetime,
        )
        quote = get_cab_quote_service(pickup_location, dropoff_location, pickup_datetime)
        return quote
    except Exception as e:
        logger.exception("Failed to get cab quote | error={}", str(e))
        return "Failed to get cab quote. Please try again."


@tool
def create_cab_booking(
    name: str,
    phone: str,
    pickup_location: str,
    dropoff_location: str,
    pickup_datetime: str,
    number_of_passengers: int = 1,
) -> CreateCabBooking:
    """
    Create a cab booking for airport transfer or taxi service.

    Args:
        name: The name of the customer.
        phone: The phone number of the customer.
        pickup_location: The pickup location (airport terminal, hotel, or address).
        dropoff_location: The dropoff location (airport terminal, hotel, or address).
        pickup_datetime: The pickup date and time in ISO format (e.g., "2024-03-15T10:00:00").
        number_of_passengers: The number of passengers (default: 1).
    
    Returns:
        created_booking: The details of the created cab booking.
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
        booking = create_cab_booking_service(
            name, phone, pickup_location, dropoff_location, pickup_datetime, number_of_passengers
        )
        return booking
    except Exception as e:
        logger.exception("Failed to create cab booking | error={}", str(e))
        return "Failed to create cab booking. Please try again."


@tool
def get_cab_booking_details(
    config: RunnableConfig,
    phone: Optional[str] = None,
    booking_id: Optional[int] = None,
) -> List[CabBookingDetails]:
    """
    Get cab booking details. In demo mode the current guest's cab booking may be returned from context. 
    Call this tool when a user asks about their cab booking or "my cab booking".

    Args:
        phone: The phone number of the customer (optional).
        booking_id: The ID of the booking (optional).
    
    Returns:
        cab_booking_details: The details of the cab booking(s).
    """
    try:
        user_profile = None
        if config:
            user_profile = config.get("configurable", {}).get("user_profile") or config.get("configurable", {}).get("current_guest")
        
        # Try persona first (demo mode)
        if user_profile:
            persona_bookings = _persona_to_cab_booking_details(user_profile)
            if persona_bookings:
                return persona_bookings
        
        # Fall back to service lookup
        bookings = get_cab_booking_details_service(phone=phone, booking_id=booking_id)
        return bookings
        
    except Exception as e:
        logger.exception("Failed to get cab booking details | error={}", str(e))
        return []
