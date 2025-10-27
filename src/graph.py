"""
Graph construction and control flow for the Gherkin to Use Case Diagram pipeline.

This module assembles all nodes into a LangGraph StateGraph with
conditional routing and sequential edges.
"""

from typing import Literal
from langgraph.graph import StateGraph, END

from src.state import GraphState
from src.nodes import (
    parse_gherkin,
    identify_system,
    extract_actors,
    extract_use_cases,
    extract_associations,
    extract_relationships,
    detail_interactions
)


def decide_after_parsing(state: GraphState) -> Literal["identify_system", "end"]:
    """
    Conditional routing function after parsing.
    
    Checks if an error occurred during parsing:
    - If error exists, route to END
    - If no error, route to identify_system
    
    Args:
        state: The current graph state
        
    Returns:
        The name of the next node to execute or "end"
    """
    error_message = state.get("error_message")
    
    if error_message is not None:
        print(f"⚠️  Parsing error detected. Ending pipeline.")
        return "end"
    else:
        return "identify_system"


def decide_after_relationships(state: GraphState) -> Literal["detail_interactions", "end"]:
    """
    Conditional routing function after extracting relationships.
    
    Determines if detail_interactions node is needed based on whether
    additional interaction details are required. For now, it's optional
    and we skip it by default unless specifically needed.
    
    Args:
        state: The current graph state
        
    Returns:
        The name of the next node to execute or "end"
    """
    # For now, skip detail_interactions as it's optional
    # In the future, this can be enhanced with logic to determine
    # if additional details are needed
    return "end"


def create_graph() -> StateGraph:
    """
    Create and compile the LangGraph pipeline.
    
    The graph consists of:
    1. Entry point: parse_gherkin
    2. Conditional routing after parsing
    3. Sequential nodes: identify_system -> extract_actors -> extract_use_cases -> 
       extract_associations -> extract_relationships
    4. Conditional routing after relationships (to detail_interactions or END)
    5. Optional: detail_interactions node
    
    Returns:
        Compiled StateGraph ready for execution
    """
    # Initialize the graph with our state schema
    workflow = StateGraph(GraphState)
    
    # Add all nodes to the graph
    workflow.add_node("parse_gherkin", parse_gherkin)
    workflow.add_node("identify_system", identify_system)
    workflow.add_node("extract_actors", extract_actors)
    workflow.add_node("extract_use_cases", extract_use_cases)
    workflow.add_node("extract_associations", extract_associations)
    workflow.add_node("extract_relationships", extract_relationships)
    workflow.add_node("detail_interactions", detail_interactions)
    
    # Set the entry point
    workflow.set_entry_point("parse_gherkin")
    
    # Add conditional routing after parsing
    workflow.add_conditional_edges(
        "parse_gherkin",
        decide_after_parsing,
        {
            "identify_system": "identify_system",
            "end": END
        }
    )
    
    # Add sequential edges for the main workflow
    workflow.add_edge("identify_system", "extract_actors")
    workflow.add_edge("extract_actors", "extract_use_cases")
    workflow.add_edge("extract_use_cases", "extract_associations")
    workflow.add_edge("extract_associations", "extract_relationships")
    
    # Add conditional routing after relationships
    workflow.add_conditional_edges(
        "extract_relationships",
        decide_after_relationships,
        {
            "detail_interactions": "detail_interactions",
            "end": END
        }
    )
    
    # Connect detail_interactions to END
    workflow.add_edge("detail_interactions", END)
    
    # Compile the graph
    return workflow.compile()


# Create the compiled graph (exported for use in main.py)
graph = create_graph()
