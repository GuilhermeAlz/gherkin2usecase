"""
State definitions for the Gherkin to SysML pipeline.

This module defines the TypedDict structures used throughout the LangGraph pipeline
to maintain state and represent the SysML Use Case model.
"""

from typing import TypedDict, List, Dict, Optional


class Actor(TypedDict):
    """Represents an actor in the SysML Use Case model."""
    name: str
    description: Optional[str]


class UseCase(TypedDict):
    """Represents a use case in the SysML Use Case model."""
    name: str
    actors: List[str]  # List of actor names involved
    steps: List[str]   # The Gherkin steps describing the interaction


class SysMLModel(TypedDict):
    """The complete SysML Use Case model."""
    system_name: str
    actors: List[Actor]
    use_cases: List[UseCase]


class GraphState(TypedDict):
    """
    The main state object for the LangGraph pipeline.
    
    This state is passed between all nodes and accumulates the results
    of the pipeline execution.
    """
    gherkin_content: str
    parsed_gherkin_ast: Optional[Dict]  # AST from the Gherkin parser
    sysml_model: SysMLModel
    error_message: Optional[str]
