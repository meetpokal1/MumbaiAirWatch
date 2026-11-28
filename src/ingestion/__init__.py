"""Mumbai AirWatch — Ingestion Module."""
from src.ingestion.loader import (
    AirWatchLoader,
    LoaderConfig,
    IngestionReport,
    MalformedRowError,
    ChecksumMismatchError,
    CURATED_OBSERVATION_COLUMNS,
    DEAD_CHANNELS,
)

DATA_CONTRACT_COLUMNS = CURATED_OBSERVATION_COLUMNS

__all__ = [
    "AirWatchLoader",
    "LoaderConfig",
    "IngestionReport",
    "MalformedRowError",
    "ChecksumMismatchError",
    "DATA_CONTRACT_COLUMNS",
    "CURATED_OBSERVATION_COLUMNS",
    "DEAD_CHANNELS",
]
