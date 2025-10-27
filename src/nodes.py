"""
Node implementations for the Gherkin to Use Case Diagram pipeline.

This module contains all the individual nodes (agents) that make up
the LangGraph pipeline.
"""

import json
from typing import Dict, Any
from gherkin.parser import Parser
from gherkin.errors import CompositeParserException
from src.ford_llm import FordLLM
from src.state import GraphState
from dotenv import load_dotenv
import os

load_dotenv()

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

# Initialize the LLM (will be used by multiple nodes)
client = FordLLM.get_client(CLIENT_ID, CLIENT_SECRET)


def parse_gherkin(state: GraphState) -> Dict[str, Any]:
    """
    Node 1: Parse the raw Gherkin text into a structured AST and create feature object.
    
    Uses the gherkin-official Python library to parse the Gherkin content,
    then creates a simplified feature object without tables for subsequent nodes.
    This is a deterministic parsing task, not an LLM task.
    
    Args:
        state: The current graph state containing gherkin_content
        
    Returns:
        Dictionary with updated parsed_gherkin_ast, feature_object, and error_message fields
    """
    print("🔍 Parsing Gherkin content...")
    
    gherkin_content = state.get("gherkin_content", "")
    
    if not gherkin_content:
        return {
            "parsed_gherkin_ast": None,
            "feature_object": None,
            "error_message": "No Gherkin content provided"
        }
    
    try:
        parser = Parser()
        parsed_ast = parser.parse(gherkin_content)
        
        # Create simplified feature object without tables
        feature_object = _create_feature_object(parsed_ast)
        
        print("✅ Gherkin parsing successful")
        return {
            "parsed_gherkin_ast": parsed_ast,
            "feature_object": feature_object,
            "error_message": None
        }
    except CompositeParserException as e:
        error_msg = f"Gherkin parsing failed: {str(e)}"
        print(f"❌ {error_msg}")
        return {
            "parsed_gherkin_ast": None,
            "feature_object": None,
            "error_message": error_msg
        }
    except Exception as e:
        error_msg = f"Unexpected error during parsing: {str(e)}"
        print(f"❌ {error_msg}")
        return {
            "parsed_gherkin_ast": None,
            "feature_object": None,
            "error_message": error_msg
        }


def _create_feature_object(parsed_ast: Dict) -> Dict[str, Any]:
    """
    Create a simplified feature object without tables.
    
    Args:
        parsed_ast: The parsed Gherkin AST
        
    Returns:
        Simplified feature object
    """
    feature = parsed_ast.get("feature", {})
    
    # Extract basic feature information
    feature_obj = {
        "name": feature.get("name", ""),
        "description": feature.get("description", ""),
        "language": feature.get("language", "en"),
        "keyword": feature.get("keyword", "Feature"),
        "tags": [tag.get("name", "") for tag in feature.get("tags", [])],
        "scenarios": []
    }
    
    # Extract scenarios and their steps (without tables)
    for child in feature.get("children", []):
        scenario = child.get("scenario") or child.get("background")
        if scenario:
            scenario_obj = {
                "name": scenario.get("name", ""),
                "keyword": scenario.get("keyword", "Scenario"),
                "tags": [tag.get("name", "") for tag in scenario.get("tags", [])],
                "steps": []
            }
            
            # Extract steps without data tables
            for step in scenario.get("steps", []):
                step_obj = {
                    "keyword": step.get("keyword", "").strip(),
                    "text": step.get("text", "").strip()
                }
                scenario_obj["steps"].append(step_obj)
            
            feature_obj["scenarios"].append(scenario_obj)
    
    return feature_obj


def _format_feature_for_prompt(feature_object: Dict[str, Any]) -> str:
    """
    Format the feature object as text for LLM prompts.
    
    Args:
        feature_object: The simplified feature object
        
    Returns:
        Formatted feature text
    """
    lines = []
    
    # Add tags
    if feature_object.get("tags"):
        lines.append(" ".join(feature_object["tags"]))
    
    # Add feature header
    lines.append(f"{feature_object['keyword']}: {feature_object['name']}")
    
    # Add description
    if feature_object.get("description"):
        lines.append(feature_object["description"])
    
    # Add scenarios
    for scenario in feature_object.get("scenarios", []):
        lines.append("")  # blank line
        
        # Add scenario tags
        if scenario.get("tags"):
            lines.append("  " + " ".join(scenario["tags"]))
        
        # Add scenario header
        lines.append(f"  {scenario['keyword']}: {scenario['name']}")
        
        # Add steps
        for step in scenario.get("steps", []):
            lines.append(f"    {step['keyword']} {step['text']}")
    
    return "\n".join(lines)


def identify_system(state: GraphState) -> Dict[str, Any]:
    """
    Node 2: Identify the system (subject) from the feature file.
    
    Uses an LLM with the SYSTEM prompt to extract the system name and description
    from the entire feature file object.
    
    Args:
        state: The current graph state containing feature_object
        
    Returns:
        Dictionary with updated use_case_model (system populated)
    """
    print("🏗️  Identifying system...")
    
    feature_object = state.get("feature_object")
    
    if not feature_object:
        print("❌ No feature object available")
        return {}
    
    # Format the feature for the prompt
    feature_text = _format_feature_for_prompt(feature_object)
    
    # SYSTEM prompt
    prompt = f"""Context:
You are analyzing a `.feature` file written in Gherkin syntax. The goal is to extract structural information for a Use Case Diagram representing interactions between external actors and the system. The file may include Feature title, description, Background, Scenarios, Scenario Outlines, steps, tags, and Examples.

Role:
Act as a software modeling assistant experienced in transforming Gherkin specifications into UML Use Case Diagrams.

Action:
From the provided `.feature` file, infer only the system (subject) name relevant to a UML Use Case Diagram and output it as JSON with exactly two fields: "name" and "description". Do not extract actors, use cases, or relations.

Format:
Output only a valid JSON with exactly these two properties and no additional fields or comments:
{{
  "name": "string",
  "description": "string"
}}

Target/Tone:
Audience: software engineers and modelers integrating LLM outputs into modeling workflows.  
Tone: concise, technical, and precise.

Examples:
{{
  "name": "Online Shopping System",
  "description": "Use case diagram for online shopping system"
}}

Delimiters:
- Output must be strictly JSON with no comments or explanations.
- Use inference when needed, keeping the diagram coherent.
- Accept implied elements even if not explicitly stated.
- Input is delimited as follows:

=== start ===
{feature_text}
=== end ==="""
    
    try:
        response = FordLLM.invoke(client, prompt)
        response_text = response.strip()
        
        # Extract JSON from response
        system_data = _extract_json(response_text)
        
        print(f"✅ System identified: {system_data.get('name', 'Unknown')}")
        
        # Update the use_case_model with the system
        use_case_model = state.get("use_case_model", {
            "system": None,
            "actors": [],
            "useCases": [],
            "associations": [],
            "relationships": []
        })
        use_case_model["system"] = system_data
        
        return {"use_case_model": use_case_model}
    except Exception as e:
        print(f"⚠️  Error identifying system: {e}. Using default.")
        use_case_model = state.get("use_case_model", {
            "system": None,
            "actors": [],
            "useCases": [],
            "associations": [],
            "relationships": []
        })
        use_case_model["system"] = {
            "name": feature_object.get("name", "Unknown System"),
            "description": f"Use case diagram for {feature_object.get('name', 'unknown system')}"
        }
        return {"use_case_model": use_case_model}


def extract_actors(state: GraphState) -> Dict[str, Any]:
    """
    Node 3: Extract actors from the feature file.
    
    Uses an LLM with the ACTORS prompt to extract all external actors
    from the entire feature file object.
    
    Args:
        state: The current graph state containing feature_object
        
    Returns:
        Dictionary with updated use_case_model (actors list populated)
    """
    print("👥 Extracting actors...")
    
    feature_object = state.get("feature_object")
    
    if not feature_object:
        print("❌ No feature object available")
        return {}
    
    # Format the feature for the prompt
    feature_text = _format_feature_for_prompt(feature_object)
    
    # ACTORS prompt
    prompt = f"""Context:
You are analyzing a `.feature` file written in Gherkin syntax. The goal is to extract structural information for a Use Case Diagram representing interactions between external actors and the system. The file may include Feature title, description, Background, Scenarios, Scenario Outlines, steps, tags, and Examples.

Role:
Act as a software modeling assistant experienced in transforming Gherkin specifications into UML Use Case Diagrams.

Action:
From the provided `.feature` file, extract only the external actors relevant to a UML Use Case Diagram and output them as JSON under the "actors" property. For each actor, include "id", "name", and "type". Set "type" to "primary" for human or initiating roles and "secondary" for external services/systems. Derive "id" from the name in lowercase with hyphens. Do not include system, use cases, or relations.

Format:
Output only a valid JSON object with exactly one property:
{{
  "actors": [
    {{
      "id": "string",
      "name": "string",
      "type": "primary" | "secondary"
    }}
  ]
}}
No additional fields or comments.

Target/Tone:
Audience: software engineers and modelers integrating LLM outputs into modeling workflows.  
Tone: concise, technical, and precise.

Examples:
{{
  "actors": [
    {{
      "id": "customer",
      "name": "Customer",
      "type": "primary"
    }},
    {{
      "id": "payment-gateway",
      "name": "Payment Gateway",
      "type": "secondary"
    }}
  ]
}}

Delimiters:
- Output must be strictly JSON with no comments or explanations.
- Use inference when needed, keeping the diagram coherent.
- Accept implied elements even if not explicitly stated.
- Input is delimited as follows:

=== start ===
{feature_text}
=== end ==="""
    
    try:
        response = FordLLM.invoke(client, prompt)
        response_text = response.strip()
        
        # Extract JSON from response
        actors_data = _extract_json(response_text)
        actors = actors_data.get("actors", [])
        
        print(f"✅ Actors extracted: {[actor['name'] for actor in actors]}")
        
        # Update the use_case_model with actors
        use_case_model = state.get("use_case_model", {
            "system": None,
            "actors": [],
            "useCases": [],
            "associations": [],
            "relationships": []
        })
        use_case_model["actors"] = actors
        
        return {"use_case_model": use_case_model}
    except Exception as e:
        print(f"⚠️  Error extracting actors: {e}. Using default actor.")
        use_case_model = state.get("use_case_model", {
            "system": None,
            "actors": [],
            "useCases": [],
            "associations": [],
            "relationships": []
        })
        use_case_model["actors"] = [{
            "id": "user",
            "name": "User",
            "type": "primary"
        }]
        return {"use_case_model": use_case_model}


def extract_use_cases(state: GraphState) -> Dict[str, Any]:
    """
    Node 4: Extract use cases from the feature file.
    
    Uses an LLM with the USE CASES prompt to extract all use cases
    from the entire feature file object.
    
    Args:
        state: The current graph state containing feature_object
        
    Returns:
        Dictionary with updated use_case_model (useCases list populated)
    """
    print("📋 Extracting use cases...")
    
    feature_object = state.get("feature_object")
    
    if not feature_object:
        print("❌ No feature object available")
        return {}
    
    # Format the feature for the prompt
    feature_text = _format_feature_for_prompt(feature_object)
    
    # USE CASES prompt
    prompt = f"""Context:
You are analyzing a `.feature` file written in Gherkin syntax. The goal is to extract structural information for a Use Case Diagram representing interactions between external actors and the system. The file may include Feature title, description, Background, Scenarios, Scenario Outlines, steps, tags, and Examples.

Role:
Act as a software modeling assistant experienced in transforming Gherkin specifications into UML Use Case Diagrams.

Action:
From the provided `.feature` file, extract only the use cases relevant to a UML Use Case Diagram and output them as JSON under the "useCases" property. Infer where appropriate. Choose concise and coherent names, generalize variations that describe the same core function under one unified name, and ignore conditional phrases unless they define a completely distinct functional goal. Prefer clarity and consistency over literal reproduction. Do not include system, actors, or relations.

Format:
Output only a valid JSON object with exactly one property:
{{
  "useCases": [
    {{
      "id": "string",
      "name": "string"
    }}
  ]
}}
No additional fields or comments.

Target/Tone:
Audience: software engineers and modelers integrating LLM outputs into modeling workflows.  
Tone: concise, technical, and precise.

Examples:
{{
  "useCases": [
    {{
      "id": "browse-products",
      "name": "Browse Products"
    }},
    {{
      "id": "add-to-cart",
      "name": "Add to Cart"
    }}
  ]
}}


Delimiters:
- Output must be strictly JSON with no comments or explanations.
- Use inference when needed, keeping the diagram coherent.
- Accept implied elements even if not explicitly stated.
- Input is delimited as follows:

=== start ===
{feature_text}
=== end ==="""
    
    try:
        response = FordLLM.invoke(client, prompt)
        response_text = response.strip()
        
        # Extract JSON from response
        use_cases_data = _extract_json(response_text)
        use_cases = use_cases_data.get("useCases", [])
        
        print(f"✅ Use cases extracted: {[uc['name'] for uc in use_cases]}")
        
        # Update the use_case_model with use cases
        use_case_model = state.get("use_case_model", {
            "system": None,
            "actors": [],
            "useCases": [],
            "associations": [],
            "relationships": []
        })
        use_case_model["useCases"] = use_cases
        
        return {"use_case_model": use_case_model}
    except Exception as e:
        print(f"⚠️  Error extracting use cases: {e}. Using fallback.")
        use_case_model = state.get("use_case_model", {
            "system": None,
            "actors": [],
            "useCases": [],
            "associations": [],
            "relationships": []
        })
        # Create basic use cases from scenarios as fallback
        use_cases = []
        for scenario in feature_object.get("scenarios", []):
            use_case_id = scenario.get("name", "").lower().replace(" ", "-")
            use_cases.append({
                "id": use_case_id,
                "name": scenario.get("name", "Unknown Use Case")
            })
        use_case_model["useCases"] = use_cases
        return {"use_case_model": use_case_model}


def extract_associations(state: GraphState) -> Dict[str, Any]:
    """
    Node 5: Extract associations between actors and use cases.
    
    Uses an LLM with the ASSOCIATIONS prompt to extract associations
    from the entire feature file object.
    
    Args:
        state: The current graph state containing feature_object
        
    Returns:
        Dictionary with updated use_case_model (associations list populated)
    """
    print("🔗 Extracting associations...")
    
    feature_object = state.get("feature_object")
    
    if not feature_object:
        print("❌ No feature object available")
        return {}
    
    # Format the feature for the prompt
    feature_text = _format_feature_for_prompt(feature_object)
    
    # ASSOCIATIONS prompt
    prompt = f"""Context:
You are analyzing a `.feature` file written in Gherkin syntax. The goal is to extract structural information for a Use Case Diagram representing interactions between external actors and the system. The file may include Feature title, description, Background, Scenarios, Scenario Outlines, steps, tags, and Examples.

Role:
Act as a software modeling assistant experienced in transforming Gherkin specifications into UML Use Case Diagrams.

Action:
From the provided `.feature` file, extract only the associations between external actors and use cases and output them as JSON under the "associations" property. Infer where appropriate. For each association, include "actor" (actor id) and "useCase" (use case id). Prefer clarity and consistency over literal reproduction. Do not include system, actors, or use cases.

Format:
Output only a valid JSON object with exactly one property:
{{
  "associations": [
    {{
      "actor": "string",
      "useCase": "string"
    }}
  ]
}}
No additional fields or comments.

Target/Tone:
Audience: software engineers and modelers integrating LLM outputs into modeling workflows.  
Tone: concise, technical, and precise.

Examples:
{{
  "associations": [
    {{
      "actor": "customer",
      "useCase": "browse-products"
    }},
    {{
      "actor": "payment-gateway",
      "useCase": "process-payment"
    }}
  ]
}}

Delimiters:
- Output must be strictly JSON with no comments or explanations.
- Use inference when needed, keeping the diagram coherent.
- Accept implied elements even if not explicitly stated.
- Input is delimited as follows:

=== start ===
{feature_text}
=== end ==="""
    
    try:
        response = FordLLM.invoke(client, prompt)
        response_text = response.strip()
        
        # Extract JSON from response
        associations_data = _extract_json(response_text)
        associations = associations_data.get("associations", [])
        
        print(f"✅ Associations extracted: {len(associations)} associations")
        
        # Update the use_case_model with associations
        use_case_model = state.get("use_case_model", {
            "system": None,
            "actors": [],
            "useCases": [],
            "associations": [],
            "relationships": []
        })
        use_case_model["associations"] = associations
        
        return {"use_case_model": use_case_model}
    except Exception as e:
        print(f"⚠️  Error extracting associations: {e}. Using fallback.")
        use_case_model = state.get("use_case_model", {
            "system": None,
            "actors": [],
            "useCases": [],
            "associations": [],
            "relationships": []
        })
        # Create basic associations as fallback (associate first actor with all use cases)
        associations = []
        actors = use_case_model.get("actors", [])
        use_cases = use_case_model.get("useCases", [])
        if actors and use_cases:
            first_actor_id = actors[0].get("id", "user")
            for uc in use_cases:
                associations.append({
                    "actor": first_actor_id,
                    "useCase": uc.get("id", "")
                })
        use_case_model["associations"] = associations
        return {"use_case_model": use_case_model}


def extract_relationships(state: GraphState) -> Dict[str, Any]:
    """
    Node 6: Extract relationships between use cases.
    
    Uses an LLM with the RELATIONSHIPS prompt to extract include/extend relationships
    from the entire feature file object.
    
    Args:
        state: The current graph state containing feature_object
        
    Returns:
        Dictionary with updated use_case_model (relationships list populated)
    """
    print("🔀 Extracting relationships...")
    
    feature_object = state.get("feature_object")
    
    if not feature_object:
        print("❌ No feature object available")
        return {}
    
    # Format the feature for the prompt
    feature_text = _format_feature_for_prompt(feature_object)
    
    # RELATIONSHIPS prompt
    prompt = f"""Context:
You are analyzing a `.feature` file written in Gherkin syntax. The goal is to extract structural information for a Use Case Diagram representing interactions between external actors and the system. The file may include Feature title, description, Background, Scenarios, Scenario Outlines, steps, tags, and Examples.

Role:
Act as a software modeling assistant experienced in transforming Gherkin specifications into UML Use Case Diagrams.

Action:
From the provided `.feature` file, extract only the relationships between use cases and output them as JSON under the "relationships" property. Infer where appropriate. For each relationship, include "type" ("include" or "extend"), "source" (use case id), "target" (use case id), and an optional "condition" when applicable. Do not include system, actors, use cases, or associations.

Format:
Output only a valid JSON object with exactly one property:
{{
  "relationships": [
    {{
      "type": "include" | "extend",
      "source": "string",
      "target": "string",
      "condition": "string (optional)"
    }}
  ]
}}
No additional fields or comments.

Target/Tone:
Audience: software engineers and modelers integrating LLM outputs into modeling workflows.  
Tone: concise, technical, and precise.

Examples:
{{
  "relationships": [
    {{
      "type": "include",
      "source": "checkout",
      "target": "process-payment"
    }},
    {{
      "type": "extend",
      "source": "add-to-cart",
      "target": "browse-products",
      "condition": "User wants to purchase item"
    }}
  ]
}}

Delimiters:
- Output must be strictly JSON with no comments or explanations.
- Use inference when needed, keeping the diagram coherent.
- Accept implied elements even if not explicitly stated.
- Input is delimited as follows:

=== start ===
{feature_text}
=== end ==="""
    
    try:
        response = FordLLM.invoke(client, prompt)
        response_text = response.strip()
        
        # Extract JSON from response
        relationships_data = _extract_json(response_text)
        relationships = relationships_data.get("relationships", [])
        
        print(f"✅ Relationships extracted: {len(relationships)} relationships")
        
        # Update the use_case_model with relationships
        use_case_model = state.get("use_case_model", {
            "system": None,
            "actors": [],
            "useCases": [],
            "associations": [],
            "relationships": []
        })
        use_case_model["relationships"] = relationships
        
        return {"use_case_model": use_case_model}
    except Exception as e:
        print(f"⚠️  Error extracting relationships: {e}. Using empty list.")
        use_case_model = state.get("use_case_model", {
            "system": None,
            "actors": [],
            "useCases": [],
            "associations": [],
            "relationships": []
        })
        use_case_model["relationships"] = []
        return {"use_case_model": use_case_model}


def detail_interactions(state: GraphState) -> Dict[str, Any]:
    """
    Node 7: Add detailed interaction information to the model (optional).
    
    This node can be used to add additional details about interactions
    if needed. Currently, it's a pass-through node that could be expanded
    in the future.
    
    Args:
        state: The current graph state containing use_case_model
        
    Returns:
        Dictionary with the current state (no modifications)
    """
    print("📝 Detailing interactions (optional)...")
    print("✅ Interaction details completed (pass-through)")
    
    # This node is currently a pass-through but can be expanded
    # to add more detailed information if needed in the future
    return {}


def _extract_json(text: str) -> Dict[str, Any]:
    """
    Extract JSON from text that might contain additional content.
    
    Args:
        text: Text containing JSON
        
    Returns:
        Parsed JSON dictionary
    """
    # Try to find JSON in the text
    if '{' in text and '}' in text:
        start_idx = text.find('{')
        end_idx = text.rfind('}') + 1
        json_text = text[start_idx:end_idx]
        return json.loads(json_text)
    else:
        return json.loads(text)
