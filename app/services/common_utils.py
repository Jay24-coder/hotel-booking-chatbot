from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import AIMessage, ToolMessage
import re
import html
from app.core.prompt_loader import load_prompt as prompt_loader_load
import os
import json
import requests
from dotenv import load_dotenv
from loguru import logger


load_dotenv()
CHATWOOT_API_BASE_URL = os.getenv("CHATWOOT_API_BASE_URL")
CHATWOOT_ACCESS_TOKEN = os.getenv("CHATWOOT_ACCESS_TOKEN")
IMAGE_SERVICE_BASE_URL = os.getenv("IMAGE_SERVICE_BASE_URL")
TYPESENSE_SEARCH_URL = os.getenv("TYPESENSE_SEARCH_URL")
X_TYPESENSE_API_KEY = os.getenv("X_TYPESENSE_API_KEY")
order_api_url = os.getenv("ORDER-API-URL")
order_api_token = os.getenv("X-ACCESS-TOKEN")


def extract_content(conversation_history):
    print("len of conversation history:", len(conversation_history))

    if len(conversation_history) <= 1:
        content = ""
    elif len(conversation_history) > 1:
        content = "<message> "
        for i in conversation_history:
            content += i.content + " <message> "

    return content


def summarize_userquestion_conversation(
    conversation_history, user_query, prompt_template
):
    content = extract_content(conversation_history=conversation_history)
    prompt_template = PromptTemplate.from_template(prompt_template)
    model = ChatOpenAI(model="gpt-4.1-mini", temperature=0.1)
    formatted_prompt = prompt_template.invoke(
        {"content": content, "current_question": user_query}
    )
    response = model.invoke(formatted_prompt)
    return response.content


def _fetch_menu_images(menu_ids: list[str]) -> dict[str, str]:
    if not menu_ids:
        return {}
    # Deduplicate and build query
    unique_ids = [mid for mid in dict.fromkeys([m for m in menu_ids if m])]
    try:
        ids_param = ",".join(unique_ids)
        url = f"{IMAGE_SERVICE_BASE_URL}/api/image-get?menu_item_ids={ids_param}"
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        payload = resp.json()
        images = {}
        for entry in payload.get("data", []) or []:
            mid = str(entry.get("mID")) if entry.get("mID") is not None else None
            file_url = entry.get("file")
            if mid and file_url:
                images[mid] = file_url
        return images
    except Exception as exc:
        logger.warning("Failed to fetch menu images | menu_ids={} error={}", menu_ids, exc)
        return {}


def product_card_processing(products):
    items = []
    # Collect menu IDs for image lookup
    menu_ids = []
    for i in products:
        if hasattr(i, "menu_id") and i.menu_id is not None:
            menu_ids.append(str(i.menu_id))
    menu_id_to_image = _fetch_menu_images(menu_ids)

    for i in products:
        # Sanitize description by stripping HTML tags and unescaping entities
        description = i.description if hasattr(i, "description") else ""
        description = html.unescape(re.sub(r"<[^>]+>", "", description or ""))
        description = "\n".join(description.split("\n")[:2])
        # Resolve image URL using menu_id mapping, fallback to static image
        fallback_image = "https://images.pexels.com/photos/376464/pexels-photo-376464.jpeg"
        resolved_image = fallback_image
        if hasattr(i, "menu_id") and i.menu_id is not None:
            resolved_image = menu_id_to_image.get(str(i.menu_id), fallback_image)
        item = {
            "media_url": resolved_image,
            "title": i.name,
            "description": i.restaurant_name + ": " + description,
            "actions": [
                {
                    "type": "link",
                    "text": "View item",
                    "url": "https://woich.in/woicher/"
                    + i.restaurant_slug+"/menu-item/"+str(i.id),
                }
            ],
        }

        items.append(item)

    result = {
        "content": "card message",
        "message_type": "outgoing",
        "private": "False",
        "content_type": "cards",
        "content_attributes": {"items": items},
    }

    return result


def handoff_processing(messages: list):
    """
    Process messages for handoff, extracting key moments from conversation.
    
    Args:
        messages: List of messages from conversation history.
        
    Returns:
        str: Concatenated key moments from the conversation.
    """
    key_moments = ""
    for message in messages:
        if isinstance(message, AIMessage) and message.content != "":
            ai_message = AIMessage(
                content=message.content
            )
            key_moments += str(ai_message)
            
        elif isinstance(message, ToolMessage):
            tool_message = ToolMessage(
                content=message.content
            )
            key_moments += str(tool_message)
            
        else:
            key_moments += str(message)
            
    return key_moments

# Note: transfer_customer_executive and conversation_status have been moved to
# app.integrations.external_apis.chatwoot.Chatwoot class methods:
# - transfer_customer_executive() -> Chatwoot.transfer_customer_executive()
# - conversation_status() -> Chatwoot.toggle_conversation_status()

def typesense_call(url: str, query: str, typesense_api_token: str):
    headers = {
            "Content-Type": "application/json",
            "X-TYPESENSE-API-KEY": typesense_api_token,
        }

    payload = json.dumps({
        "searches": [
            {
            "collection": "products",
            "q": query,
            "nl_query": True,
            "query_by": "features",
            "nl_model_id": "product-agent",
            "facet_by": "features.fit,features.waist_rise",
            "nl_query_debug": True
            }
        ]
    })
    
    try:
        response = requests.request("POST", url, headers=headers, data=payload, timeout=20)
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        logger.exception("typesense_call failed | url={} query={}", url, query)
        raise


def search_menu_items(query: str, k: int = 5):
    """
    Fetch menu items (gifts/restaurants/yoga) from the Typesense search endpoint.

    Args:
        query: Natural language query provided by the user.
        k: Maximum number of results to return from Typesense.

    Returns:
        dict: Raw JSON response from Typesense.
    """
    if not query:
        raise ValueError("Query must be provided for Typesense search.")

    if not TYPESENSE_SEARCH_URL or not X_TYPESENSE_API_KEY:
        raise RuntimeError("TYPESENSE_SEARCH_URL or X_TYPESENSE_API_KEY is not configured.")

    headers = {
        "Content-Type": "application/json",
        "X_TYPESENSE_API_KEY": X_TYPESENSE_API_KEY,
    }

    params = {
        "q": query,
        "k": k,
    }

    try:
        response = requests.get(
            TYPESENSE_SEARCH_URL,
            headers=headers,
            params=params,
            timeout=20,
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        logger.exception("Typesense search failed | query={} params={}", query, params)
        raise
    
    
def fetch_orders_by_email(email: str) -> dict:
    """Fetch orders from order API for a given email."""
    headers = {
        "Content-Type": "application/json",
        "X-ACCESS-TOKEN": order_api_token,
    }
    payload = {"email": email}
    url = order_api_url
    
    try:
        response = requests.post(url=url, headers=headers, json=payload, timeout=20)
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        logger.exception("Failed to fetch orders | email={}", email)
        return {}
    

def search_hotels(query: str, k: int = 5):
    """
    Search hotels (via Typesense) based on customer preferences.
    """
    