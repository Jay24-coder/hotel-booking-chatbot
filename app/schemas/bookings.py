from pydantic import BaseModel
from typing import Dict, List, Optional

class BookingDetails(BaseModel):
    id: str
    customer_name: str
    customer_phone: str
    hotel_name: str
    room_type: str
    room_details: Optional[str] = None
    check_in: str
    check_out: str
    total_price: str
    status: str
    num_adults: Optional[int] = None
    num_children: Optional[int] = None
    bed_type: Optional[str] = None
    payment_policy: Optional[str] = None
    breakfast_included: Optional[bool] = None
    
class CancelBooking(BaseModel):
    id: int
    customer_name: str
    customer_phone: str
    hotel_name: str
    room_type: str
    check_in: str
    check_out: str
    total_price: float
    status: str
    
class CreateBooking(BaseModel):
    id: int
    customer_name: str
    customer_phone: str
    hotel_name: str
    room_type: str
    check_in: str
    check_out: str
    total_price: float
    status: str
    
class RoomAvailability(BaseModel):
    available_rooms: int


class RoomTypeSuggestion(BaseModel):
    room_type_id: int
    room_type: str
    room_details: str
    price: str
    bed_type: str
    amenities: Optional[List[str]] = None
    available: bool
    upgrade_price_difference: Optional[float] = None
    description: Optional[str] = None


class CancelBookingErrorResponse(BaseModel):
    message: str


class ModifyBooking(BaseModel):
    id: str
    customer_name: str
    customer_phone: str
    hotel_name: str
    room_type: str
    room_details: Optional[str] = None
    check_in: str
    check_out: str
    total_price: str
    status: str
    num_adults: Optional[int] = None
    num_children: Optional[int] = None
    bed_type: Optional[str] = None
    payment_policy: Optional[str] = None
    breakfast_included: Optional[bool] = None


# Cab booking schemas
class CabBookingDetails(BaseModel):
    id: int
    customer_name: str
    customer_phone: str
    pickup_location: str
    dropoff_location: str
    pickup_datetime: str
    number_of_passengers: int
    total_price: float
    status: str
    booking_date: str


class CabQuote(BaseModel):
    pickup_location: str
    dropoff_location: str
    pickup_datetime: str
    estimated_price: float
    estimated_duration_minutes: int
    available: bool


class CreateCabBooking(BaseModel):
    id: int
    customer_name: str
    customer_phone: str
    pickup_location: str
    dropoff_location: str
    pickup_datetime: str
    number_of_passengers: int
    total_price: float
    status: str