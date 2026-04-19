from dotenv import load_dotenv
from app.schemas.chat import Card
import requests
import json
import os
from loguru import logger

load_dotenv()


class Chatwoot:
    def __init__(self):
        self.base_url = os.getenv("CHATWOOT_API_BASE_URL")
        self.api_access_token = os.getenv("CHATWOOT_ACCESS_TOKEN")
        self.account_id = os.getenv("ACCOUNT_ID")

    def send_text_message(self, message: str, conversation_id: int) -> requests.Response:
        """Send a text message to a specific conversation in Chatwoot."""
        try:
            url = self.__get_url(conversation_id)
            messageData = {
                "content": message
            }
            return self.__make_chatwoot_request(url, messageData)
        except Exception as exc:
            logger.exception(
                "send_text_message failed | conversation_id={} message_preview={}",
                conversation_id,
                (message or "")[:50],
            )
            raise

    def send_card_message(self, conversation_id: int, card_data: Card):
        """
        Send a card message to a specific conversation in Chatwoot.
        This method expects a Card object as input.
        The Card object should contain the necessary attributes for the card message.
        """
        try:
            url = self.__get_url(conversation_id)
            card_dict = card_data.model_dump(exclude_none=True, by_alias=True)
            logger.debug("Sending card payload to Chatwoot | conversation_id={}", conversation_id)
            return self.__make_chatwoot_request(url, card_dict)
        except Exception:
            logger.exception("send_card_message failed | conversation_id={}", conversation_id)
            raise

    def __get_url(self, conversation_id: int) -> str:
        """
        Get the URL for the Chatwoot API. 
        Always use this method to construct URLs.
        """
        return f"{self.base_url}/{self.account_id}/conversations/{conversation_id}/messages"

    def __make_chatwoot_request(self, url: str, data: dict) -> requests.Response:
        """Make a request to the Chatwoot API."""

        try:
            payload = json.dumps(data)
            headers = {
                'api_access_token': self.api_access_token,
                'Content-Type': 'application/json'
            }

            return requests.request("POST", url, headers=headers, data=payload, timeout=15)
        except requests.RequestException:
            logger.exception("Chatwoot HTTP request failed | url={}", url)
            raise

    def transfer_customer_executive(self, account_id: int, conversation_id: int) -> requests.Response:
        """
        Transfer a conversation to an executive (assignee).

        Args:
            account_id: Chatwoot account ID.
            conversation_id: Chatwoot conversation ID.

        Returns:
            requests.Response: Response from Chatwoot API.
        """
        try:
            url = f"{self.base_url}/{account_id}/conversations/{conversation_id}/assignments"
            payload = {"assignee_id": 2, "team_id": 2}
            headers = {
                "api_access_token": self.api_access_token,
                "Content-Type": "application/json",
            }
            response = requests.request("POST", url, json=payload, headers=headers, timeout=15)
            response.raise_for_status()
            return response
        except requests.RequestException:
            logger.exception(
                "transfer_customer_executive failed | account_id={} conversation_id={}",
                account_id,
                conversation_id,
            )
            raise

    def toggle_conversation_status(self, account_id: int, conversation_id: int, status: str = "open") -> requests.Response:
        """
        Toggle conversation status in Chatwoot.

        Args:
            account_id: Chatwoot account ID.
            conversation_id: Chatwoot conversation ID.
            status: Status to set (default: "open").

        Returns:
            requests.Response: Response from Chatwoot API.
        """
        payload = {"status": status}
        headers = {
            "Content-Type": "application/json",
            "api_access_token": self.api_access_token,
        }
        url = f"{self.base_url}/{account_id}/conversations/{conversation_id}/toggle_status"
        try:
            response = requests.request("POST", url, headers=headers, json=payload, timeout=15)
            response.raise_for_status()
            return response
        except requests.RequestException:
            logger.exception(
                "conversation_status toggle failed | account_id={} conversation_id={}",
                account_id,
                conversation_id,
            )
            raise

