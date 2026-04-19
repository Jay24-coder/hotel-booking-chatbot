# IMPORT LOGGING CONFIG FIRST - before any other app imports
# This ensures all modules use the configured logger
import app.core.logging  # noqa: F401

from fastapi import FastAPI

from app.api.v1.router import router as v1_router

# Create FastAPI app instance
app = FastAPI(title="Hotel Booking Chatbot API", version="1.0.0")

# Include API v1 router (includes /api/v1/chat/webhook)
app.include_router(v1_router)
