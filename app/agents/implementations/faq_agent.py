from langgraph.graph import END
from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate
from langgraph.prebuilt import ToolNode
from app.core.prompt_loader import load_prompt
from app.memory.state import State
from app.integrations.llms.openai import get_openai_model
from app.tools.faq import get_faq_answers


# Initialize model
model = get_openai_model(model_name="gpt-4.1-mini", temperature=0.1)


# FAQ prompt template and model
faq_prompt = load_prompt("faq")
faq_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", faq_prompt),
        ("user", "{input}"),
    ]
)

faq_tools = [
    get_faq_answers,
]

faq_tool_node = ToolNode(tools=faq_tools, messages_key="faq_messages")
faq_model = faq_prompt | model.bind_tools(faq_tools)

# Clean message utility
def clean_message(message):
    if isinstance(message, AIMessage):
        return AIMessage(
            content=message.content, tool_calls=message.tool_calls, id=message.id
        )


# FAQ node
def faq(state: State):
    response = faq_model.invoke(state["faq_messages"][-7:])
    cleaned_response = clean_message(message=response)

    return {
        **state,
        "conversation_history": [cleaned_response],
        "faq_messages": [cleaned_response],
    }


# FAQ router
def faq_router(state: State):
    last_message = state["faq_messages"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
            return "faq_tool_node"

    return END
