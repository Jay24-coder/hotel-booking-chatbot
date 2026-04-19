from langgraph.graph import END
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langgraph.prebuilt import ToolNode
from app.core.prompt_loader import load_prompt
from app.memory.state import State
from app.integrations.llms.openai import get_openai_model
from app.tools.external.attractions import get_local_attractions
from langchain_core.runnables import RunnableConfig
from typing import Dict, Any
from loguru import logger


# Initialize model
model = get_openai_model(model_name="gpt-4.1-mini", temperature=0.3)


# Local attraction prompt template and model
local_attraction_prompt = load_prompt("local_attraction")
local_attraction_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", local_attraction_prompt),
        ("user", "{input}"),
    ]
)

local_attraction_tools = [
    get_local_attractions,
]

local_attraction_tool_node = ToolNode(tools=local_attraction_tools, messages_key="local_attraction_messages")
local_attraction_model = local_attraction_prompt | model.bind_tools(local_attraction_tools)

# Clean message utility
def clean_message(message):
    if isinstance(message, AIMessage):
        return AIMessage(
            content=message.content, tool_calls=message.tool_calls, id=message.id
        )


# Helper function to check if persona has children
def _has_children_in_persona(config: RunnableConfig) -> bool:
    """Check if the user persona has children."""
    try:
        user_profile = config.get("configurable", {}).get("user_profile", {})
        if isinstance(user_profile, dict):
            num_children = user_profile.get("num_children", 0)
            return num_children > 0
        return False
    except Exception as e:
        logger.warning("Failed to check persona for children | error={}", str(e))
        return False


# Local attraction node
def local_attraction(state: State, config: RunnableConfig):
    # Check if user has children in persona
    has_children = _has_children_in_persona(config)
    
    # If children detected, add context about both kid-friendly and adult-friendly attractions
    messages = list(state["local_attraction_messages"])
    if has_children and messages:
        last_message = messages[-1]
        if isinstance(last_message, HumanMessage):
            # Add context about children to help the model suggest both kid-friendly and adult-friendly attractions
            enhanced_content = f"{last_message.content}\n\nNote: The guest is traveling with children. Please suggest both kid-friendly attractions that would be exciting for kids (prioritize these first), as well as some adult-friendly options for the parents (fine dining, art galleries, jazz clubs, upscale entertainment)."
            messages[-1] = HumanMessage(content=enhanced_content)
            logger.info("Detected children in persona, enhancing message for both kid-friendly and adult-friendly suggestions")
    
    response = local_attraction_model.invoke(messages, config=config)
    cleaned_response = clean_message(message=response)

    return {
        **state,
        "conversation_history": [cleaned_response],
        "local_attraction_messages": [cleaned_response],
    }


# Local attraction router
def local_attraction_router(state: State):
    last_message = state["local_attraction_messages"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
            return "local_attraction_tool_node"

    return END
