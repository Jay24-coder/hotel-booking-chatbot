"""
Agent service wrapper for agent orchestration.
Provides a service layer abstraction over the agent orchestrator.
"""
from loguru import logger
from app.agents.orchestrator import invoke_message


class AgentService:
    """Service wrapper for agent orchestration."""

    def invoke_message(self, message: str, config: dict, account_id: int) -> dict:
        """
        Invoke the agent orchestrator with a new message.

        Args:
            message: The user's message content.
            config: Configuration dict with thread_id and callbacks.
            account_id: Chatwoot account ID.

        Returns:
            dict: Response from the agent orchestrator containing conversation_history,
                  product_card_response, and other state information.
        """
        logger.debug("AgentService invoking message | account_id={}", account_id)
        return invoke_message(
            message=message,
            config=config,
            account_id=account_id,
        )

