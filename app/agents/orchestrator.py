from app.agents.graphs.main_graph import get_graph
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv
from loguru import logger
import os


load_dotenv()

DB_URI = os.getenv("POSTGRES_DB_URI")


def check_new_old_convo(config):
    logger.info("Checking conversation history for config={}", config)
    with PostgresSaver.from_conn_string(DB_URI) as checkpointer:
        checkpointer.setup()
        workflow = get_graph()
        logger.debug("Graph compiled for history lookup")

        main_app = workflow.compile(checkpointer=checkpointer)
        states = list(main_app.get_state_history(config))
        logger.info("Retrieved {} historical states", len(states))
        return states


def invoke_message(message, config, account_id):
    logger.info(
        "Invoking new message | thread_id={} account_id={}",
        config["configurable"]["thread_id"],
        account_id,
    )
    with PostgresSaver.from_conn_string(DB_URI) as checkpointer:
        checkpointer.setup()
        workflow = get_graph()
        logger.debug("Graph compiled for new message invocation")

        main_app = workflow.compile(checkpointer=checkpointer)
        states = check_new_old_convo(config)
        if states == []:
            logger.info("No previous state found, bootstrapping conversation")
            response = main_app.invoke(
                {
                    "conversation_history": [HumanMessage(content=message)],
                    "account_id": account_id,
                    "conversation_id": int(config["configurable"]["thread_id"]),
                    "product_card_response": "RESET",
                    "more_products_url": "",
                },
                config=config,
            )
        else:
            logger.info("Existing conversation state found, continuing flow")
            response = main_app.invoke(
                {
                    "conversation_history": [HumanMessage(content=message)],
                    "conversation_id": int(config["configurable"]["thread_id"]),
                    "product_card_response": "RESET",
                    "more_products_url": "",
                },
                config=config,
            )

    logger.info("State machine invocation completed")
    return response
