from langgraph.graph import END
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from app.core.prompt_loader import load_prompt
from app.memory.state import State
from app.schemas.agents import FAQAgent, BookingAgent, CabAgent, LocalAttractionAgent
from app.integrations.llms.openai import get_openai_model
from loguru import logger


# Initialize model
model = get_openai_model(model_name="gpt-4.1-mini", temperature=0.1)


# Supervisor prompt template and model
supervisor_prompt = load_prompt("supervisor")
supervisor_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", supervisor_prompt),
        ("user", "{input}"),
    ]
)

supervisor_model = supervisor_prompt | model.bind_tools([FAQAgent] + [BookingAgent] + [CabAgent] + [LocalAttractionAgent])


# Clean message utility
def clean_message(message):
    if isinstance(message, AIMessage):
        return AIMessage(
            content=message.content, tool_calls=message.tool_calls, id=message.id
        )


# Supervisor node
def supervisor(state: State):
    state["initial_query"] = state["conversation_history"][-1].content
    # user_refined_message = summarize_userquestion_conversation(
    #     conversation_history=state["conversation_history"][-11:-1],
    #     user_query=state["conversation_history"][-1].content,
    #     prompt_template=summarization_prompt,
    # )
    initial_query = state.get("initial_query", "")
    logger.info("initial_query: {}", initial_query)
    response = supervisor_model.invoke(state["conversation_history"][-15:])
    cleaned_response = clean_message(message=response)
    print("\n")
    # logger.info("Supervisor response: {}", response)
    state["conversation_history"].append(cleaned_response)
    if isinstance(cleaned_response, AIMessage) and cleaned_response.tool_calls:
        if cleaned_response.tool_calls[0]["name"] == "FAQAgent":
            logger.info("routing to faq")
            return {
                **state,
                "faq_messages": [
                    HumanMessage(content=state["initial_query"])
                ],
            }

        elif cleaned_response.tool_calls[0]["name"] == "BookingAgent":
            logger.info("routing to booking")
            return {
                **state,
                "booking_messages": [HumanMessage(content=state["initial_query"])],
            }

        elif cleaned_response.tool_calls[0]["name"] == "CabAgent":
            logger.info("routing to cab")
            return {
                **state,
                "cab_messages": [HumanMessage(content=state["initial_query"])],
            }

        elif cleaned_response.tool_calls[0]["name"] == "LocalAttractionAgent":
            logger.info("routing to local_attraction")
            return {
                **state,
                "local_attraction_messages": [HumanMessage(content=state["initial_query"])],
            }

    return state


# Supervisor router
def supervisor_router(state: State):
    last_message = state["conversation_history"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        if last_message.tool_calls[0]["name"] == "FAQAgent":
            return "faq_agent"
        elif last_message.tool_calls[0]["name"] == "BookingAgent":
            return "booking_agent"
        elif last_message.tool_calls[0]["name"] == "CabAgent":
            return "cab_agent"
        elif last_message.tool_calls[0]["name"] == "LocalAttractionAgent":
            return "local_attraction_agent"
    return END