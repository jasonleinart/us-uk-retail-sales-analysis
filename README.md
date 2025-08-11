# 📊 US-UK Retail Sales Analysis

An AI-native business intelligence system that analyzes and forecasts retail trends across UK and US markets using official government data sources.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.25%2B-red)
![License](https://img.shields.io/badge/License-MIT-green)
![AI-Native](https://img.shields.io/badge/Development-AI--Native-purple)

## 🎯 Project Overview

This project demonstrates a complete end-to-end business intelligence pipeline, from data ingestion through to interactive visualization, developed using AI-native practices with Claude.

### Key Features

- **Multi-Source Data Integration**: Ingests UK ONS CSV files and US Census Bureau API data
- **Advanced ETL Pipeline**: Harmonizes disparate data sources into unified analytics-ready format
- **Statistical Analysis**: Correlation analysis, outlier detection, and descriptive statistics
- **Time Series Forecasting**: Prophet and ARIMA models for retail trend prediction
- **Interactive Dashboard**: Real-time Streamlit dashboard with dynamic visualizations
- **AI-Native Development**: Built using Claude with comprehensive instruction-driven architecture

## 🏗️ Architecture

```
Data Sources → Ingestion → Processing → Analysis → Visualization
     ↓            ↓           ↓           ↓            ↓
  ONS CSV    Raw Storage  Harmonization  Statistics  Dashboard
  Census API              Validation     Forecasting  Insights
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- pip or conda
- US Census API key (optional, for live data)

### Installation

```bash
# Clone the repository
git clone https://github.com/jasonleinart/us-uk-retail-sales-analysis.git
cd us-uk-retail-sales-analysis

# Install dependencies
pip install -r requirements.txt

# Copy environment variables
cp .env.example .env
# Edit .env and add your Census API key (optional)
```

### Running the Dashboard

```bash
# Run the Streamlit dashboard
streamlit run dashboard/app.py

# The dashboard will open at http://localhost:8501
```

## 📁 Project Structure

```
├── ingestion/          # Data ingestion modules
│   ├── ons_csv.py     # UK ONS data loader
│   └── us_census_api.py # US Census API client
├── processing/         # Data processing pipeline
│   ├── clean.py       # Data cleaning
│   └── harmonize.py   # UK-US harmonization
├── analysis/          # Statistical analysis
│   ├── correlation_analysis.py
│   ├── outlier_detection.py
│   └── descriptive_stats.py
├── dashboard/         # Streamlit application
│   ├── app.py        # Main dashboard
│   └── components/   # Reusable UI components
├── data/             # Data storage
│   ├── raw/         # Original data
│   └── processed/   # Transformed data
├── docs/            # Documentation
├── tests/           # Unit tests
└── CLAUDE.md        # AI context file
```

## 📈 Features

### Data Ingestion
- **UK Retail Sales Index**: Monthly retail volume/value indices from ONS
- **US Monthly Retail Trade**: Sales data via Census Bureau API
- **Automated validation** and error handling
- **Incremental updates** support

### Data Processing
- **Harmonization**: Aligns UK index data with US dollar values
- **Outlier Detection**: Multiple treatment strategies (flag, interpolate, winsorize)
- **Feature Engineering**: YoY/MoM growth, rolling averages
- **Data Quality**: Comprehensive validation and reporting

### Analysis & Forecasting
- **Correlation Analysis**: Cross-country retail trend relationships
- **Time Series Decomposition**: Trend, seasonal, and residual components
- **Forecasting Models**: Prophet and ARIMA with backtesting
- **Anomaly Detection**: Statistical outlier identification

### Interactive Dashboard
- **Real-time Visualizations**: Plotly charts with dual-axis support
- **Dynamic Filtering**: Country, date range, and metric selection
- **Export Functionality**: Download data in CSV/Excel/Parquet
- **Performance Metrics**: Data quality scores and forecast accuracy

## 🤖 AI-Native Development

This project showcases AI-native development practices:

- **CLAUDE.md**: Comprehensive context file for AI assistance
- **Instruction Files**: Module-specific AI instructions
- **Specification Documents**: Detailed feature specifications
- **Milestone-Based**: Structured development approach

## 📊 Sample Insights

The dashboard reveals interesting patterns:
- UK retail shows more stable growth with lower volatility
- US retail demonstrates higher absolute values but more variation
- Strong correlation (r=0.717) between UK and US retail trends
- UK trends lead US by approximately 1 month

## 🧪 Testing

```bash
# Run unit tests
pytest tests/

# Run with coverage
pytest --cov=./ --cov-report=html
```

## 📚 Documentation

- [Architecture Overview](docs/architecture.md)
- [Data Sources](docs/data-sources.md)
- [Data Schema](docs/schema.md)
- [Forecasting Methods](docs/forecasting-methods.md)

## 🛠️ Technologies

- **Data Processing**: Pandas, NumPy, PyArrow
- **Visualization**: Streamlit, Plotly, Matplotlib
- **Forecasting**: Prophet, statsmodels
- **Testing**: pytest, coverage
- **Development**: AI-native with Claude

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- UK Office for National Statistics for retail sales data
- US Census Bureau for MRTS data
- Developed using Claude AI assistant with AI-native practices

## 📧 Contact

Jason Leinart - [GitHub](https://github.com/jasonleinart)

Project Link: [https://github.com/jasonleinart/us-uk-retail-sales-analysis](https://github.com/jasonleinart/us-uk-retail-sales-analysis)

---

*This project demonstrates professional data engineering, business intelligence, and AI-native development capabilities.*