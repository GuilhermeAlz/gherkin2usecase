# Gherkin to SysML Use Case Model Pipeline

A robust LangGraph pipeline that transforms Gherkin `.feature` files into structured JSON objects representing SysML Use Case models.

## Features

- **Gherkin Parsing**: Parses Gherkin feature files using the official `gherkin-official` library
- **LLM-Powered Extraction**: Uses LangChain and OpenAI to intelligently extract:
  - System names
  - Actors and their descriptions
  - Use cases from scenarios
- **Structured Output**: Generates complete SysML Use Case models in JSON format
- **Error Handling**: Robust error handling with conditional routing in the graph

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd gherkin2model-pipeline
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up your OpenAI API key:
```bash
# Create a .env file
echo "OPENAI_API_KEY=your-api-key-here" > .env
```

## Usage

```bash
python main.py path/to/your/feature/file.feature
```

Example:
```bash
python main.py examples/login.feature
```

## Project Structure

```
gherkin2model-pipeline/
├── src/
│   ├── state.py           # State definitions
│   ├── nodes.py           # LangGraph node implementations
│   └── graph.py           # Graph construction and control flow
├── examples/
│   └── login.feature      # Sample Gherkin file
├── main.py                # Main entry point
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## Architecture

The pipeline consists of 5 nodes:

1. **parse_gherkin**: Parses Gherkin text into AST
2. **identify_system**: Extracts system name using LLM
3. **extract_actors**: Identifies actors from feature description
4. **extract_use_cases**: Generates use cases from scenarios
5. **detail_interactions**: Populates interaction steps

## Output Format

The pipeline generates a JSON object with the following structure:

```json
{
  "system_name": "Login System",
  "actors": [
    {
      "name": "Registered User",
      "description": "A user who has an existing account"
    }
  ],
  "use_cases": [
    {
      "name": "Log In With Valid Credentials",
      "actors": ["Registered User"],
      "steps": [
        "Given I am on the login page",
        "When I enter valid credentials",
        "Then I should be logged in"
      ]
    }
  ]
}
```

## License

MIT
