"""
Local attractions tools for searching and fetching attraction information.

This module contains tools for retrieving local attractions based on category.
"""

import json
from pathlib import Path
from typing import List, Dict, Any
from langchain_core.tools import tool
from loguru import logger


def _load_attractions_data() -> List[Dict[str, Any]]:
    """Load attractions data from JSON file."""
    try:
        attractions_file = Path(__file__).resolve().parent.parent.parent / "data" / "attractions_data.json"
        with open(attractions_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except FileNotFoundError:
        logger.warning("Attractions data file not found")
        return []
    except json.JSONDecodeError as e:
        logger.exception("Failed to parse attractions data JSON | error={}", str(e))
        return []
    except Exception as e:
        logger.exception("Failed to load attractions data | error={}", str(e))
        return []


def _is_kid_friendly(attraction: Dict[str, Any]) -> bool:
    """
    Determine if an attraction is kid-friendly based on category and description.
    
    Kid-friendly attractions include:
    - Parks (outdoor activities, playgrounds)
    - Museums with children pricing mentioned
    - Entertainment venues like cinemas
    - Family-friendly restaurants
    - Historic sites with children pricing
    """
    category = attraction.get("category", "").lower()
    description = attraction.get("description", "").lower()
    admission = attraction.get("admission", "").lower()
    
    # Parks are generally kid-friendly
    if category == "parks":
        return True
    
    # Entertainment venues like cinemas are kid-friendly
    if category == "entertainment" and ("cinema" in description or "movie" in description):
        return True
    
    # Museums and historic sites with children pricing are kid-friendly
    if category in ["museums", "historic_sites"]:
        if "children" in admission or "child" in admission or "kids" in description:
            return True
    
    # Family-friendly restaurants (food markets, casual dining)
    if category == "restaurants":
        if "market" in description or "food" in description and "truck" in description:
            return True
    
    return False


@tool
def get_local_attractions(category: str) -> List[Dict[str, Any]]:
    """
    Retrieve local attractions by category. This tool searches for attractions matching the specified category.

    Args:
        category: The category to search for. Available categories include:
            - "museums": Art galleries, history museums, and cultural centers
            - "parks": Parks, trails, and outdoor recreation areas
            - "restaurants": Dining establishments and food markets
            - "entertainment": Live music venues, cinemas, and entertainment venues
            - "historic_sites": Historic districts, landmarks, and heritage sites
            - "local_attractions": General category that matches all attractions (use for broad searches)
            - "kid_friendly": Kid-friendly attractions (parks, museums with children pricing, cinemas, family restaurants)
    
    Returns:
        List of attraction dictionaries with details including name, description, distance, address, opening hours, and admission information. Returns empty list if no matches found.
    """
    logger.info("Local attractions search invoked | category={}", category)
    
    try:
        attractions_data = _load_attractions_data()
        
        if not attractions_data or len(attractions_data) == 0:
            logger.warning("Attractions data is empty")
            return []
        
        # Normalize category for matching (case-insensitive, strip whitespace)
        category_lower = category.lower().strip()
        
        # Special handling for "kid_friendly" - return kid-friendly attractions
        if category_lower == "kid_friendly":
            logger.info("Returning kid-friendly attractions")
            kid_friendly_attractions = [
                attraction for attraction in attractions_data
                if _is_kid_friendly(attraction)
            ]
            logger.info("Found {} kid-friendly attractions", len(kid_friendly_attractions))
            return kid_friendly_attractions
        
        # Special handling for "local_attractions" - return all attractions
        if category_lower == "local_attractions":
            logger.info("Returning all attractions for local_attractions category")
            return attractions_data
        
        # Filter attractions by category (case-insensitive matching)
        matching_attractions = [
            attraction for attraction in attractions_data
            if attraction.get("category", "").lower() == category_lower
        ]
        
        if not matching_attractions:
            logger.warning("No attractions found for category | category={}", category)
            return []
        
        logger.info("Found {} attractions for category | category={}", len(matching_attractions), category)
        return matching_attractions
        
    except Exception as e:
        logger.exception("Failed to get local attractions | category={} error={}", category, str(e))
        return []
