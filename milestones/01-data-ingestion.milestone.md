# Milestone 1: Data Ingestion & Preprocessing

## Objective
Build robust ingestion pipelines for both UK Retail Sales Index (CSV) and US Census Retail Trade (API) datasets, ensuring they are standardized for downstream processing.

## Tasks
- [ ] Set up `/ingestion` directory structure.
- [ ] Implement CSV ingestion script for UK data.
- [ ] Implement API ingestion script for US Census data.
- [ ] Add configuration file(s) for data source URLs, API keys, and refresh intervals.
- [ ] Write data validation routines (schema, missing values, type checks).
- [ ] Store both raw and cleaned datasets in `/data/raw` and `/data/clean`.

## Acceptance Criteria
- UK CSV and US API ingestion scripts execute without errors.
- Data passes validation checks.
- Cleaned data is available in a consistent schema for both datasets.
- Documentation updated in `/docs/data-sources.md` with any changes.

## Status
🚧 In Progress

## Dependencies
- API key access for US Census data.
- Finalized schema from `/docs/schema.md`.

## Notes
Initial exploration of both datasets completed; CSV headers confirmed; API endpoint tested successfully.

## Execution Checklist

### Objective
Build robust ingestion pipelines for both UK Retail Sales Index (CSV) and US Census Retail Trade (API) datasets, ensuring they are standardized for downstream processing.

### Tasks
1. **Set up `/ingestion` directory structure**
   - [ ] Create `/ingestion` folder.
   - [ ] Define subfolders for scripts, logs, and configurations.

2. **Implement CSV ingestion script for UK data**
   - [ ] Read UK Retail Sales Index CSV file.
   - [ ] Parse headers and rows.
   - [ ] Handle missing values and type conversions.
   - [ ] Save raw data to `/data/raw`.

3. **Implement API ingestion script for US Census data**
   - [ ] Authenticate using API key.
   - [ ] Fetch data from US Census Retail Trade endpoint.
   - [ ] Handle pagination and rate limits.
   - [ ] Save raw data to `/data/raw`.

4. **Add configuration file(s)**
   - [ ] Define data source URLs.
   - [ ] Store API keys securely.
   - [ ] Set refresh intervals for data updates.

5. **Write data validation routines**
   - [ ] Validate schema consistency.
   - [ ] Check for missing values.
   - [ ] Ensure type checks for numeric and categorical fields.

6. **Store datasets**
   - [ ] Save raw datasets in `/data/raw`.
   - [ ] Save cleaned datasets in `/data/clean`.

### Dependencies
- [ ] Obtain API key access for US Census data.
- [ ] Finalize schema from `/docs/schema.md`.

### Acceptance Criteria
- [ ] UK CSV and US API ingestion scripts execute without errors.
- [ ] Data passes validation checks.
- [ ] Cleaned data is available in a consistent schema for both datasets.
- [ ] Documentation updated in `/docs/data-sources.md` with any changes.

### Notes
- Initial exploration of both datasets completed; CSV headers confirmed; API endpoint tested successfully.