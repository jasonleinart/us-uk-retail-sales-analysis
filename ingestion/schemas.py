"""
Data validation schemas using Pandera.

Defines schemas for raw and processed data validation according to
the contracts in docs/schema.md.
"""

from typing import Optional

import pandera as pa
from pandera.typing import Series


class RawUKONSSchema(pa.DataFrameModel):
    """
    Schema for raw UK ONS Retail Sales data.
    
    Corresponds to section 1.1 in docs/schema.md.
    """
    
    source_file: Series[str] = pa.Field(nullable=False, description="Filename the row came from")
    series_id: Series[str] = pa.Field(nullable=False, description="ONS series code")
    series_name: Series[str] = pa.Field(nullable=False, description="Human-readable series label")
    period: Series[str] = pa.Field(
        nullable=False, 
        regex=r"^\d{4}-\d{2}-01$",
        description="First day of month (YYYY-MM-01)"
    )
    value: Series[float] = pa.Field(nullable=False, description="Reported index/value")
    sa_flag: Series[str] = pa.Field(
        nullable=False,
        isin=["S", "N"],
        description="Seasonal adjustment indicator: S or N"
    )
    unit: Series[str] = pa.Field(nullable=False, description="Unit or index base")
    category_code: Optional[Series[str]] = pa.Field(nullable=True, description="ONS category code")
    category_name: Optional[Series[str]] = pa.Field(nullable=True, description="Category label")
    download_ts: Series[str] = pa.Field(nullable=False, description="Ingestion timestamp (UTC)")
    checksum: Series[str] = pa.Field(
        nullable=False,
        regex=r"^[a-f0-9]{64}$",
        description="SHA256 file checksum"
    )
    
    class Config:
        """Pandera configuration."""
        
        name = "raw_uk_ons"
        strict = True
        coerce = False
        
    @pa.check("period")
    def check_period_format(cls, series: Series[str]) -> bool:
        """Validate period is normalized to first day of month."""
        return series.str.endswith("-01").all()
    
    @pa.check("value")
    def check_value_range(cls, series: Series[float]) -> bool:
        """Validate values are positive."""
        return (series > 0).all()
    
    @pa.dataframe_check
    def check_no_duplicates(cls, df: pa.typing.DataFrame) -> bool:
        """Check no duplicate (series_id, period) within source_file."""
        grouped = df.groupby("source_file")
        for _, group in grouped:
            if group.duplicated(subset=["series_id", "period"]).any():
                return False
        return True


class RawUSMRTSSchema(pa.DataFrameModel):
    """
    Schema for raw US Census MRTS data.
    
    Corresponds to section 1.2 in docs/schema.md.
    """
    
    source_file: Series[str] = pa.Field(nullable=False, description="Filename or API capture name")
    series_id: Series[str] = pa.Field(nullable=False, description="Census series identifier")
    series_name: Series[str] = pa.Field(nullable=False, description="Human-readable series label")
    period: Series[str] = pa.Field(
        nullable=False,
        regex=r"^\d{4}-\d{2}-01$",
        description="First day of month (YYYY-MM-01)"
    )
    value: Series[float] = pa.Field(nullable=False, description="Reported value")
    sa_flag: Series[str] = pa.Field(
        nullable=False,
        isin=["S", "N"],
        description="Seasonal adjustment indicator"
    )
    unit: Series[str] = pa.Field(nullable=False, description="Unit (e.g., USD_millions)")
    category_code: Optional[Series[str]] = pa.Field(nullable=True, description="NAICS code")
    category_name: Optional[Series[str]] = pa.Field(nullable=True, description="Category label")
    download_ts: Series[str] = pa.Field(nullable=False, description="Ingestion timestamp")
    api_params: Series[str] = pa.Field(nullable=False, description="JSON-serialized API params")
    checksum: Series[str] = pa.Field(
        nullable=False,
        regex=r"^[a-f0-9]{64}$",
        description="Response checksum"
    )
    
    class Config:
        """Pandera configuration."""
        
        name = "raw_us_mrts"
        strict = True
        coerce = False