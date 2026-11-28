"""Mumbai AirWatch — Quality-Aware Analytical Package.

Modules:
- coverage: Temporal coverage and missingness profiling.
- aggregation: Completeness-enforced hourly and daily aggregations.
- quality_sensitivity: Scenarios A (baseline), B (sensor reliability filtered), C (pairwise filtered).
- episodes: NAAQS reference screening and consecutive high-pollution episode tracking.
- pollution_patterns: Diurnal, seasonal, and meteorological relationship analysis.
- reporting: End-to-end orchestration, data export, and figure generation.
"""

from __future__ import annotations

__version__ = "1.0.0"
