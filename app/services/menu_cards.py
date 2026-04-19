from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Sequence

import requests
from loguru import logger

from app.services.database import DatabaseConnection
from app.schemas.menu import MenuItem

DEFAULT_CARD_IMAGE = (
    "https://cdn.shopify.com/s/files/1/0673/1867/7639/files/"
    "5d9e8333-1c65-47a4-bd5b-56c2bea1017d1648450730888-URBANIC-Women-Jeans-8961648450730467-1.jpg"
    "?v=1753087460"
)


@dataclass(slots=True)
class MenuApiRecord:
    """
    Lightweight container for the subset of fields we require from the API.
    """

    menu_item_id: int
    restaurant_id: int
    name: str = ""
    description: str = ""
    image_url: str = ""


def fetch_menu_payload(api_url: str, params: Dict[str, Any] | None = None, timeout: int = 10) -> Dict[str, Any]:
    """
    Make the external API call and return the parsed JSON payload.
    """

    logger.info("Fetching menu payload | url={} params={}", api_url, params)
    try:
        response = requests.get(api_url, params=params, timeout=timeout)
        logger.debug("Menu API response status {}", response.status_code)
        response.raise_for_status()
        payload = response.json()
        logger.info("Menu payload fetched successfully")
        return payload
    except requests.RequestException:
        logger.exception("Failed to fetch menu payload | url={} params={}", api_url, params)
        raise


def extract_menu_records(payload: Dict[str, Any], limit: int = 2) -> List[MenuApiRecord]:
    """
    Extract menu and restaurant identifiers from the API payload.

    The function is defensive about the payload shape and only keeps the first `limit` entries.
    """

    logger.debug("Extracting menu records from payload")
    records: List[MenuApiRecord] = []
    data = payload.get("data") or payload.get("results") or []

    for entry in data:
        menu_id = entry.get("menu_item_id") or entry.get("id")
        restaurant_id = entry.get("restaurant_id")

        if menu_id is None or restaurant_id is None:
            continue

        records.append(
            MenuApiRecord(
                menu_item_id=int(menu_id),
                restaurant_id=int(restaurant_id),
                name=str(entry.get("name") or entry.get("menu_item_name") or ""),
                description=str(entry.get("description") or ""),
                image_url=str(entry.get("image_url") or entry.get("image") or ""),
            )
        )

        if len(records) >= limit:
            break

    logger.info("Extracted {} menu records", len(records))
    return records


def fetch_restaurant_metadata(restaurant_ids: Sequence[int]) -> Dict[int, Dict[str, Any]]:
    """
    Retrieve restaurant names and slugs for the provided identifiers.
    """

    unique_ids = list(dict.fromkeys(restaurant_ids))
    if not unique_ids:
        return {}

    placeholders = ", ".join(["%s"] * len(unique_ids))
    query = f"SELECT id, name, slug FROM restaurants WHERE id IN ({placeholders})"

    logger.info("Fetching restaurant metadata for ids={}", unique_ids)
    try:
        with DatabaseConnection() as db:
            if not db.cursor:
                logger.warning("Database cursor unavailable; returning empty map")
                return {}
            db.cursor.execute(query, tuple(unique_ids))
            rows = db.cursor.fetchall()
            logger.info("Fetched {} restaurant rows", len(rows))
    except Exception:
        logger.exception("Restaurant metadata lookup failed | ids={}", unique_ids)
        raise

    return {int(row["id"]): row for row in rows}


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "restaurant"


def build_menu_items(
    api_records: Iterable[MenuApiRecord], restaurant_map: Dict[int, Dict[str, Any]]
) -> List[MenuItem]:
    """
    Combine menu records with restaurant metadata and normalize into MenuItem models.
    """

    logger.debug("Building MenuItem models from API records")
    menu_items: List[MenuItem] = []
    for record in api_records:
        restaurant = restaurant_map.get(record.restaurant_id)
        if not restaurant:
            logger.debug("Skipping menu_id={} due to missing restaurant metadata", record.menu_item_id)
            continue

        restaurant_name = restaurant.get("name") or ""
        restaurant_slug = restaurant.get("slug") or _slugify(restaurant_name)
        if not restaurant_name:
            continue

        menu_items.append(
            MenuItem(
                id=record.menu_item_id,
                name=record.name or f"{restaurant_name} special",
                description=record.description,
                restaurant_name=restaurant_name,
                restaurant_slug=restaurant_slug,
                image_url=record.image_url or DEFAULT_CARD_IMAGE,
            )
        )

        if len(menu_items) >= 2:
            break

    logger.info("Built {} menu items", len(menu_items))
    return menu_items


def build_card_payload(menu_items: Sequence[MenuItem]) -> Dict[str, Any]:
    """
    Format menu items into the Chatwoot-compatible card payload used in utils.product_card_processing.
    """

    logger.debug("Building card payload for {} menu items", len(menu_items))
    items: List[Dict[str, Any]] = []
    for menu_item in menu_items:
        description = html.unescape(re.sub(r"<[^>]+>", "", menu_item.description or ""))
        resolved_image = menu_item.image_url or DEFAULT_CARD_IMAGE
        items.append(
            {
                "media_url": resolved_image,
                "title": menu_item.restaurant_name,
                "description": description,
                "actions": [
                    {
                        "type": "link",
                        "text": "View product",
                        "url": f"https://woich.in/woicher/{menu_item.restaurant_slug}/menu-item/{menu_item.id}",
                    }
                ],
            }
        )

    payload = {
        "content": "card message",
        "message_type": "outgoing",
        "private": "False",
        "content_type": "cards",
        "content_attributes": {"items": items},
    }
    logger.info("Card payload ready with {} items", len(items))
    return payload


def get_featured_menu_cards(
    api_url: str,
    params: Dict[str, Any] | None = None,
    timeout: int = 10,
) -> Dict[str, Any]:
    """
    Orchestrate the full flow: API call → extraction → DB lookup → Chatwoot card payload.
    """

    logger.info("Starting featured menu card flow")
    try:
        payload = fetch_menu_payload(api_url, params=params, timeout=timeout)
        menu_records = extract_menu_records(payload)
        restaurant_ids = [record.restaurant_id for record in menu_records]
        logger.debug("Restaurant ids extracted: {}", restaurant_ids)
        restaurant_map = fetch_restaurant_metadata(restaurant_ids)
        menu_items = build_menu_items(menu_records, restaurant_map)
        card_payload = build_card_payload(menu_items)
        logger.info("Featured menu card flow completed")
        return card_payload
    except Exception:
        logger.exception("get_featured_menu_cards failed | url={} params={}", api_url, params)
        raise