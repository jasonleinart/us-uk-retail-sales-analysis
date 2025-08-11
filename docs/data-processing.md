# Data Processing Documentation

This document provides detailed documentation of the data harmonization and cleaning logic implemented for the AI Business Intelligence Assistant project.

## Overview

The data processing pipeline combines UK ONS Retail Sales Index data with US Census Monthly Retail Trade Survey (MRTS) data into a unified, analysis-ready format. The pipeline consists of two main stages:

1. **Data Cleaning** - Quality assessment, missing data handling, and outlier detection
2. **Data Harmonization** - Schema alignment, unit normalization, and derived metric calculation

## Data Sources

### UK ONS Retail Sales Index
- **Source**: Office for National Statistics (ONS)
- **Format**: CSV files with retail sales indices
- **Key Fields**: `series_id`, `series_name`, `period`, `value`, `sa_flag`, `unit`
- **Frequency**: Monthly
- **Units**: Index values (base=2019=100)
- **Seasonal Adjustment**: Both seasonally adjusted (S) and non-seasonally adjusted (N) data available

### US Census Monthly Retail Trade Survey (MRTS)
- **Source**: US Census Bureau API
- **Format**: JSON response from API calls
- **Key Fields**: `series_id`, `series_name`, `period`, `value`, `sa_flag`, `unit`, `category_code`
- **Frequency**: Monthly  
- **Units**: Sales values in USD millions
- **Seasonal Adjustment**: Both seasonally adjusted (S) and non-seasonally adjusted (N) data available

## Data Cleaning Process

### 1. Missing Data Analysis

The cleaning process begins with comprehensive missing data analysis:

```python
# Key missing data checks:
- Column-wise missing value counts and percentages
- Critical column validation (period, value, sa_flag)
- Row-wise missing data patterns
- Quality flag generation for excessive missing data
```

**Findings from Current Data:**
- UK Data: 100% missing `category_code` values (expected - UK uses different categorization)
- US Data: No missing values detected
- No missing time periods in either dataset

### 2. Time Series Gap Detection

Automated detection of missing time periods in monthly data:

```python
# Gap detection logic:
- Generate expected monthly periods from min to max date
- Compare with actual periods present in data
- Flag missing months for investigation
- Calculate continuity score for quality assessment
```

### 3. Outlier Detection

Statistical outlier detection using z-score methodology:

```python
# Outlier detection criteria:
- Calculate z-scores for numeric values: z = (x - μ) / σ
- Flag values with |z-score| > 3.0 as outliers
- Add outlier flags and scores to dataset
- Include outlier counts in quality assessment
```

### 4. Data Quality Scoring

Comprehensive quality assessment with weighted components:

- **Completeness** (40% weight): Based on missing value percentages
- **Continuity** (30% weight): Based on time series gap analysis  
- **Validity** (30% weight): Based on outlier detection and data type validation

**Quality Grades:**
- A+ (≥0.95): Excellent quality
- A (≥0.90): Very good quality  
- B+ (≥0.85): Good quality
- B (≥0.80): Acceptable quality
- C+ (≥0.75): Below average quality
- C (≥0.70): Poor quality
- F (<0.70): Unacceptable quality

**Current Data Quality Scores:**
- UK Dataset: 0.600 (C) - Impacted by missing category codes
- US Dataset: 1.000 (A+) - Complete and clean data
- Overall: 0.800 (B) - Acceptable quality for analysis

### 5. Missing Value Handling Strategies

Multiple strategies implemented based on data characteristics:

- **Flag Strategy** (default): Mark missing values without modification
- **Drop Strategy**: Remove rows with missing critical values
- **Interpolate Strategy**: Linear interpolation for numeric time series
- **Fill Strategy**: Forward fill for categorical, interpolation for numeric

## Data Harmonization Process

### 1. Schema Alignment

Both datasets are transformed to conform to the unified `fact_retail_harmonized` schema:

```yaml
# Target schema key fields:
country: UK | US
period: YYYY-MM-01 (first day of month)
series_kind: value_index | volume_index | sales_value
sa_flag: S | N (seasonal adjustment indicator)
unit: Canonical unit description
value_native: Original numeric value
value_rebased: Rebased to common base=100 at rebase_period
```

### 2. Date Standardization

All date values normalized to consistent format:

```python
# Standardization logic:
df['period'] = pd.to_datetime(df['period']).dt.to_period('M').dt.start_time.dt.date
# Result: All dates as YYYY-MM-01 (first day of month)
```

### 3. Series Kind Mapping

Raw series mapped to canonical types based on content analysis:

```python
# UK Series Mapping:
if "Volume" in series_name:
    return "volume_index"
elif "Value" in series_name:
    return "value_index"
else:
    return "volume_index"  # Default for UK retail sales indices

# US Series Mapping:
return "sales_value"  # US Census data represents sales values
```

### 4. Unit Normalization

Units standardized to canonical descriptions:

- **UK Data**: `Index=2019=100` format maintained
- **US Data**: `USD_millions` format maintained
- **Future Enhancement**: Currency conversion and unit standardization

### 5. Seasonal Adjustment Preference

Data filtered based on configuration preference:

```python
# Default preference: Seasonally Adjusted (S)
# Fallback: Non-seasonally adjusted (N) with quality flag
# Configuration: processing.sa_preference = "S"
```

### 6. Derived Metrics Calculation

Advanced metrics calculated for analysis and forecasting:

#### 6.1 Rebasing (Index Series Only)
```python
# Rebase indices to common base=100 at rebase_period
rebase_period = "2019-01"  # Configurable
value_rebased = (value_native / rebase_value) * 100
```

#### 6.2 Month-over-Month (MoM) Change
```python
mom_pct = (current_value - previous_value) / previous_value
```

#### 6.3 Year-over-Year (YoY) Change
```python
yoy_pct = (current_value - value_12m_ago) / value_12m_ago
```

#### 6.4 Rolling Averages
```python
# Configurable windows: [3, 6, 12] months
rolling_3m = value_native.rolling(window=3, min_periods=2).mean()
rolling_6m = value_native.rolling(window=6, min_periods=3).mean()
rolling_12m = value_native.rolling(window=12, min_periods=6).mean()
```

## Category Mapping

### Harmonized Categories

A mapping system aligns UK ONS categories with US NAICS codes where possible:

```yaml
# Example mappings from configs/category_map.yaml:
TOTAL: "Total Retail Sales" (UK general → US 44X72)
MOTOR: "Motor Vehicles & Parts" (UK specific → US 441)
CLOTHING: "Clothing & Accessories" (UK specific → US 448)
FOOD: "Food & Beverage" (UK specific → US 445)
```

### Mapping Challenges

- UK and US use fundamentally different categorization systems
- Not all categories have direct equivalents
- Some UK categories are more granular than US NAICS codes
- Current implementation focuses on highest-level aggregates for comparison

## Data Validation

### Schema Validation

Comprehensive validation against the authoritative schema in `/docs/schema.md`:

```python
# Required column checks:
required_columns = ['country', 'period', 'series_kind', 'sa_flag', 'unit', 
                   'value_native', 'source_series_id', 'build_ts']

# Domain validation:
valid_countries = {'UK', 'US'}
valid_sa_flags = {'S', 'N'}

# Primary key uniqueness:
unique_key = ['country', 'series_kind', 'sa_flag', 'period']
```

### Data Quality Checks

- **Completeness**: All required fields populated
- **Consistency**: Date formats and categorical values standardized  
- **Accuracy**: Derived metrics calculation verified
- **Timeliness**: Build timestamps recorded for data freshness tracking

## Configuration Parameters

### Processing Settings
```yaml
processing:
  sa_preference: "S"           # Prefer seasonally adjusted data
  rebase_period: "2019-01"     # Base period for rebasing indices
  rolling_windows: [3, 6, 12] # Rolling average windows (months)
  keep_nsa_fallback: true      # Use NSA data if SA unavailable
  outlier_threshold: 3.0       # Z-score threshold for outlier detection
  min_quality_score: 0.8       # Minimum acceptable quality score
```

### Output Settings
```yaml
io:
  processed_dir: "./data/processed"
  harmonized_dir: "./data/processed/harmonized"
  quality_reports_dir: "./data/processed/quality_reports"
```

## Performance Characteristics

### Processing Times (Sample Data)
- Data cleaning: ~0.1s for combined UK+US datasets
- Harmonization: ~0.5s including derived metrics calculation
- Validation: ~0.1s for schema and quality checks
- Total pipeline: ~1s for end-to-end processing

### Memory Usage
- Peak memory usage: ~50MB for sample datasets (51 rows total)
- Scalable to larger datasets with chunked processing if needed

### Output Statistics (Current Implementation)
- **Input**: 15 UK rows + 36 US rows = 51 total rows
- **Output**: 33 harmonized rows (filtered by SA preference)
- **Date Range**: 2023-01 to 2024-06 (18 months)
- **Countries**: UK, US
- **Series Types**: volume_index (UK), sales_value (US)

## Error Handling

### Common Issues and Resolutions

1. **Missing API Keys**: Clear error messages with setup instructions
2. **Schema Drift**: Validation fails fast with detailed error descriptions
3. **Data Type Mismatches**: Automatic type coercion with logging
4. **Time Series Gaps**: Flagged but processing continues with quality scores
5. **Outliers**: Detected and flagged but not removed by default

### Logging Strategy

Comprehensive logging at multiple levels:
- **INFO**: Normal processing progress and statistics
- **WARNING**: Data quality issues that don't halt processing  
- **ERROR**: Critical issues that prevent successful completion
- **DEBUG**: Detailed processing steps for troubleshooting

## Future Enhancements

### Planned Improvements

1. **Advanced Outlier Detection**: Multiple methods (IQR, isolation forest)
2. **Currency Conversion**: Real-time exchange rates for UK/US comparison
3. **Seasonal Decomposition**: Trend/seasonal/residual component analysis
4. **Data Lineage Tracking**: Complete audit trail of transformations
5. **Real-time Processing**: Streaming updates as new data arrives
6. **Category Harmonization**: More sophisticated mapping algorithms

### Scalability Considerations

1. **Chunked Processing**: Handle larger datasets with memory-efficient processing
2. **Parallel Execution**: Multi-threaded processing for independent operations
3. **Caching Strategy**: Intermediate results caching for faster re-runs
4. **Database Integration**: Direct database I/O for production environments

## Integration Points

### Upstream Dependencies
- **Data Ingestion**: Requires successfully ingested raw data files
- **Configuration**: Depends on `configs/config.yaml` and `configs/category_map.yaml`

### Downstream Consumers
- **Forecasting Module**: Uses harmonized data for model training
- **Dashboard**: Displays processed KPIs and derived metrics
- **LLM Integration**: Leverages clean data for insight generation
- **Analysis Module**: Performs statistical analysis on harmonized dataset

## Testing Strategy

### Unit Tests
- Data cleaning functions with synthetic data
- Harmonization logic with known inputs/outputs
- Derived metrics calculation accuracy
- Schema validation edge cases

### Integration Tests
- End-to-end pipeline with real data samples
- Configuration parameter variations
- Error condition handling
- Performance benchmarking

### Quality Assurance
- Data quality regression testing
- Schema compliance verification
- Business logic validation
- User acceptance testing with domain experts

---

*This documentation is automatically updated with each major release. Last updated: 2025-08-11*