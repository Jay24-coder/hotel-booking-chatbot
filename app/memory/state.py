from typing import List, Dict, Any, TypedDict, Annotated, Sequence
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage

class State(TypedDict):
    conversation_history: Annotated[Sequence[AnyMessage], add_messages]
    initial_query: str
    booking_messages: Annotated[Sequence[AnyMessage], add_messages]
    faq_messages: Annotated[Sequence[AnyMessage], add_messages]
    cab_messages: Annotated[Sequence[AnyMessage], add_messages]
    local_attraction_messages: Annotated[Sequence[AnyMessage], add_messages]
    account_id: int
    conversation_id: int
    product_card_response: List[Dict[str, Any]]
    more_products_url: str
