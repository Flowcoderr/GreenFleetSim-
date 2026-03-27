"""
GreenFleetSim – CSV Data Loader
=================================
Parses uploaded Kaggle CSV files with field validation.
Extracts shipment data and unique city lists for geocoding.
"""

import logging
import pandas as pd
import io

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import DEFAULT_TRAFFIC_LEVEL

logger = logging.getLogger(__name__)

# Expected CSV columns (flexible – handles partial matches)
EXPECTED_COLUMNS = {
    "origin_city", "destination_city", "shipment_weight",
    "traffic_level", "delivery_priority",
}

# Column aliases for flexible matching
COLUMN_ALIASES = {
    "origin": "origin_city",
    "source": "origin_city",
    "from": "origin_city",
    "from_city": "origin_city",
    "source_city": "origin_city",
    "destination": "destination_city",
    "dest": "destination_city",
    "to": "destination_city",
    "to_city": "destination_city",
    "dest_city": "destination_city",
    "weight": "shipment_weight",
    "load": "shipment_weight",
    "shipment_weight_kg": "shipment_weight",
    "weight_kg": "shipment_weight",
    "traffic": "traffic_level",
    "congestion": "traffic_level",
    "priority": "delivery_priority",
}

# Default values for missing fields
DEFAULTS = {
    "shipment_weight": 100.0,
    "traffic_level": DEFAULT_TRAFFIC_LEVEL,
    "delivery_priority": "medium",
}


class CSVLoader:
    """
    Robust CSV parser for Kaggle logistics datasets.

    Features:
    - Flexible column name matching via aliases
    - Missing value handling with sensible defaults
    - Data type validation and coercion
    - Unique city extraction
    """

    def __init__(self):
        self.warnings = []
        self.raw_df = None

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize column names using alias mapping.

        Args:
            df: Raw DataFrame

        Returns:
            DataFrame with standardized column names
        """
        # Lowercase and strip
        df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

        # Apply aliases
        rename_map = {}
        for col in df.columns:
            if col in COLUMN_ALIASES:
                rename_map[col] = COLUMN_ALIASES[col]

        if rename_map:
            df = df.rename(columns=rename_map)
            logger.info(f"Column aliases applied: {rename_map}")

        return df

    def _validate_and_fill(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Validate data types and fill missing values.

        Args:
            df: Normalized DataFrame

        Returns:
            Validated DataFrame
        """
        # Check for required columns
        if "origin_city" not in df.columns and "destination_city" not in df.columns:
            raise ValueError(
                "CSV must contain at least 'origin_city' or 'destination_city' columns. "
                f"Found columns: {list(df.columns)}"
            )

        # Fill missing columns with defaults
        for col, default in DEFAULTS.items():
            if col not in df.columns:
                df[col] = default
                self.warnings.append(f"Column '{col}' not found, using default: {default}")

        # Handle missing values
        if "origin_city" in df.columns:
            missing_origin = df["origin_city"].isna().sum()
            if missing_origin > 0:
                df = df.dropna(subset=["origin_city"])
                self.warnings.append(f"Dropped {missing_origin} rows with missing origin_city")

        if "destination_city" in df.columns:
            missing_dest = df["destination_city"].isna().sum()
            if missing_dest > 0:
                df = df.dropna(subset=["destination_city"])
                self.warnings.append(f"Dropped {missing_dest} rows with missing destination_city")

        # Coerce types
        if "shipment_weight" in df.columns:
            df["shipment_weight"] = pd.to_numeric(
                df["shipment_weight"], errors="coerce"
            ).fillna(DEFAULTS["shipment_weight"])

        if "traffic_level" in df.columns:
            df["traffic_level"] = (
                df["traffic_level"]
                .astype(str)
                .str.strip()
                .str.lower()
                .replace("nan", DEFAULTS["traffic_level"])
            )

        if "delivery_priority" in df.columns:
            df["delivery_priority"] = (
                df["delivery_priority"]
                .astype(str)
                .str.strip()
                .str.lower()
                .replace("nan", DEFAULTS["delivery_priority"])
            )

        # Clean city names
        for col in ["origin_city", "destination_city"]:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip().str.title()

        return df

    def load_csv(self, file_content: str | bytes | io.IOBase) -> pd.DataFrame:
        """
        Load and validate CSV content.

        Args:
            file_content: CSV string, bytes, or file-like object

        Returns:
            Validated DataFrame

        Raises:
            ValueError: If CSV is invalid or missing required columns
        """
        self.warnings = []

        try:
            if isinstance(file_content, bytes):
                df = pd.read_csv(io.BytesIO(file_content))
            elif isinstance(file_content, str):
                if os.path.isfile(file_content):
                    df = pd.read_csv(file_content)
                else:
                    df = pd.read_csv(io.StringIO(file_content))
            else:
                df = pd.read_csv(file_content)
        except Exception as e:
            raise ValueError(f"Failed to parse CSV: {e}")

        if df.empty:
            raise ValueError("CSV file is empty")

        self.raw_df = df.copy()
        logger.info(f"Loaded CSV: {len(df)} rows, {len(df.columns)} columns")

        # Normalize and validate
        df = self._normalize_columns(df)
        df = self._validate_and_fill(df)

        logger.info(f"After validation: {len(df)} rows")
        if self.warnings:
            for w in self.warnings:
                logger.warning(f"CSV Warning: {w}")

        return df

    def extract_unique_cities(self, df: pd.DataFrame) -> list[str]:
        """
        Extract unique city names from origin and destination columns.

        Args:
            df: Validated DataFrame

        Returns:
            Sorted list of unique city names
        """
        cities = set()

        if "origin_city" in df.columns:
            cities.update(df["origin_city"].dropna().unique())

        if "destination_city" in df.columns:
            cities.update(df["destination_city"].dropna().unique())

        unique = sorted(list(cities))
        logger.info(f"Extracted {len(unique)} unique cities: {unique}")
        return unique

    def extract_shipments(self, df: pd.DataFrame) -> list[dict]:
        """
        Convert DataFrame rows to shipment dicts.

        Args:
            df: Validated DataFrame

        Returns:
            List of shipment dicts
        """
        shipments = []
        for _, row in df.iterrows():
            shipment = {
                "origin_city": row.get("origin_city", ""),
                "destination_city": row.get("destination_city", ""),
                "shipment_weight": float(row.get("shipment_weight", DEFAULTS["shipment_weight"])),
                "traffic_level": str(row.get("traffic_level", DEFAULTS["traffic_level"])),
                "delivery_priority": str(row.get("delivery_priority", DEFAULTS["delivery_priority"])),
            }
            shipments.append(shipment)

        return shipments

    def get_summary(self, df: pd.DataFrame) -> dict:
        """
        Generate CSV data summary for logging/display.

        Args:
            df: Validated DataFrame

        Returns:
            Summary dict
        """
        return {
            "total_shipments": len(df),
            "unique_origins": df["origin_city"].nunique() if "origin_city" in df.columns else 0,
            "unique_destinations": df["destination_city"].nunique() if "destination_city" in df.columns else 0,
            "total_weight_kg": float(df["shipment_weight"].sum()) if "shipment_weight" in df.columns else 0,
            "avg_weight_kg": float(df["shipment_weight"].mean()) if "shipment_weight" in df.columns else 0,
            "traffic_distribution": (
                df["traffic_level"].value_counts().to_dict()
                if "traffic_level" in df.columns else {}
            ),
            "warnings": self.warnings,
        }
