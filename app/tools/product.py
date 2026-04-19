"""
Product-related tools for searching and fetching menu items.

This module contains tools for retrieving menu items, products, and other data
related to product recommendations.
"""

from typing_extensions import Annotated
from langgraph.types import Command
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool, InjectedToolCallId
from app.services.common_utils import product_card_processing, search_menu_items
from app.schemas.chat import Card
from app.schemas.menu import MenuItem
from loguru import logger


@tool
def get_menu_items(
    search_query: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """
    Search items (via Typesense) based on customer preferences.

    Args:
        search_query: 
            User query should answer the following questions:
            - Is the gift for corporate?
            - What is the occasion? (e.g., Diwali, birthday, anniversary, Christmas, etc.)


    Returns:
        name: str
        id: int
        type_id: int
        slug: str
        description: str
    """
    logger.info("Product search invoked | query={}", search_query)
    
    try:
        # Search menu items via Typesense
        products = search_menu_items(query=search_query, k=2)
        logger.info("Typesense raw hits retrieved")
    except Exception as e:
        logger.exception("Failed to search menu items | query={} error={}", search_query, str(e))
        tool_message = ToolMessage(
            content=f"Error searching menu items: {str(e)}",
            name="get_vendor_recommendation",
            tool_call_id=tool_call_id,
        )
        return Command(
            update={
                "product_card_response": [],
                "conversation_history": [tool_message],
                "product_recommendations_msgs": [tool_message],
            }
        )
    
    try:
        # Parse Typesense results into MenuItem objects
        products = MenuItem.from_typesense_data(products=products["results"])
        logger.info("Parsed {} MenuItem records", len(products))
    except KeyError as e:
        logger.exception("Invalid data structure in Typesense response | error={}", str(e))
        tool_message = ToolMessage(
            content=f"Error parsing menu items: Invalid data structure",
            name="get_vendor_recommendation",
            tool_call_id=tool_call_id,
        )
        return Command(
            update={
                "product_card_response": [],
                "conversation_history": [tool_message],
                "product_recommendations_msgs": [tool_message],
            }
        )
    except Exception as e:
        logger.exception("Failed to parse menu items | error={}", str(e))
        tool_message = ToolMessage(
            content=f"Error parsing menu items: {str(e)}",
            name="get_vendor_recommendation",
            tool_call_id=tool_call_id,
        )
        return Command(
            update={
                "product_card_response": [],
                "conversation_history": [tool_message],
                "product_recommendations_msgs": [tool_message],
            }
        )
    
    tool_message = ToolMessage(
        content=str(products),
        name="get_vendor_recommendation",
        tool_call_id=tool_call_id,
    )

    if products != []:
        try:
            logger.info("Starting product processing for displaying cards")
            products_card_processed = product_card_processing(products)
        except Exception as e:
            logger.exception("Failed to process product cards | error={}", str(e))
            return Command(
                update={
                    "product_card_response": [],
                    "conversation_history": [tool_message],
                    "product_recommendations_msgs": [tool_message],
                }
            )
        
        try:
            logger.info("BEFORE CARD")
            card = Card(**products_card_processed)
            logger.info("AFTER CARD")
        except Exception as e:
            logger.exception("Failed to create Card object | error={}", str(e))
            return Command(
                update={
                    "product_card_response": [],
                    "conversation_history": [tool_message],
                    "product_recommendations_msgs": [tool_message],
                }
            )

        try:
            more_products_url = "https://woich.in/search?lat=&long=&expedition=+&query=" + "+".join(search_query.split())
            return Command(
                update={
                    "product_card_response": [card],
                    "conversation_history": [tool_message],
                    "product_recommendations_msgs": [tool_message],
                    "more_products_url": more_products_url,
                }
            )
        except Exception as e:
            logger.exception("Failed to build Command response | error={}", str(e))
            return Command(
                update={
                    "product_card_response": [],
                    "conversation_history": [tool_message],
                    "product_recommendations_msgs": [tool_message],
                }
            )

    logger.info("No products found; returning empty card set")
    return Command(
        update={
            "product_card_response": [],
            "conversation_history": [tool_message],
            "product_recommendations_msgs": [tool_message],
        }
    )

