# Data Processing Instructions

## Scope
These instructions apply to all scripts located in the `/processing` directory that handle the cleaning, harmonization, and transformation of raw UK and US retail datasets.

## General Rules
- **Coding Standards**: All scripts must include clear and comprehensive docstrings and use type hints for function signatures. Code should be modular, with reusable functions and classes. Parameters should be driven by external configuration files where applicable to enhance flexibility and maintainability.
- **Logging**: Implement logging at appropriate levels (INFO, WARNING, ERROR) to track processing steps and issues encountered.
- **Error Handling**: Use try-except blocks to manage exceptions gracefully, ensuring that errors are logged and do not cause unexpected termination of the processing pipeline.

## Cleaning Guidelines
- **Missing Values**: Identify and handle missing values using appropriate strategies such as imputation, removal, or flagging, depending on the context.
- **Outliers**: Detect outliers using statistical methods and decide on treatment (e.g., removal, capping) based on business rules.
- **Incorrect Formats**: Validate and correct data formats (e.g., dates, categorical variables) to ensure consistency.
- **Duplicate Records**: Identify and remove duplicate records to maintain data integrity.
- **Schema Validation**: Enforce schema validation against the definitions provided in `/docs/schema.md` to ensure datasets conform to expected structures before and after cleaning.

## Harmonization Guidelines
- **Time Period Alignment**: Ensure that time periods across datasets are aligned, converting or aggregating data as necessary.
- **Seasonal Adjustment**: Apply a consistent choice of seasonal adjustment methods across datasets to maintain comparability.
- **Rebasing Indices**: Rebase indices to a common reference point where applicable.
- **Derived Metrics**: Calculate derived metrics such as Year-over-Year (YoY) and Month-over-Month (MoM) changes to support analysis.
- **Category Mapping**: Map categories between UK and US datasets to a common taxonomy for harmonized analysis.
- **Normalization**: Normalize currencies and units if applicable, using current exchange rates and unit conversions to ensure uniformity.

## Transformation Guidelines
- **Feature Engineering**: Create features that support forecasting models, including lag variables, rolling averages, and other relevant statistical summaries.
- **Data Restructuring**: Restructure data to facilitate dashboard visualizations and large language model (LLM) insight generation, ensuring data is in a format suitable for these applications.

## Testing Requirements
- **Unit Tests**: Develop unit tests for each processing function to verify individual components behave as expected.
- **Integration Tests**: Implement integration tests to validate the full processing pipeline from raw data input to final output.
- **Schema Validation Tests**: Include tests to confirm that datasets conform to the schema after each transformation step.

## Security & Integrity
- **Data Protection**: Do not overwrite any files in the `/data/raw` directory.
- **Output Management**: Write all processed outputs exclusively to the `/data/processed` directory.
- **Versioning**: Maintain versioned processed datasets to enable traceability and rollback if necessary.
