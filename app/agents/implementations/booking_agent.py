from langgraph.graph import END
from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate
from langgraph.prebuilt import ToolNode
from app.core.prompt_loader import load_prompt
from app.memory.state import State
from app.integrations.llms.openai import get_openai_model
from app.tools.external.booking import get_booking_details, create_booking, modify_booking, suggest_room_types
from langchain_core.runnables import RunnableConfig


# Initialize model
model = get_openai_model(model_name="gpt-4.1-mini", temperature=0.3)


# Booking prompt template and model
booking_prompt = load_prompt("booking")
booking_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", booking_prompt),
        ("user", "{input}"),
    ]
)

booking_tools = [
    get_booking_details,
    modify_booking,
    suggest_room_types,
    # cancel_booking,
    create_booking,
    # get_room_availability,
]

booking_tool_node = ToolNode(tools=booking_tools, messages_key="booking_messages")
booking_model = booking_prompt | model.bind_tools(booking_tools)

# Clean message utility
def clean_message(message):
    if isinstance(message, AIMessage):
        return AIMessage(
            content=message.content, tool_calls=message.tool_calls, id=message.id
        )


# Booking node
def booking(state: State, config: RunnableConfig):
    response = booking_model.invoke(state["booking_messages"][-15:], config=config)
    cleaned_response = clean_message(message=response)

    return {
        **state,
        "conversation_history": [cleaned_response],
        "booking_messages": [cleaned_response],
    }


# Booking router
def booking_router(state: State):
    last_message = state["booking_messages"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
            return "booking_tool_node"

    return END
