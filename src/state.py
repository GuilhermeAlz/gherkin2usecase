"""
State definitions for the Gherkin to SysML pipeline.

This module defines the TypedDict structures used throughout the LangGraph pipeline
to maintain state and represent the Use Case Diagram model.
"""

from typing import TypedDict, List, Dict, Optional, Any


class System(TypedDict):
    """Represents the system (subject) in the Use Case Diagram."""
    name: str
    description: str


class Actor(TypedDict):
    """Represents an actor in the Use Case Diagram."""
    id: str
    name: str
    type: str  # "primary" or "secondary"


class UseCase(TypedDict):
    """Represents a use case in the Use Case Diagram."""
    id: str
    name: str


class Association(TypedDict):
    """Represents an association between an actor and a use case."""
    actor: str  # actor id
    useCase: str  # use case id


class Relationship(TypedDict):
    """Represents a relationship between use cases."""
    type: str  # "include" or "extend"
    source: str  # use case id
    target: str  # use case id
    condition: Optional[str]  # optional condition for extend relationships


class UseCaseDiagramModel(TypedDict):
    """The complete Use Case Diagram model."""
    system: Optional[System]
    actors: List[Actor]
    useCases: List[UseCase]
    associations: List[Association]
    relationships: List[Relationship]


class GraphState(TypedDict):
    """
    The main state object for the LangGraph pipeline.
    
    This state is passed between all nodes and accumulates the results
    of the pipeline execution.
    """
    gherkin_content: str
    parsed_gherkin_ast: Optional[Dict]  # AST from the Gherkin parser
    feature_object: Optional[Dict[str, Any]]  # Simplified feature object without tables
    use_case_model: UseCaseDiagramModel
    error_message: Optional[str]
