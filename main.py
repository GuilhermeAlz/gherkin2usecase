"""
Main entry point for the Gherkin to SysML pipeline.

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

from graph import graph
from state import GraphState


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


def save_output(sysml_model: dict, output_path: str) -> None:
    """
    Save the SysML model to a JSON file.
    
    Args:
        sysml_model: The generated SysML model dictionary
        output_path: Path to save the JSON file
    """
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(sysml_model, f, indent=2, ensure_ascii=False)
        print(f"\n💾 Output saved to: {output_path}")
    except Exception as e:
        print(f"❌ Error saving output: {e}")


def print_model_summary(sysml_model: dict) -> None:
    """
    Print a formatted summary of the generated SysML model.
    
    Args:
        sysml_model: The generated SysML model dictionary
    """
    print("\n" + "="*60)
    print("📊 SYSML USE CASE MODEL SUMMARY")
    print("="*60)
    
    print(f"\n🏗️  System: {sysml_model.get('system_name', 'N/A')}")
    
    print(f"\n👥 Actors ({len(sysml_model.get('actors', []))}):")
    for actor in sysml_model.get('actors', []):
        print(f"  • {actor['name']}")
        if actor.get('description'):
            print(f"    └─ {actor['description']}")
    
    print(f"\n📋 Use Cases ({len(sysml_model.get('use_cases', []))}):")
    for i, uc in enumerate(sysml_model.get('use_cases', []), 1):
        print(f"\n  {i}. {uc['name']}")
        print(f"     Actors: {', '.join(uc['actors'])}")
        print(f"     Steps ({len(uc['steps'])}):")
        for step in uc['steps']:
            print(f"       • {step}")
    
    print("\n" + "="*60)


def main():
    """Main execution function."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description="Transform Gherkin feature files into SysML Use Case models"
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
    
    # Load environment variables (for OpenAI API key)
    load_dotenv()
    
    print("🚀 Starting Gherkin to SysML Pipeline")
    print("="*60)
    
    # Load the Gherkin file
    feature_path = args.feature_file
    print(f"📄 Loading feature file: {feature_path}")
    gherkin_content = load_gherkin_file(feature_path)
    
    # Initialize the graph state
    initial_state: GraphState = {
        "gherkin_content": gherkin_content,
        "parsed_gherkin_ast": None,
        "sysml_model": {
            "system_name": "",
            "actors": [],
            "use_cases": []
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
        
        # Extract the final SysML model
        sysml_model = result.get("sysml_model", {})
        
        # Print summary
        print_model_summary(sysml_model)
        
        # Save output if requested
        if args.output:
            save_output(sysml_model, args.output)
        else:
            # Generate default output filename
            feature_name = Path(feature_path).stem
            output_path = f"{feature_name}_sysml.json"
            save_output(sysml_model, output_path)
        
        print("\n✅ Pipeline completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Pipeline execution failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
