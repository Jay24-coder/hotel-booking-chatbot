from langgraph.graph import StateGraph, START, END
from app.memory.state import State
from app.agents.implementations.supervisor_agent import (
    supervisor,
    supervisor_router,
)
from app.agents.implementations.faq_agent import (
    faq, 
    faq_router, 
    faq_tool_node,
)
from app.agents.implementations.booking_agent import (
    booking, 
    booking_router, 
    booking_tool_node,
)
from app.agents.implementations.cab_agent import (
    cab,
    cab_router,
    cab_tool_node,
)
from app.agents.implementations.local_attraction_agent import (
    local_attraction,
    local_attraction_router,
    local_attraction_tool_node,
)


def get_graph():
    workflow = StateGraph(State)
    
    workflow.add_node("supervisor", supervisor)
    workflow.add_node("faq_agent", faq)
    workflow.add_node("faq_tool_node", faq_tool_node)
    workflow.add_node("booking_agent", booking)
    workflow.add_node("booking_tool_node", booking_tool_node)
    workflow.add_node("cab_agent", cab)
    workflow.add_node("cab_tool_node", cab_tool_node)
    workflow.add_node("local_attraction_agent", local_attraction)
    workflow.add_node("local_attraction_tool_node", local_attraction_tool_node)
    
    workflow.add_edge(START, "supervisor")
    workflow.add_conditional_edges("supervisor", supervisor_router, ["faq_agent", "booking_agent", "cab_agent", "local_attraction_agent", END])    
    
    workflow.add_conditional_edges("faq_agent", faq_router, ["faq_tool_node", END])
    workflow.add_edge("faq_tool_node", "faq_agent")
    workflow.add_edge("faq_agent", END)
    
    workflow.add_conditional_edges("booking_agent", booking_router, ["booking_tool_node", END])
    workflow.add_edge("booking_tool_node", "booking_agent")
    workflow.add_edge("booking_agent", END)
    
    workflow.add_conditional_edges("cab_agent", cab_router, ["cab_tool_node", END])
    workflow.add_edge("cab_tool_node", "cab_agent")
    workflow.add_edge("cab_agent", END)
    
    workflow.add_conditional_edges("local_attraction_agent", local_attraction_router, ["local_attraction_tool_node", END])
    workflow.add_edge("local_attraction_tool_node", "local_attraction_agent")
    workflow.add_edge("local_attraction_agent", END)
    
    return workflow
