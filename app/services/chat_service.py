"""
Chat service for handling chat orchestration and message processing.
Extracted from main.py to separate business logic from API layer.
"""
import json
import os
import asyncio
from loguru import logger

from app.integrations.external_apis.chatwoot import Chatwoot
from app.services.agent_service import AgentService
from app.monitoring.tracing import get_langfuse_handler


class ChatService:
    """Service for handling chat orchestration and message processing."""

    def __init__(self, chatwoot: Chatwoot = None, agent_service: AgentService = None):
        """
        Initialize ChatService.

        Args:
            chatwoot: Chatwoot client instance. If None, creates a new instance.
            agent_service: AgentService instance. If None, creates a new instance.
        """
        self.chatwoot = chatwoot or Chatwoot()
        self.agent_service = agent_service or AgentService()
        self.langfuse_handler = get_langfuse_handler()

    async def process_webhook_payload(self, payload: dict) -> dict:
        """
        Process a Chatwoot webhook payload and handle the message.

        Args:
            payload: The parsed JSON payload from Chatwoot webhook.

        Returns:
            dict: Response status and message.
        """
        try:
            event_name = payload.get("event")
            if event_name == "webwidget_triggered":
                logger.info(
                    "Ignoring Chatwoot event 'webwidget_triggered' because it carries no message payload"
                )
                return {
                    "status": "ignored",
                    "message": "Widget triggered event carries no chat message",
                }

            # Extract message metadata
            message_type = payload.get("message_type")
            conversation_status = (payload.get("conversation") or {}).get("status")
            email_id = (payload.get("sender") or {}).get("email")

            if not all([message_type, conversation_status]):
                raise KeyError("Missing required message fields")

            logger.info(
                "Webhook meta extracted | message_type={} status={} email={}",
                message_type,
                conversation_status,
                email_id,
            )

            # Only process incoming messages from end-users with pending status
            if message_type != "incoming" or conversation_status != "pending":
                logger.info(
                    "Skipping webhook | message_type={} email_present={} status={}",
                    message_type,
                    bool(email_id),
                    conversation_status,
                )
                return {"status": "ignored", "message": "Not an incoming user message"}

            # Extract conversation details
            account_id = (payload.get("account") or {}).get("id")
            message_content = payload.get("content")
            conversation_id = (payload.get("conversation") or {}).get("id")

            logger.info(
                "Conversation payload | account_id={} conversation_id={}",
                account_id,
                conversation_id,
            )

            # Ensure we only process actual message content
            if not message_content:
                logger.info("No message content found, skipping processing.")
                return {"status": "ignored", "message": "No message content"}

            # Check environment flag to determine response type
            use_gifting = os.getenv("USE_GIFTING_RESPONSE", "false").lower() == "true"

            if use_gifting:
                return await self._handle_gifting_flow(
                    message_content=message_content,
                    conversation_id=conversation_id,
                    account_id=account_id,
                    email_id=email_id,
                )
            else:
                return await self._handle_simple_response(conversation_id)

        except KeyError as exc:
            logger.exception("Payload parsing failed", exc_info=exc)
            return {"status": "error", "message": "Malformed payload"}, 400
        except Exception as exc:
            logger.exception("Error processing webhook payload", exc_info=exc)
            return {"status": "error", "message": str(exc)}, 500

    async def _handle_gifting_flow(
        self,
        message_content: str,
        conversation_id: int,
        account_id: int,
        email_id: str,
    ) -> dict:
        """
        Handle the gifting flow: invoke agent, process cards, send responses.

        Args:
            message_content: The user's message content.
            conversation_id: Chatwoot conversation ID.
            account_id: Chatwoot account ID.
            email_id: User's email address.

        Returns:
            dict: Response status and message.
        """
        try:
            logger.info("Gifting flow enabled for conversation {}", conversation_id)

            config = {
                "configurable": {
                    "thread_id": str(conversation_id),
                    "email": email_id,
                },
                "callbacks": [self.langfuse_handler],
            }
            logger.debug("Invoking gifting state machine with config={}", config)

            logger.info("Invoking new message with message_content: {}", message_content)
            response = self.agent_service.invoke_message(
                message=message_content,
                config=config,
                account_id=account_id,
            )

            logger.info(
                "State machine response | convo_history_len={} cards={}",
                len(response.get("conversation_history") or []),
                len(response.get("product_card_response") or []),
            )

            # Send product cards if available
            raw_cards = response.get("product_card_response") or []
            if isinstance(raw_cards, str):
                if raw_cards == "RESET":
                    logger.info("Product card response reset flag detected; skipping card send")
                else:
                    logger.warning(
                        "Unexpected product_card_response type {} with value {}; skipping cards",
                        type(raw_cards).__name__,
                        raw_cards,
                    )
                raw_cards = []

            if raw_cards:
                logger.info("Sending product cards to conversation {}", conversation_id)
                for card in raw_cards:
                    self.chatwoot.send_card_message(
                        conversation_id=conversation_id, card_data=card
                    )
                    await asyncio.sleep(1)

                more_products_url = response.get("more_products_url", "")
                if more_products_url:
                    self.chatwoot.send_text_message(
                        message="Take a look at these additional items we think you'll enjoy:\n\n"
                        + more_products_url,
                        conversation_id=conversation_id,
                    )
                logger.info("Cards displayed successfully")

            # Send text response if no cards were sent
            if not raw_cards:
                conversation_history = response.get("conversation_history", [])
                if conversation_history:
                    response_content = conversation_history[-1].content
                    # logger.info("Response content: {}", response_content)
                    self.chatwoot.send_text_message(
                        message=response_content, conversation_id=conversation_id
                    )
                    logger.info("Gifting response sent for conversation {}", conversation_id)

            return {"status": "success"}

        except Exception as exc:
            logger.exception("Gifting flow failed", exc_info=exc)
            return {"status": "error", "message": str(exc)}, 500

    async def _handle_simple_response(self, conversation_id: int) -> dict:
        """
        Handle simple response flow (default behavior).

        Args:
            conversation_id: Chatwoot conversation ID.

        Returns:
            dict: Response status and message.
        """
        response_content = "Hello, How can I help you?"
        try:
            self.chatwoot.send_text_message(
                message=response_content, conversation_id=conversation_id
            )
        except Exception as exc:
            logger.exception("send_text_message failed", exc_info=exc)
        return {"status": "success"}

