from langgraph.graph import END
from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate
from langgraph.prebuilt import ToolNode
from app.core.prompt_loader import load_prompt
from app.memory.state import State
from app.integrations.llms.openai import get_openai_model
from app.tools.external.cab import get_cab_quote
from app.tools.external.booking import get_booking_details
from langchain_core.runnables import RunnableConfig


# Initialize model
model = get_openai_model(model_name="gpt-4.1-mini", temperature=0.3)


# Cab prompt template and model
cab_prompt = load_prompt("cab")
cab_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", cab_prompt),
        ("user", "{input}"),
    ]
)

cab_tools = [
    get_cab_quote,
    get_booking_details,
]

cab_tool_node = ToolNode(tools=cab_tools, messages_key="cab_messages")
cab_model = cab_prompt | model.bind_tools(cab_tools)

# Clean message utility
def clean_message(message):
    if isinstance(message, AIMessage):
        return AIMessage(
            content=message.content, tool_calls=message.tool_calls, id=message.id
        )


# Cab node
def cab(state: State, config: RunnableConfig):
    response = cab_model.invoke(state["cab_messages"], config=config)
    cleaned_response = clean_message(message=response)

    return {
        **state,
        "conversation_history": [cleaned_response],
        "cab_messages": [cleaned_response],
    }


# Cab router
def cab_router(state: State):
    last_message = state["cab_messages"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "cab_tool_node"

    return END
