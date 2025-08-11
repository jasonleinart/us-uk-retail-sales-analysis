# LLM Integration Instructions

## Scope
These instructions apply to all scripts located in the `/llm` directory that handle large language model prompt creation, execution, and insight generation for this project.

## General Rules
- All code must include clear and comprehensive docstrings.
- Use type hints for all function signatures to improve readability and maintainability.
- Design modules to be modular and reusable.
- Parameters should be configurable via configuration files or environment variables rather than hardcoded.
- Implement consistent logging throughout the codebase.
- Use environment variables for storing and accessing API keys and other sensitive credentials.

## Prompt Engineering Guidelines
- Structure prompts with placeholders for KPIs and relevant context to enable dynamic prompt generation.
- Keep prompts as deterministic as possible to ensure consistent outputs.
- Store prompt templates separately in the `/llm/prompts` directory.
- Document the logic behind prompt design and any assumptions made.

## Insight Generation Rules
- Insights must be derived strictly from computed KPIs.
- Include numeric evidence to support all insights.
- Flag any caveats when data is incomplete, ambiguous, or potentially misleading.

## Guardrails & Validation
- Validate all inputs before processing to avoid errors and injection risks.
- Implement sanity checks on outputs to ensure they meet expected formats and value ranges.
- Redact any sensitive information in prompts, inputs, and outputs.
- Enforce token and response length limits to comply with API constraints.

## Integration Patterns
- Connect LLM outputs with the project dashboard implemented in Streamlit.
- Optionally integrate with a chat interface using Gradio.
- Maintain a clear separation between presentation layers (UI) and LLM logic to facilitate maintenance and testing.

## Testing Requirements
- Write unit tests for prompt builder functions.
- Use mock tests for API calls to simulate LLM responses.
- Implement regression tests to verify consistent outputs for the same inputs over time.

## Security & Integrity
- Never hardcode API keys or sensitive credentials in the codebase.
- Log all prompts and responses to `/data/processed/llm_logs/` with sensitive information redacted.
- Document all LLM parameters (e.g., temperature, max tokens) used in each integration script.
