"""
Node implementations for the Gherkin to SysML pipeline.

This module contains all the individual nodes (agents) that make up
the LangGraph pipeline.
"""

import json
from typing import Dict, Any
from gherkin.parser import Parser
from gherkin.errors import CompositeParserException
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from state import GraphState
from dotenv import load_dotenv

load_dotenv()

# Initialize the LLM (will be used by multiple nodes)
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)


def parse_gherkin(state: GraphState) -> Dict[str, Any]:
    """
    Node 1: Parse the raw Gherkin text into a structured AST.
    
    Uses the gherkin-official Python library to parse the Gherkin content.
    This is a deterministic parsing task, not an LLM task.
    
    Args:
        state: The current graph state containing gherkin_content
        
    Returns:
        Dictionary with updated parsed_gherkin_ast and error_message fields
    """
    print("🔍 Parsing Gherkin content...")
    
    gherkin_content = state.get("gherkin_content", "")
    
    if not gherkin_content:
        return {
            "parsed_gherkin_ast": None,
            "error_message": "No Gherkin content provided"
        }
    
    try:
        parser = Parser()
        parsed_ast = parser.parse(gherkin_content)
        
        print("✅ Gherkin parsing successful")
        return {
            "parsed_gherkin_ast": parsed_ast,
            "error_message": None
        }
    except CompositeParserException as e:
        error_msg = f"Gherkin parsing failed: {str(e)}"
        print(f"❌ {error_msg}")
        return {
            "parsed_gherkin_ast": None,
            "error_message": error_msg
        }
    except Exception as e:
        error_msg = f"Unexpected error during parsing: {str(e)}"
        print(f"❌ {error_msg}")
        return {
            "parsed_gherkin_ast": None,
            "error_message": error_msg
        }


def identify_system(state: GraphState) -> Dict[str, Any]:
    """
    Node 2: Infer a name for the system under design from the feature's context.
    
    Uses an LLM to generate the system name based on the feature title and description.
    
    Args:
        state: The current graph state containing parsed_gherkin_ast
        
    Returns:
        Dictionary with updated sysml_model (system_name populated)
    """
    print("🏗️  Identifying system name...")
    
    parsed_ast = state.get("parsed_gherkin_ast", {})
    feature = parsed_ast.get("feature", {})
    
    feature_title = feature.get("name", "")
    feature_description = feature.get("description", "")
    
    prompt = f"""Based on the following Gherkin feature details, infer a concise name for the system boundary.
Feature Title: "{feature_title}"
Feature Description: "{feature_description}"

Respond with ONLY a single JSON object with one key, "system_name". Example: {{"system_name": "Inventory Management System"}}"""
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        response_text = response.content.strip()
        
        # Parse the JSON response
        result = json.loads(response_text)
        system_name = result.get("system_name", "Unknown System")
        
        print(f"✅ System identified: {system_name}")
        
        # Update the sysml_model with the system name
        sysml_model = state.get("sysml_model", {"system_name": "", "actors": [], "use_cases": []})
        sysml_model["system_name"] = system_name
        
        return {"sysml_model": sysml_model}
    except Exception as e:
        print(f"⚠️  Error identifying system: {e}. Using default name.")
        sysml_model = state.get("sysml_model", {"system_name": "", "actors": [], "use_cases": []})
        sysml_model["system_name"] = feature_title or "Unknown System"
        return {"sysml_model": sysml_model}


def extract_actors(state: GraphState) -> Dict[str, Any]:
    """
    Node 3: Identify the actor(s) from the feature's persona description.
    
    Uses an LLM to extract actors from the "As a..." clause in the feature description.
    
    Args:
        state: The current graph state containing parsed_gherkin_ast
        
    Returns:
        Dictionary with updated sysml_model (actors list populated)
    """
    print("👥 Extracting actors...")
    
    parsed_ast = state.get("parsed_gherkin_ast", {})
    feature = parsed_ast.get("feature", {})
    feature_description = feature.get("description", "")
    
    prompt = f"""The following text is a Gherkin feature description:
---
{feature_description}
---
Your task is to identify the actor, who is typically specified in the "As a..." clause. Extract the actor's role and provide a brief, inferred description of them.

Respond with ONLY a JSON list containing a single actor object. Example: [{{"name": "Registered User", "description": "A user who has an existing account."}}]"""
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        response_text = response.content.strip()
        
        # Parse the JSON response
        actors = json.loads(response_text)
        
        print(f"✅ Actors extracted: {[actor['name'] for actor in actors]}")
        
        # Update the sysml_model with actors
        sysml_model = state.get("sysml_model", {"system_name": "", "actors": [], "use_cases": []})
        sysml_model["actors"] = actors
        
        return {"sysml_model": sysml_model}
    except Exception as e:
        print(f"⚠️  Error extracting actors: {e}. Using default actor.")
        sysml_model = state.get("sysml_model", {"system_name": "", "actors": [], "use_cases": []})
        sysml_model["actors"] = [{"name": "User", "description": "A user of the system"}]
        return {"sysml_model": sysml_model}


def extract_use_cases(state: GraphState) -> Dict[str, Any]:
    """
    Node 4: Identify the primary use cases from the feature's scenarios.
    
    Uses an LLM to create concise use case names from each scenario,
    combining the feature goal and scenario name.
    
    Args:
        state: The current graph state containing parsed_gherkin_ast and sysml_model
        
    Returns:
        Dictionary with updated sysml_model (use_cases list populated)
    """
    print("📋 Extracting use cases...")
    
    parsed_ast = state.get("parsed_gherkin_ast", {})
    sysml_model = state.get("sysml_model", {"system_name": "", "actors": [], "use_cases": []})
    
    feature = parsed_ast.get("feature", {})
    feature_description = feature.get("description", "")
    
    # Extract the goal statement from the description (usually "I want to..." clause)
    goal_statement = ""
    for line in feature_description.split("\n"):
        if "want to" in line.lower() or "need to" in line.lower():
            goal_statement = line.strip()
            break
    
    # Get the primary actor name
    actors = sysml_model.get("actors", [])
    actor_name = actors[0]["name"] if actors else "User"
    actor_names = [actor["name"] for actor in actors]
    
    # Process each scenario
    use_cases = []
    children = feature.get("children", [])
    
    for child in children:
        scenario = child.get("scenario")
        if not scenario:
            continue
        
        scenario_name = scenario.get("name", "")
        
        prompt = f"""A Gherkin feature has the user goal: "{goal_statement}".
The specific scenario is named: "{scenario_name}".
The primary actor is: "{actor_name}".

Synthesize these details into a concise use case name. Respond with ONLY a JSON object representing this use case. Example: {{"name": "Log In With Valid Credentials", "actors": ["Registered User"], "steps": []}}"""
        
        try:
            response = llm.invoke([HumanMessage(content=prompt)])
            response_text = response.content.strip()
            
            # Parse the JSON response
            use_case = json.loads(response_text)
            
            # Ensure actors are properly set
            if "actors" not in use_case or not use_case["actors"]:
                use_case["actors"] = actor_names
            
            # Ensure steps list exists (will be populated later)
            if "steps" not in use_case:
                use_case["steps"] = []
            
            # Store the scenario name for matching later in detail_interactions
            use_case["_scenario_name"] = scenario_name
            
            use_cases.append(use_case)
            print(f"  ✓ Use case: {use_case['name']}")
            
        except Exception as e:
            print(f"  ⚠️  Error extracting use case for scenario '{scenario_name}': {e}")
            # Create a fallback use case
            use_cases.append({
                "name": scenario_name,
                "actors": actor_names,
                "steps": [],
                "_scenario_name": scenario_name
            })
    
    print(f"✅ Extracted {len(use_cases)} use cases")
    
    # Update the sysml_model with use cases
    sysml_model["use_cases"] = use_cases
    
    return {"sysml_model": sysml_model}


def detail_interactions(state: GraphState) -> Dict[str, Any]:
    """
    Node 5: Populate each use case with its corresponding interaction steps.
    
    Extracts the Given/When/Then steps from each scenario and adds them
    to the corresponding use case. This is deterministic logic, no LLM needed.
    
    Args:
        state: The current graph state containing parsed_gherkin_ast and sysml_model
        
    Returns:
        Dictionary with updated sysml_model (use_cases fully detailed with steps)
    """
    print("📝 Detailing interactions...")
    
    parsed_ast = state.get("parsed_gherkin_ast", {})
    sysml_model = state.get("sysml_model", {"system_name": "", "actors": [], "use_cases": []})
    
    feature = parsed_ast.get("feature", {})
    children = feature.get("children", [])
    
    # Create a mapping from scenario name to use case
    use_cases = sysml_model.get("use_cases", [])
    scenario_to_use_case = {}
    for use_case in use_cases:
        scenario_name = use_case.get("_scenario_name", "")
        if scenario_name:
            scenario_to_use_case[scenario_name] = use_case
    
    # Process each scenario and populate steps
    for child in children:
        scenario = child.get("scenario")
        if not scenario:
            continue
        
        scenario_name = scenario.get("name", "")
        
        # Find the corresponding use case
        use_case = scenario_to_use_case.get(scenario_name)
        if not use_case:
            print(f"  ⚠️  No use case found for scenario: {scenario_name}")
            continue
        
        # Extract steps from the scenario
        steps = []
        for step in scenario.get("steps", []):
            keyword = step.get("keyword", "").strip()
            text = step.get("text", "").strip()
            step_text = f"{keyword} {text}"
            steps.append(step_text)
        
        # Update the use case with steps
        use_case["steps"] = steps
        
        # Clean up the temporary _scenario_name field
        if "_scenario_name" in use_case:
            del use_case["_scenario_name"]
        
        print(f"  ✓ Added {len(steps)} steps to use case: {use_case['name']}")
    
    print(f"✅ Interaction details completed")
    
    return {"sysml_model": sysml_model}
