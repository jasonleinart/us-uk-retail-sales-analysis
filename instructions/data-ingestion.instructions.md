# Data Ingestion Instructions

## Scope
These instructions apply to all data ingestion scripts located in the `/ingestion` directory. These scripts handle data retrieval and processing for the UK Office for National Statistics (ONS) CSV files and the US Census API.

## General Rules
- Implement consistent logging throughout all scripts using a standardized logging format.
- Include robust error handling to gracefully manage failures and provide informative error messages.
- All functions and classes must include clear and concise docstrings.
- Use type hints for all function signatures to improve code readability and maintainability.
- Load configuration parameters from the `/configs/config.yaml` file to centralize settings and credentials.

## UK Retail Sales Index Loader Rules
- Download the latest available CSV file from the UK ONS retail sales index source.
- Verify that the data is seasonally adjusted before processing.
- Validate the CSV schema against the expected format, including column names and data types.
- Save the validated CSV file to the `/data/raw/uk-retail-sales` directory without overwriting existing files; use versioning or timestamping as needed.
- Perform checksum verification on downloaded files to ensure data integrity.

## US Census MRTS API Loader Rules
- Retrieve the API key securely from environment variables; do not hardcode keys in the codebase.
- Ensure API endpoint URLs and query parameters are consistent with the latest US Census API documentation.
- Implement retry logic with exponential backoff to handle transient API failures.
- Convert the retrieved JSON data into a pandas DataFrame for further processing.
- Save the raw JSON or converted DataFrame to the `/data/raw/us-retail-trade` directory for archival.

## Testing Requirements
- Mock API responses to test US Census API loader behavior without making actual network calls.
- Include tests using sample CSV files to verify UK ONS CSV loader functionality.
- Implement schema validation tests to ensure input data conforms to expected formats before ingestion.

## Security Notes
- Never commit API keys or other sensitive credentials to version control.
- Redact or mask sensitive information in logs to prevent exposure of confidential data.
