"""
Product-related tools for searching and fetching menu items.

This module contains tools for retrieving menu items, products, and other data
related to product recommendations.
"""

from typing import List, Optional
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from app.schemas.bookings import BookingDetails, CancelBooking, CancelBookingErrorResponse, RoomTypeSuggestion, ModifyBooking
from app.core.exceptions import BookingAlreadyCancelledError, BookingAPIError
from app.services.booking_service import (
    # fetch_booking_details, 
    cancel_booking_service, 
    create_booking_service, 
    room_availability_service,
    get_room_type_suggestions_service
)
from app.demo.personas import DEMO_PERSONAS, DEFAULT_THREAD_ID, _save_personas, _load_personas
import app.demo.personas as personas_module
from loguru import logger
import json
import random
from pathlib import Path
from datetime import datetime


def _persona_to_booking_details(persona: dict | list) -> List[BookingDetails]:
    """Format demo persona dict or list of bookings as List[BookingDetails] for tool return."""
    # Handle both single dict (legacy) and array of bookings (new format)
    if isinstance(persona, list):
        bookings = persona
    else:
        bookings = [persona] if persona else []
    
    result = []
    for booking in bookings:
        result.append(
            BookingDetails(
                id=booking.get("booking_id", ""),
                customer_name=booking.get("name", ""),
                customer_phone=booking.get("phone", ""),
                hotel_name=booking.get("hotel_name", ""),
                room_type=booking.get("room_type", ""),
                room_details=booking.get("room_details"),
                check_in=booking.get("check_in", ""),
                check_out=booking.get("check_out", ""),
                total_price=booking.get("price", "INR 0"),
                status=booking.get("status", "confirmed"),
                num_adults=booking.get("num_adults"),
                num_children=booking.get("num_children"),
                bed_type=booking.get("bed_type"),
                payment_policy=booking.get("payment_policy"),
                breakfast_included=booking.get("breakfast_included"),
            )
        )
    return result


def _get_latest_booking(persona: dict | list) -> dict:
    """Get the latest booking from persona (array or single dict)."""
    if isinstance(persona, list):
        return persona[-1] if persona else {}
    return persona if persona else {}


def _get_all_bookings(persona: dict | list) -> list:
    """Get all bookings from persona (array or single dict)."""
    if isinstance(persona, list):
        return persona
    return [persona] if persona else []


def _hotel_name_to_id(hotel_name: str) -> int:
    """Map hotel name to hotel ID for demo purposes."""
    hotel_mapping = {
        "Novotel Bahrain Al Dana Resort": 1,
        "Seaside Inn": 2,
    }
    return hotel_mapping.get(hotel_name, 1)  # Default to 1 if not found


def _room_type_to_id(hotel_id: int, room_type: str) -> Optional[int]:
    """Map room type name to room type ID for demo purposes."""
    # Mapping based on the mock data in booking_service.py
    room_type_mapping = {
        1: {  # Novotel Bahrain Al Dana Resort
            "Standard": 101,
            "Deluxe": 102,
            "Suite": 103,
        },
        2: {  # Seaside Inn
            "Standard": 201,
            "Deluxe": 202,
            "Family Suite": 203,
        },
    }
    return room_type_mapping.get(hotel_id, {}).get(room_type)


def _room_id_to_type(hotel_id: int, room_type_id: int) -> Optional[str]:
    """Map room type ID to room type name for demo purposes."""
    room_type_mapping = {
        1: {  # Novotel Bahrain Al Dana Resort
            101: "Standard",
            102: "Deluxe",
            103: "Suite",
        },
        2: {  # Seaside Inn
            201: "Standard",
            202: "Deluxe",
            203: "Family Suite",
        },
    }
    return room_type_mapping.get(hotel_id, {}).get(room_type_id)


def _load_room_types() -> dict:
    """Load room types data from JSON file."""
    try:
        room_types_file = Path(__file__).parent.parent.parent / "data" / "room_types.json"
        with open(room_types_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Convert string keys to integers
            return {int(hotel_id): room_types for hotel_id, room_types in data.items()}
    except Exception as e:
        logger.exception("Failed to load room types data | error={}", str(e))
        return {}


def _calculate_nights(check_in: str, check_out: str) -> int:
    """Calculate number of nights between check-in and check-out dates."""
    try:
        check_in_dt = datetime.strptime(check_in, "%Y-%m-%d")
        check_out_dt = datetime.strptime(check_out, "%Y-%m-%d")
        nights = (check_out_dt - check_in_dt).days
        return max(1, nights)  # At least 1 night
    except Exception as e:
        logger.exception("Failed to calculate nights | error={}", str(e))
        return 1


def _persist_personas_to_file():
    """Write DEMO_PERSONAS dictionary back to personas.json file."""
    try:
        # Save to JSON file (DEMO_PERSONAS is already updated in memory)
        success = _save_personas(DEFAULT_THREAD_ID, DEMO_PERSONAS)
        if success:
            logger.info("Successfully persisted personas to JSON file")
        return success
    except Exception as e:
        logger.exception("Failed to persist personas to JSON file | error={}", str(e))
        return False


def _get_booking_details_from_config(config: Optional[RunnableConfig]) -> List[BookingDetails]:
    """Helper function to get booking details from config."""
    try:
        user_profile = None
        if config:
            user_profile = config.get("configurable", {}).get("user_profile") or config.get("configurable", {}).get("current_guest")
        if user_profile:
            # user_profile might be a single dict or array - handle both
            return _persona_to_booking_details(user_profile)
        
        # Fallback: try to get from thread_id
        thread_id = None
        if config:
            configurable = config.get("configurable", {}) if isinstance(config, dict) else getattr(config, "configurable", {})
            thread_id = configurable.get("thread_id") if isinstance(configurable, dict) else None
        
        if thread_id and thread_id in DEMO_PERSONAS:
            bookings = DEMO_PERSONAS[thread_id]
            # Handle both array format (new) and single dict format (legacy)
            return _persona_to_booking_details(bookings)
        
        return []
    except Exception as e:
        logger.exception("Error getting booking details from config | error={}", str(e))
        return []


@tool
def get_booking_details(
    config: RunnableConfig,
) -> List[BookingDetails]:
    """
    Get booking details. In demo mode the current guest's booking is returned from context. Call this tool when a user asks about their booking or "my booking".

    Returns:
        booking_details: The details of the booking(s).
    """
    return _get_booking_details_from_config(config)
    

@tool
def cancel_booking(
    booking_id: int,
    phone: str,
):
    """
    Cancel a booking.

    Args:
        booking_id: The ID of the booking to cancel.
        phone: The phone number of the customer.
    Returns:
        cancelled_booking: The details of the cancelled booking.
    """
    try:
        logger.info("Cancelling booking | booking_id={} phone={}", booking_id, phone)
        response = cancel_booking_service(booking_id, phone)
        if response.status_code == 200:
            return CancelBooking(**response.json())
        elif response.status_code == 422:
            err = CancelBookingErrorResponse(**response.json())
            # Prefer a short, user-friendly message for UX.
            raise BookingAlreadyCancelledError(message=err.message)
        else:
            # Don't silently return None for other error codes.
            try:
                body = response.json()
            except Exception:
                body = {"message": response.text}
            raise BookingAPIError(
                "Booking cancellation failed",
                details={"status_code": response.status_code, "body": body},
            )
    except Exception as e:
        logger.exception("Failed to cancel booking | error={}", str(e))
        # Keep tool output simple for the agent/LLM.
        if isinstance(e, BookingAlreadyCancelledError):
            return e.message
        if isinstance(e, BookingAPIError):
            return "Unable to cancel the booking right now. Please try again."
        return "Failed to cancel booking"
    
    
@tool
def create_booking(
    config: RunnableConfig,
    room_type: str,
    check_in: str,
    check_out: str,
    name: Optional[str] = None,
    phone: Optional[str] = None,
    hotel_id: Optional[int] = None,
    room_type_id: Optional[int] = None,
):
    """
    Create a booking. In demo mode, if the user has a previous booking, you can call this tool with just room_type, check_in, and check_out.
    The tool will automatically get the customer name, phone, and hotel from the previous booking.
    
    IMPORTANT: If the user has an existing booking, you can call this tool with ONLY:
    - room_type: The room type name (e.g., "Standard", "Deluxe", "Suite", "Family Suite")
    - check_in: The check-in date (YYYY-MM-DD format)
    - check_out: The check-out date (YYYY-MM-DD format)
    
    The tool will automatically retrieve name, phone, and hotel_id from the previous booking.
    Only provide name, phone, hotel_id, or room_type_id if the user doesn't have a previous booking.

    Args:
        room_type: The room type name (e.g., "Standard", "Deluxe", "Suite", "Family Suite"). Required.
        check_in: The check-in date (YYYY-MM-DD format). Required.
        check_out: The check-out date (YYYY-MM-DD format). Required.
        name: Optional customer name. Will be auto-filled from previous booking if available.
        phone: Optional phone number. Will be auto-filled from previous booking if available.
        hotel_id: Optional hotel ID (1 for Novotel Bahrain Al Dana Resort, 2 for Seaside Inn). Will be auto-filled from previous booking if available.
        room_type_id: Optional room type ID. If not provided, will be converted from room_type name.
        config: Runtime config (automatically passed, used to get previous booking details if available)
    """
    try:
        # Try to get previous booking details from config
        booking_details = _get_booking_details_from_config(config)
        
        # Auto-populate from previous booking if available
        if booking_details and len(booking_details) > 0:
            previous_booking = booking_details[0]
            if not name:
                name = previous_booking.customer_name
            if not phone:
                phone = previous_booking.customer_phone
            if not hotel_id:
                hotel_name = previous_booking.hotel_name
                hotel_id = _hotel_name_to_id(hotel_name)
                logger.info("Auto-filled hotel_id from previous booking | hotel_name={} hotel_id={}", hotel_name, hotel_id)
        
        # Validate required fields
        if not name or not phone or not hotel_id:
            logger.warning("Missing required fields for booking creation | name={} phone={} hotel_id={}", name, phone, hotel_id)
            return "Unable to create booking. Missing required information. Please provide name, phone, and hotel details."
        
        # Convert room_type name to room_type_id if not provided
        if not room_type_id:
            if not room_type:
                logger.error("Missing room_type or room_type_id")
                return "Please provide either room_type name or room_type_id."
            room_type_id = _room_type_to_id(hotel_id, room_type)
            if not room_type_id:
                logger.error("Invalid room_type for hotel | room_type={} hotel_id={}", room_type, hotel_id)
                return f"Invalid room type '{room_type}' for this hotel. Please check available room types."
            logger.info("Converted room_type to room_type_id | room_type={} room_type_id={} hotel_id={}", room_type, room_type_id, hotel_id)
        
        # Validate dates
        if not check_in or not check_out:
            logger.error("Missing check-in or check-out date")
            return "Please provide both check-in and check-out dates."
        
        # Get thread_id from config or find/create one based on phone
        thread_id = None
        if config:
            configurable = config.get("configurable", {}) if isinstance(config, dict) else getattr(config, "configurable", {})
            thread_id = configurable.get("thread_id") if isinstance(configurable, dict) else None
        
        # If no thread_id from config, try to find existing persona by phone
        if not thread_id:
            for tid, bookings in DEMO_PERSONAS.items():
                # Handle both array format (new) and single dict format (legacy)
                if isinstance(bookings, list):
                    # Check if any booking in the array matches the phone
                    for booking in bookings:
                        if booking.get("phone") == phone:
                            thread_id = tid
                            logger.info("Found existing persona by phone | thread_id={} phone={}", thread_id, phone)
                            break
                    if thread_id:
                        break
                else:
                    # Legacy format: single dict
                    if bookings.get("phone") == phone:
                        thread_id = tid
                        logger.info("Found existing persona by phone | thread_id={} phone={}", thread_id, phone)
                        break
        
        # If still no thread_id, generate a new one (use a simple counter or timestamp-based)
        if not thread_id:
            # Generate a new thread_id (simple approach: use next available number)
            existing_ids = [int(tid) for tid in DEMO_PERSONAS.keys() if tid.isdigit()]
            thread_id = str(max(existing_ids) + 1 if existing_ids else 1000)
            logger.info("Generated new thread_id for new booking | thread_id={} phone={}", thread_id, phone)
        
        # Load room types data to get room details
        room_types_data = _load_room_types()
        hotel_room_types = room_types_data.get(hotel_id, [])
        
        # Find the room type details
        room_type_info = None
        for rt in hotel_room_types:
            if rt["room_type_id"] == room_type_id:
                room_type_info = rt
                break
        
        if not room_type_info:
            logger.error("Room type not found | room_type_id={} hotel_id={}", room_type_id, hotel_id)
            return f"Room type ID {room_type_id} not found for this hotel."
        
        # Calculate price
        nights = _calculate_nights(check_in, check_out)
        total_price = room_type_info["price_per_night"] * nights
        price_str = f"INR {total_price:,.0f}"
        
        # Generate booking ID
        booking_id = f"BK{random.randint(100000, 999999)}"
        
        # Get hotel name
        hotel_name = "Novotel Bahrain Al Dana Resort" if hotel_id == 1 else "Seaside Inn" if hotel_id == 2 else "Unknown Hotel"
        
        # Create new booking entry
        new_booking = {
            "booking_id": booking_id,
            "name": name,
            "phone": phone,
            "hotel_name": hotel_name,
            "room_type": room_type_info["room_type"],
            "room_details": room_type_info["room_details"],
            "bed_type": room_type_info["bed_type"],
            "check_in": check_in,
            "check_out": check_out,
            "price": price_str,
            "status": "confirmed",
            "num_adults": 2,  # Default values for new booking
            "num_children": 0,
            "payment_policy": "Pay the property before arrival",
            "breakfast_included": True,
        }
        
        # Get existing bookings for this thread_id or create new array
        is_new_thread = thread_id not in DEMO_PERSONAS
        if is_new_thread:
            DEMO_PERSONAS[thread_id] = []
            logger.info("Creating NEW thread_id entry | thread_id={} phone={} name={}", thread_id, phone, name)
        else:
            # Get latest booking to preserve some defaults if available
            existing_bookings = DEMO_PERSONAS[thread_id]
            if isinstance(existing_bookings, list) and existing_bookings:
                latest_booking = existing_bookings[-1]
                new_booking["num_adults"] = latest_booking.get("num_adults", 2)
                new_booking["num_children"] = latest_booking.get("num_children", 0)
                new_booking["payment_policy"] = latest_booking.get("payment_policy", "Pay the property before arrival")
                new_booking["breakfast_included"] = latest_booking.get("breakfast_included", True)
            elif isinstance(existing_bookings, dict):
                # Legacy format: convert to array
                DEMO_PERSONAS[thread_id] = [existing_bookings]
                new_booking["num_adults"] = existing_bookings.get("num_adults", 2)
                new_booking["num_children"] = existing_bookings.get("num_children", 0)
                new_booking["payment_policy"] = existing_bookings.get("payment_policy", "Pay the property before arrival")
                new_booking["breakfast_included"] = existing_bookings.get("breakfast_included", True)
            logger.info("Adding booking to existing thread_id | thread_id={} total_bookings={}", 
                       thread_id, len(DEMO_PERSONAS[thread_id]) + 1)
        
        # Append new booking to the array
        DEMO_PERSONAS[thread_id].append(new_booking)
        total_bookings = len(DEMO_PERSONAS[thread_id])
        logger.info("Booking added to DEMO_PERSONAS | thread_id={} booking_id={} total_bookings={}", 
                   thread_id, booking_id, total_bookings)
        
        # Persist changes to personas.json file (includes all personas, including new entries)
        persist_success = _persist_personas_to_file()
        if not persist_success:
            logger.error("Failed to persist personas to JSON file, but booking was created in memory | thread_id={}", thread_id)
            # Continue anyway - booking is created in memory
        else:
            logger.info("Successfully persisted personas to JSON file | thread_id={} booking_id={} is_new_thread={} total_threads={} bookings_in_thread={}", 
                      thread_id, booking_id, is_new_thread, len(DEMO_PERSONAS), total_bookings)
        
        # Create and return BookingDetails response
        booking = BookingDetails(
            id=booking_id,
            customer_name=name,
            customer_phone=phone,
            hotel_name=hotel_name,
            room_type=room_type_info["room_type"],
            room_details=room_type_info["room_details"],
            check_in=check_in,
            check_out=check_out,
            total_price=price_str,
            status="confirmed",
            num_adults=new_booking.get("num_adults"),
            num_children=new_booking.get("num_children"),
            bed_type=room_type_info["bed_type"],
            payment_policy=new_booking.get("payment_policy"),
            breakfast_included=new_booking.get("breakfast_included"),
        )
        
        logger.info(
            "Successfully created booking | thread_id={} booking_id={} room_type={} check_in={} check_out={} price={}",
            thread_id, booking_id, room_type_info["room_type"], check_in, check_out, price_str
        )
        
        return booking
        
    except Exception as e:
        logger.exception("Failed to create booking | error={}", str(e))
        return "Failed to create booking. Please try again or contact customer support."
    
    
@tool
def get_room_availability(
    hotel_id: int,
    room_type_id: int,
    check_in: str,
    check_out: str,
):
    """
    Get room availability.

    Args:
        hotel_id: The ID of the hotel.
        room_type_id: The ID of the room type.
        check_in: The check-in date.
        check_out: The check-out date.
    Returns:
        room_availability: The availability of the room.
    """
    try:
        room_availability = room_availability_service(hotel_id, room_type_id, check_in, check_out)
        return room_availability
    except Exception as e:
        logger.exception("Failed to get room availability | error={}", str(e))
        return "Failed to get room availability"


@tool
def suggest_room_types(
    config: RunnableConfig,
    hotel_id: Optional[int] = None,
    check_in: Optional[str] = None,
    check_out: Optional[str] = None,
    current_room_type_id: Optional[int] = None,
    budget_range: Optional[str] = None,
) -> List[RoomTypeSuggestion]:
    """
    Suggest available room types with prices for a hotel. Use this tool when a user asks about:
    - Alternative room types
    - Room upgrades or downgrades
    - Cheaper or more expensive options
    - Available room types and their prices
    - Comparing different room types
    
    IMPORTANT: In demo mode, if the user has an existing booking, you can call this tool WITHOUT parameters.
    The tool will automatically get the booking details from context using get_booking_details.
    Only provide hotel_id, check_in, check_out if the user doesn't have an existing booking.

    Args:
        hotel_id: Optional ID of the hotel (1 for Novotel Bahrain Al Dana Resort, 2 for Seaside Inn). If not provided, will use current booking's hotel.
        check_in: Optional check-in date (YYYY-MM-DD format). If not provided, will use current booking's check-in date.
        check_out: Optional check-out date (YYYY-MM-DD format). If not provided, will use current booking's check-out date.
        current_room_type_id: Optional current room type ID to calculate price differences for upgrades/downgrades
        budget_range: Optional budget filter - "low", "medium", or "high"
        config: Runtime config (automatically passed, used to get current booking details if available)
    
    Returns:
        List of room type suggestions with prices, amenities, and availability
    """
    try:
        # If parameters are missing, try to get booking details
        if not hotel_id or not check_in or not check_out:
            user_profile = None
            
            # Try to get from config if available
            if config:
                user_profile = config.get("configurable", {}).get("user_profile") or config.get("configurable", {}).get("current_guest")
            
            # If user_profile found in config, use it
            if user_profile:
                if not hotel_id:
                    hotel_name = user_profile.get("hotel_name", "")
                    if hotel_name:
                        hotel_id = _hotel_name_to_id(hotel_name)
                if not check_in:
                    check_in = user_profile.get("check_in", "")
                if not check_out:
                    check_out = user_profile.get("check_out", "")
                if not current_room_type_id:
                    room_type = user_profile.get("room_type", "")
                    if room_type and hotel_id:
                        current_room_type_id = _room_type_to_id(hotel_id, room_type)
            else:
                # If config not available or user_profile not found, try calling get_booking_details
                try:
                    if config:
                        booking_details = _get_booking_details_from_config(config)
                        if booking_details and len(booking_details) > 0:
                            booking = booking_details[0]
                            if not hotel_id:
                                hotel_name = booking.hotel_name
                                hotel_id = _hotel_name_to_id(hotel_name)
                            if not check_in:
                                check_in = booking.check_in
                            if not check_out:
                                check_out = booking.check_out
                            if not current_room_type_id:
                                room_type = booking.room_type
                                if room_type and hotel_id:
                                    current_room_type_id = _room_type_to_id(hotel_id, room_type)
                except Exception as e:
                    logger.debug("Could not get booking details | error={}", str(e))
        
        if not hotel_id or not check_in or not check_out:
            logger.warning("Missing required parameters for suggest_room_types | hotel_id={} check_in={} check_out={}. Config available: {}", hotel_id, check_in, check_out, config is not None)
            return []
        
        suggestions = get_room_type_suggestions_service(
            hotel_id=hotel_id,
            check_in=check_in,
            check_out=check_out,
            current_room_type_id=current_room_type_id,
            budget_range=budget_range,
        )
        
        logger.info("Successfully retrieved {} room type suggestions", len(suggestions))
        return suggestions
        
    except Exception as e:
        logger.exception("Failed to suggest room types | error={}", str(e))
        return []


@tool
def modify_booking(
    config: RunnableConfig,
    check_in: Optional[str] = None,
    check_out: Optional[str] = None,
    room_type_id: Optional[int] = None,
):
    """
    Modify an existing booking by changing the room type and/or dates. 
    In demo mode, this updates the persona's booking data directly.
    
    IMPORTANT: This tool automatically gets the current booking from context.
    You only need to provide the fields you want to change:
    - room_type_id: The new room type ID (101-103 for Novotel Bahrain Al Dana Resort, 201-203 for Seaside Inn)
    - check_in: New check-in date (YYYY-MM-DD format)
    - check_out: New check-out date (YYYY-MM-DD format)
    
    At least one parameter (room_type_id, check_in, or check_out) must be provided.
    
    Args:
        check_in: Optional new check-in date (YYYY-MM-DD)
        check_out: Optional new check-out date (YYYY-MM-DD)
        room_type_id: Optional new room type ID to change to
        config: Runtime config (automatically passed, used to get current booking and thread_id)
    
    Returns:
        Modified booking details with updated room type, dates, and recalculated price
    """
    try:
        logger.info(
            "modify_booking called | room_type_id={} check_in={} check_out={} config_present={}",
            room_type_id, check_in, check_out, config is not None
        )
        
        # Use provided config (config is passed automatically by LangChain when tools are invoked)
        effective_config = config
        
        # Get thread_id and current booking from config
        thread_id = None
        user_profile = None
        
        if effective_config:
            configurable = effective_config.get("configurable", {}) if isinstance(effective_config, dict) else getattr(effective_config, "configurable", {})
            thread_id = configurable.get("thread_id") if isinstance(configurable, dict) else None
            user_profile = (configurable.get("user_profile") or configurable.get("current_guest")) if isinstance(configurable, dict) else None
            logger.info("Config extracted | thread_id={} has_user_profile={}", thread_id, user_profile is not None)
        
        # Always get booking details first - this is the most reliable way to get thread_id
        # get_booking_details works, so use it to find the persona
        logger.info("Getting booking details to find thread_id")
        try:
            # Call helper function to get booking details from config
            booking_details = _get_booking_details_from_config(effective_config)
            
            if booking_details and len(booking_details) > 0:
                # We have booking details, find thread_id by matching phone
                booking = booking_details[0]
                phone = booking.customer_phone
                logger.info("Got booking details | phone={} hotel={} booking_id={}", 
                           phone, booking.hotel_name, booking.id)
                
                # Search DEMO_PERSONAS for matching phone
                for tid, bookings in DEMO_PERSONAS.items():
                    # Handle both array format (new) and single dict format (legacy)
                    if isinstance(bookings, list):
                        # Get latest booking for user_profile
                        if bookings and bookings[-1].get("phone") == phone:
                            thread_id = tid
                            user_profile = bookings[-1]  # Use latest booking
                            logger.info("Found thread_id from phone match | thread_id={} phone={}", thread_id, phone)
                            break
                    else:
                        # Legacy format: single dict
                        if bookings.get("phone") == phone:
                            thread_id = tid
                            user_profile = bookings
                            logger.info("Found thread_id from phone match | thread_id={} phone={}", thread_id, phone)
                            break
            else:
                logger.warning("get_booking_details returned empty list - no booking found")
        except Exception as e:
            logger.exception("Could not get booking details | error={}", str(e))
        
        if not thread_id or not user_profile:
            logger.error("Unable to modify booking - missing thread_id or user_profile | thread_id={} has_user_profile={}", 
                         thread_id, user_profile is not None)
            return "Unable to modify booking. Please ensure you have an existing booking."
        
        # Check if at least one parameter is provided
        if not room_type_id and not check_in and not check_out:
            logger.warning("No modification parameters provided")
            return "Please provide at least one parameter to modify: room_type_id, check_in, or check_out."
        
        # Get current booking details (get latest booking from array)
        bookings_list = DEMO_PERSONAS.get(thread_id)
        if not bookings_list:
            logger.error("No bookings found for thread_id={}", thread_id)
            return f"No booking found for thread_id: {thread_id}"
        
        # Handle both array format (new) and single dict format (legacy)
        if isinstance(bookings_list, list):
            if not bookings_list:
                logger.error("Empty bookings array for thread_id={}", thread_id)
                return f"No booking found for thread_id: {thread_id}"
            persona = bookings_list[-1]  # Get latest booking
        else:
            # Legacy format: single dict, convert to array
            persona = bookings_list
            DEMO_PERSONAS[thread_id] = [persona]
        
        logger.info("Persona found | hotel_name={} current_room_type={} check_in={} check_out={}", 
                   persona.get("hotel_name"), persona.get("room_type"), 
                   persona.get("check_in"), persona.get("check_out"))
        
        # Get hotel_id from current booking
        hotel_name = persona.get("hotel_name", "")
        hotel_id = _hotel_name_to_id(hotel_name)
        
        # Determine new values (use existing if not provided)
        new_check_in = check_in if check_in else persona.get("check_in", "")
        new_check_out = check_out if check_out else persona.get("check_out", "")
        new_room_type_id = room_type_id if room_type_id else _room_type_to_id(hotel_id, persona.get("room_type", ""))
        
        logger.info("New values determined | new_check_in={} new_check_out={} new_room_type_id={}", 
                   new_check_in, new_check_out, new_room_type_id)
        
        if not new_check_in or not new_check_out or not new_room_type_id:
            logger.error("Missing required booking information | check_in={} check_out={} room_type_id={}", 
                        new_check_in, new_check_out, new_room_type_id)
            return "Missing required booking information. Cannot proceed with modification."
        
        # Load room types data
        room_types_data = _load_room_types()
        hotel_room_types = room_types_data.get(hotel_id, [])
        logger.info("Loaded room types | hotel_id={} num_room_types={}", hotel_id, len(hotel_room_types))
        
        # Find the new room type details
        new_room_type_info = None
        for rt in hotel_room_types:
            if rt["room_type_id"] == new_room_type_id:
                new_room_type_info = rt
                break
        
        if not new_room_type_info:
            logger.error("Room type not found | room_type_id={} hotel_id={} hotel_name={}", 
                        new_room_type_id, hotel_id, hotel_name)
            return f"Room type ID {new_room_type_id} not found for hotel {hotel_name}."
        
        # Calculate new price
        nights = _calculate_nights(new_check_in, new_check_out)
        new_total_price = new_room_type_info["price_per_night"] * nights
        new_price_str = f"INR {new_total_price:,.0f}"
        
        # Update the latest booking in the array (persona is a reference to bookings_list[-1])
        persona["room_type"] = new_room_type_info["room_type"]
        persona["room_details"] = new_room_type_info["room_details"]
        persona["bed_type"] = new_room_type_info["bed_type"]
        persona["check_in"] = new_check_in
        persona["check_out"] = new_check_out
        persona["price"] = new_price_str
        
        # Ensure bookings_list is updated (it should be since persona is a reference)
        # But make sure it's an array
        if not isinstance(DEMO_PERSONAS[thread_id], list):
            DEMO_PERSONAS[thread_id] = [persona]
        
        # Persist changes to file
        _persist_personas_to_file()
        
        # Create and return ModifyBooking response
        modified_booking = ModifyBooking(
            id=persona.get("booking_id", ""),
            customer_name=persona.get("name", ""),
            customer_phone=persona.get("phone", ""),
            hotel_name=hotel_name,
            room_type=new_room_type_info["room_type"],
            room_details=new_room_type_info["room_details"],
            check_in=new_check_in,
            check_out=new_check_out,
            total_price=new_price_str,
            status=persona.get("status", "confirmed"),
            num_adults=persona.get("num_adults"),
            num_children=persona.get("num_children"),
            bed_type=new_room_type_info["bed_type"],
            payment_policy=persona.get("payment_policy"),
            breakfast_included=persona.get("breakfast_included"),
        )
        
        logger.info(
            "Successfully modified booking | thread_id={} room_type_id={} check_in={} check_out={} new_price={}",
            thread_id, new_room_type_id, new_check_in, new_check_out, new_price_str
        )
        
        logger.debug("Modified booking details | booking_id={} customer_name={} hotel_name={} room_type={} price={}",
                    modified_booking.id, modified_booking.customer_name, modified_booking.hotel_name,
                    modified_booking.room_type, modified_booking.total_price)
        
        return modified_booking
        
    except Exception as e:
        logger.exception("Failed to modify booking | error={}", str(e))
        return "Failed to modify booking. Please try again or contact customer support."