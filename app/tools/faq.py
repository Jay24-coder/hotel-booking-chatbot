"""
FAQ-related tools for searching and fetching FAQ items.

This module contains tools for retrieving FAQ items, and other data
related to FAQ.
"""

import json
from pathlib import Path
from langchain_core.tools import tool
from app.core.logging import logger


@tool
def get_faq_answers(
    category: str,
) -> str:
    """
    Retrieve FAQ answer by category.

    Args:
        category: 
            The specific category name to retrieve the FAQ answer for.
            Available categories: check_in_out_times, wifi_password, extra_bedding,
            pool_hours, shopping_directions, gym_hours, airport_taxi, breakfast_menu,
            local_attractions, late_checkout, smart_tv_connection, cancellation_policy

    Returns:
        str: The answer text for the requested category, or an error message if category not found.
    """
    logger.info("FAQ search invoked | category={}", category)
    
    try:
        # Load FAQ data from JSON file
        faq_data_path = Path(__file__).resolve().parent.parent / "data" / "faq_data.json"
        with open(faq_data_path, "r", encoding="utf-8") as f:
            faq_data = json.load(f)
        
        # Check if FAQ data is empty
        if not faq_data or len(faq_data) == 0:
            logger.warning("FAQ_DATA is empty")
            return "No FAQ data available."
        
        # Filter FAQ by category (case-insensitive for robustness)
        category_lower = category.lower().strip()
        matching_faqs = [
            faq for faq in faq_data 
            if faq.get("category", "").lower() == category_lower
        ]
        
        # Handle category not found
        if not matching_faqs:
            logger.warning("Category not found | category={}", category)
            return f"No FAQ found for category: {category}"
        
        # Handle multiple matches (shouldn't happen with granular categories, but log if it does)
        if len(matching_faqs) > 1:
            logger.warning("Multiple FAQs found for category | category={} count={}", category, len(matching_faqs))
        
        # Get the answer from the first matching FAQ
        answer = matching_faqs[0].get("answer", "")
        
        if not answer:
            logger.warning("FAQ answer is empty | category={}", category)
            return f"FAQ answer is empty for category: {category}"
        
        return answer
        
    except Exception as e:
        logger.exception("Failed to get FAQ answer | category={} error={}", category, str(e))
        return f"Error retrieving FAQ: {str(e)}"

