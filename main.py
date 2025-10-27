"""
Main entry point for the Gherkin to Use Case Diagram pipeline.

Usage:
    python main.py <path_to_feature_file> [--output <output_file>]

Example:
    python main.py examples/login.feature
    python main.py examples/login.feature --output output.json
"""

import sys
import json
import argparse
from pathlib import Path
from dotenv import load_dotenv

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.graph import graph
from src.state import GraphState


def load_gherkin_file(file_path: str) -> str:
    """
    Load the content of a Gherkin feature file.
    
    Args:
        file_path: Path to the .feature file
        
    Returns:
        The content of the file as a string
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        print(f"❌ Error: File not found: {file_path}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        sys.exit(1)


def save_output(use_case_model: dict, output_path: str) -> None:
    """
    Save the Use Case Diagram model to a JSON file.
    
    Args:
        use_case_model: The generated Use Case Diagram model dictionary
        output_path: Path to save the JSON file
    """
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(use_case_model, f, indent=2, ensure_ascii=False)
        print(f"\n💾 Output saved to: {output_path}")
    except Exception as e:
        print(f"❌ Error saving output: {e}")


def print_model_summary(use_case_model: dict) -> None:
    """
    Print a formatted summary of the generated Use Case Diagram model.
    
    Args:
        use_case_model: The generated Use Case Diagram model dictionary
    """
    print("\n" + "="*60)
    print("📊 USE CASE DIAGRAM MODEL SUMMARY")
    print("="*60)
    
    # Print system
    system = use_case_model.get('system', {})
    if system:
        print(f"\n🏗️  System: {system.get('name', 'N/A')}")
        print(f"   Description: {system.get('description', 'N/A')}")
    
    # Print actors
    print(f"\n👥 Actors ({len(use_case_model.get('actors', []))}):")
    for actor in use_case_model.get('actors', []):
        print(f"  • {actor['name']} (id: {actor['id']}, type: {actor['type']})")
    
    # Print use cases
    print(f"\n📋 Use Cases ({len(use_case_model.get('useCases', []))}):")
    for i, uc in enumerate(use_case_model.get('useCases', []), 1):
        print(f"  {i}. {uc['name']} (id: {uc['id']})")
    
    # Print associations
    print(f"\n🔗 Associations ({len(use_case_model.get('associations', []))}):")
    for assoc in use_case_model.get('associations', []):
        print(f"  • {assoc['actor']} → {assoc['useCase']}")
    
    # Print relationships
    relationships = use_case_model.get('relationships', [])
    if relationships:
        print(f"\n🔀 Relationships ({len(relationships)}):")
        for rel in relationships:
            rel_type = rel['type']
            condition = f" (condition: {rel['condition']})" if rel.get('condition') else ""
            print(f"  • {rel['source']} --{rel_type}--> {rel['target']}{condition}")
    
    print("\n" + "="*60)


def main():
    """Main execution function."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description="Transform Gherkin feature files into Use Case Diagram models"
    )
    parser.add_argument(
        "feature_file",
        help="Path to the Gherkin .feature file"
    )
    parser.add_argument(
        "--output", "-o",
        help="Path to save the output JSON file (optional)",
        default=None
    )
    
    args = parser.parse_args()
    
    # Load environment variables (for Ford LLM credentials)
    load_dotenv()
    
    print("🚀 Starting Gherkin to Use Case Diagram Pipeline")
    print("="*60)
    
    # Load the Gherkin file
    feature_path = args.feature_file
    print(f"📄 Loading feature file: {feature_path}")
    gherkin_content = load_gherkin_file(feature_path)
    
    # Initialize the graph state
    initial_state: GraphState = {
        "gherkin_content": gherkin_content,
        "parsed_gherkin_ast": None,
        "feature_object": None,
        "use_case_model": {
            "system": None,
            "actors": [],
            "useCases": [],
            "associations": [],
            "relationships": []
        },
        "error_message": None
    }
    
    # Execute the graph
    print("\n🔄 Executing pipeline...\n")
    try:
        result = graph.invoke(initial_state)
        
        # Check for errors
        if result.get("error_message"):
            print(f"\n❌ Pipeline failed: {result['error_message']}")
            sys.exit(1)
        
        # Extract the final Use Case Diagram model
        use_case_model = result.get("use_case_model", {})
        
        # Print summary
        print_model_summary(use_case_model)
        
        # Save output if requested
        if args.output:
            save_output(use_case_model, args.output)
        else:
            # Generate default output filename
            feature_name = Path(feature_path).stem
            output_path = f"{feature_name}_usecase.json"
            save_output(use_case_model, output_path)
        
        print("\n✅ Pipeline completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Pipeline execution failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
