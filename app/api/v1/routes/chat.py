"""
Chat routes for handling chat-related endpoints.
"""
from fastapi import APIRouter, Request, Depends
from loguru import logger
import json

from app.api.deps import get_chat_service
from app.services.chat_service import ChatService

router = APIRouter()


@router.post("/webhook")
async def chatwoot_webhook(
    request: Request,
    chat_service: ChatService = Depends(get_chat_service),
):
    """
    Endpoint to receive Chatwoot webhook callbacks.

    Chatwoot sends a POST request with a JSON payload whenever
    events such as message creation occur. This endpoint delegates
    the business logic to ChatService.
    """
    try:
        logger.info("Received Chatwoot webhook request")
        body = await request.body()
        logger.debug("Raw webhook body: {}", body.decode("utf-8", errors="ignore"))
        try:
            payload = json.loads(body)
            logger.info("Parsed webhook payload successfully")
        except Exception as exc:
            logger.exception("Invalid JSON payload")
            return {"status": "error", "message": "Invalid JSON payload"}, 400

        # Delegate to chat service for processing
        return await chat_service.process_webhook_payload(payload)

    except json.JSONDecodeError:
        logger.exception("Received non-JSON payload or invalid JSON.")
        return {"status": "error", "message": "Invalid JSON payload"}, 400

    except Exception as e:
        logger.exception("Unhandled error in chatwoot_webhook")
        return {"status": "error", "message": str(e)}, 500
