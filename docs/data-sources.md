# Data Sources for AI Business Intelligence Assistant

## Overview

This document outlines the key datasets used in the AI Business Intelligence Assistant project. These datasets provide critical retail sales data from the UK and the US, enabling comprehensive analysis and insights into retail market trends. Proper understanding and handling of these data sources ensure accurate, timely, and meaningful business intelligence outputs.

## UK Retail Sales Index (ONS)

- **Source**: [Office for National Statistics (ONS) Retail Sales Index](https://www.ons.gov.uk/businessindustryandtrade/retailindustry/datasets/retailsalesindex)
- **Description**: The UK Retail Sales Index provides monthly data on retail sales volumes and values across various sectors in the UK. It includes detailed breakdowns by product category and region.
- **Update Frequency**: Monthly, typically released within six weeks after the reference month.
- **Format**: CSV files available for download.
- **Relevant Fields**:
  - Date (Year-Month)
  - Retail Sales Volume Index
  - Retail Sales Value Index
  - Product Category Codes
  - Region Codes
- **Seasonal Adjustment Options**: Data is available both seasonally adjusted and non-seasonally adjusted.
- **Notes for Ingestion**:
  - Download the latest CSV files from the ONS website.
  - Verify the seasonal adjustment status before processing.
  - Map product and region codes to the internal taxonomy used in the project.
  - Store raw files in `/data/raw/uk-retail-sales`.

## US Monthly Retail Trade Survey (MRTS)

- **Source**: [US Census Bureau Monthly Retail Trade Survey](https://www.census.gov/retail/index.html)
- **Description**: The MRTS provides monthly estimates of retail sales and inventories across the United States, segmented by retail trade categories.
- **Update Frequency**: Monthly, released approximately six weeks after the reference month.
- **API Endpoint Details**: 
  - Endpoint: `https://api.census.gov/data/timeseries/eits/mrts`
  - Query Parameters: `get=DATA_FIELD_LIST&for=state:*&time=YYYY-MM`
- **API Key**: Required. Obtain from the [US Census Bureau API Key Registration](https://api.census.gov/data/key_signup.html).
- **Relevant Fields**:
  - Time Period (Year-Month)
  - Retail Sales Value
  - Inventory Levels
  - Retail Category Codes
  - Geographic Codes (State, Region)
- **Seasonal Adjustment Options**: Both seasonally adjusted and unadjusted data are available via API parameters.
- **Notes for Ingestion**:
  - Use the API to pull data programmatically for the required time periods.
  - Ensure API key is securely stored and used.
  - Harmonize retail category codes with UK dataset taxonomy.
  - Store raw JSON or CSV responses in `/data/raw/us-retail-trade`.

## Data Alignment Notes

- **Frequency Harmonization**: Both datasets are monthly; ensure consistent time period formatting (`YYYY-MM`) for merging.
- **Seasonal Adjustment**: Decide on using either seasonally adjusted or unadjusted data consistently across both datasets to maintain comparability.
- **Category Mapping**: Develop a mapping schema to align UK product categories with US retail categories for cross-country analysis.
- **Currency and Units**: UK data is typically in GBP and volume indices; US data is in USD and sales values. Normalize currency and units as needed for combined analytics.

## Access & Storage

- **Raw Data Storage**: Store all original downloaded or retrieved data files in the `/data/raw` directory within the project repository. This directory is immutable; do not modify files once stored.
- **Processed Data Storage**: Store cleaned, transformed, and harmonized datasets in `/data/processed`.
- **Versioning**: Use clear versioning and timestamp conventions for files in both raw and processed directories to maintain data provenance.
- **Security**: Ensure API keys and sensitive credentials are not stored in the repository but managed through environment variables or secure vaults.
