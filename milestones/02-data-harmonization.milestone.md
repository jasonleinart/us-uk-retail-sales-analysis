# Milestone 2: Data Harmonization & Integration

## Objective
Combine and align the UK Retail Sales Index and US Census Retail Trade datasets into a unified, analysis-ready format, resolving discrepancies in schema, units, and time periods.

## Tasks
- [ ] Review `/docs/schema.md` and confirm final unified schema.
- [ ] Standardize date formats across both datasets.
- [ ] Normalize units of measurement (e.g., sales volume, currency conversions if needed).
- [ ] Map equivalent category codes between UK and US datasets.
- [ ] Handle missing or mismatched data (e.g., fill, interpolate, or flag).
- [ ] Merge datasets into a single harmonized table in `/data/processed`.
- [ ] Document harmonization logic in `/docs/data-processing.md`.

## Execution Checklist

### Preparation
1. **Review Unified Schema**
   - [ ] Open `/docs/schema.md` and analyze the proposed unified schema.
   - [ ] Confirm schema alignment with both datasets (UK Retail Sales Index and US Census Retail Trade).

### Data Standardization
2. **Standardize Date Formats**
   - [ ] Identify date format discrepancies in both datasets.
   - [ ] Apply consistent date formatting across datasets.

3. **Normalize Units of Measurement**
   - [ ] Review units of measurement (e.g., sales volume, currency).
   - [ ] Implement normalization logic for unit conversions.

4. **Map Equivalent Category Codes**
   - [ ] Compare category codes between UK and US datasets.
   - [ ] Create a mapping table for equivalent categories.

### Data Cleaning
5. **Handle Missing or Mismatched Data**
   - [ ] Identify missing or mismatched data points.
   - [ ] Decide on appropriate handling methods (e.g., fill, interpolate, or flag).

### Integration
6. **Merge Datasets**
   - [ ] Combine UK and US datasets into a single harmonized table.
   - [ ] Save the merged table in `/data/processed`.

### Documentation
7. **Document Harmonization Logic**
   - [ ] Write detailed documentation in `/docs/data-processing.md`.
   - [ ] Include schema changes, normalization methods, and mapping logic.

### Validation
8. **Unit Testing**
   - [ ] Ensure harmonization scripts pass all unit tests in `/tests`.

## Acceptance Criteria
- Unified dataset contains aligned columns with consistent naming and data types.
- Category mappings between UK and US are documented and applied.
- Harmonized data is stored in `/data/processed` and ready for exploratory analysis.
- All harmonization scripts pass unit tests defined in `/tests`.

## Status
⏳ Not Started

## Dependencies
- Completed Milestone 1: Data Ingestion & Preprocessing.
- Access to raw and cleaned datasets from `/data/clean`.

## Notes
This step will set the foundation for forecasting models, ensuring both datasets can be used interchangeably in comparative analyses.