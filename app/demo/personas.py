"""
Demo personas: thread_id -> user/booking persona for demo mode.
Two thread IDs, each with its own persona (name, phone, hotel_name, room_type, price, num_guests).

Data is loaded from app/data/personas.json file.
"""

import json
from pathlib import Path
from typing import Dict, Any

# Path to the JSON file
_PERSONAS_JSON_PATH = Path(__file__).parent.parent / "data" / "personas.json"


def _load_personas() -> tuple[str, Dict[str, Any]]:
    """Load personas data from JSON file."""
    try:
        with open(_PERSONAS_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        default_thread_id = data.get("default_thread_id", "1122")
        personas = data.get("personas", {})
        return default_thread_id, personas
    except FileNotFoundError:
        # Return defaults if file doesn't exist
        return "1122", {}
    except Exception as e:
        # Log error and return defaults
        import sys
        print(f"Error loading personas.json: {e}", file=sys.stderr)
        return "1122", {}


def _save_personas(default_thread_id: str, personas: Dict[str, Any]) -> bool:
    """Save personas data to JSON file."""
    try:
        data = {
            "default_thread_id": default_thread_id,
            "personas": personas
        }
        with open(_PERSONAS_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        import sys
        print(f"Error saving personas.json: {e}", file=sys.stderr)
        return False


# Load personas on module import
DEFAULT_THREAD_ID, DEMO_PERSONAS = _load_personas()

# Export functions for saving (used by booking.py)
__all__ = ["DEFAULT_THREAD_ID", "DEMO_PERSONAS", "_save_personas", "_load_personas"]
