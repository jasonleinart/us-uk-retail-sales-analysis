# Dashboard Services Package
"""
Data services layer for the UK vs US Retail Intelligence Dashboard
Provides centralized data access, caching, and integration services.
"""

__version__ = "1.0.0"
__author__ = "AI Business Intelligence Assistant"

from .data_service import RetailDataService, DataQualityService
from .forecast_service import ForecastDataService
from .cache_manager import CacheManager

__all__ = [
    'RetailDataService',
    'DataQualityService', 
    'ForecastDataService',
    'CacheManager'
]