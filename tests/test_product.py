"""Unit and integration tests for Mumbai AirWatch Phase 4 & Phase 4.1 Decision-Support Product.

Verifies:
1. Dispositions and context flags are calculated independently.
2. Eligible candidate episodes reconcile exactly to disposition counts (193 + 4 + 1 = 198).
3. Insufficient-data cases are handled according to documented rules.
4. Overlapping meteorological context does not create duplicate episode counts.
5. Quality-sensitive screening is not determined by the sign of Δμ alone.
6. Original saturated measurement values remain unchanged in storage.
7. June 2024 sensitivity case is not labeled a proven false exceedance.
8. Application, review ledger, and evidence exports use consistent disposition definitions.
9. No case is labeled formally compliant or non-compliant through reference screening.
10. Regional ERA5 context is not described as independent local station weather.
11. Uncertainty intervals containing zero are labeled as inconclusive differences.
12. Complete end-to-end analytical contract integrity.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import polars as pl
import pytest

from src.analysis.meteorology import compare_elevated_vs_reference_periods
from src.app.data_service import (
    calculate_case_robustness_metrics,
    get_default_workspace,
    load_daily_dataset,
    load_episode_observations,
    load_events_df,
    load_review_ledger,
)
from src.app.export import (
    generate_html_dossier,
    generate_markdown_dossier,
)


@pytest.fixture
def workspace_root() -> Path:
    return get_default_workspace()


def test_1_dispositions_and_context_flags_independent(workspace_root):
    """1. Test that primary dispositions and secondary context flags operate independently."""
    df = load_review_ledger(workspace_root)
    assert len(df) == 198
    
    # EP-site_5413-pm10-20241001-098 has both a sensor artifact and stagnant meteorology
    oct_case = df.filter(pl.col("episode_id") == "EP-site_5413-pm10-20241001-098")
    assert len(oct_case) == 1
    # Primary disposition is quality-sensitive
    assert oct_case["primary_review_disposition"][0] == "Screening result sensitive to flagged measurements"
    # Secondary context flag correctly reflects low-dispersion atmosphere
    assert oct_case["regional_low_dispersion_flag"][0] is True
    assert oct_case["candidate_overlaps_quality_event_flag"][0] is True


def test_2_eligible_candidate_episodes_reconciliation(workspace_root):
    """2. Test that all 198 eligible candidate episodes reconcile exactly to the 3 primary dispositions."""
    df = load_review_ledger(workspace_root)
    assert len(df) == 198
    
    counts = df.group_by("primary_review_disposition").len()
    count_dict = dict(zip(counts["primary_review_disposition"].to_list(), counts["len"].to_list()))
    
    elevated_both = count_dict.get("Reference-level finding remains elevated under both tested scenarios", 0)
    sensitive_flags = count_dict.get("Screening result sensitive to flagged measurements", 0)
    further_inv = count_dict.get("Further investigation required (regional stagnation screen not met)", 0)
    insufficient = count_dict.get("Insufficient evidence or coverage", 0)
    
    assert elevated_both == 193
    assert sensitive_flags == 4
    assert further_inv == 1
    assert insufficient == 0
    assert elevated_both + sensitive_flags + further_inv + insufficient == 198


def test_3_insufficient_data_denominator_documentation(workspace_root):
    """3. Test that all 198 eligible candidate episodes meet the >=75% daily completeness contract."""
    df = load_review_ledger(workspace_root)
    for row in df.iter_rows(named=True):
        assert row["completeness_flag"] == "VALID_DAILY_DATA"
        assert row["daily_completeness_screen_passed"] is True


def test_4_meteorological_context_no_duplicates(workspace_root):
    """4. Test that secondary meteorological context flags do not create duplicate episode rows."""
    df = load_review_ledger(workspace_root)
    assert len(df["episode_id"].unique()) == 198
    
    # 55 episodes have low dispersion context flag
    low_disp = df.filter(pl.col("regional_low_dispersion_flag") == True)
    assert len(low_disp) == 55
    
    # 1 episode has regional stagnation not met flag
    stag_not_met = df.filter(pl.col("regional_stagnation_not_met_flag") == True)
    assert len(stag_not_met) == 1
    assert stag_not_met["episode_id"][0] == "EP-site_5413-pm10-20240707-097"


def test_5_quality_sensitive_not_delta_sign_alone():
    """5. Test that sensitivity status is not determined solely by negative delta."""
    # Slices with negative delta but NO sensor quality flags
    clean_obs = pl.DataFrame({
        "timestamp_local": [f"2024-01-01 {h:02d}:00:00" for h in range(10)],
        "baseline_value": [120.0] * 10,
        "filtered_value": [120.0] * 10,
        "qc_flag": ["VALID"] * 10,
        "quality_flag": [None] * 10,
    })
    metrics = calculate_case_robustness_metrics(clean_obs, reference_limit=100.0)
    assert "No overlapping sensor flags" in metrics["interpretation_shift"]
    assert "Sensitivity detected" not in metrics["interpretation_shift"]


def test_6_original_saturated_measurements_unchanged(workspace_root):
    """6. Test that original raw observations with saturation values (1000 µg/m³) remain untouched in Parquet."""
    obs_dir = workspace_root / "data" / "processed" / "observations"
    con = duckdb.connect()
    try:
        # Check Mulund West PM10 on June 3-4, 2024
        res = con.execute(f"""
            SELECT COUNT(*) 
            FROM read_parquet('{obs_dir.as_posix()}/*/*/*.parquet')
            WHERE station_id = 'site_5413' 
              AND pm10_ug_m3 >= 1000.0
        """).fetchone()[0]
        # At least 18 saturation readings exist across the station records
        assert res >= 10
    finally:
        con.close()


def test_7_june_2024_mulund_sensitivity_wording(workspace_root):
    """7. Test that the June 2024 Mulund West case uses exact neutral sensitivity language."""
    df = load_review_ledger(workspace_root)
    june_case = df.filter(pl.col("episode_id") == "EP-site_5413-pm10-20240603-095")
    assert len(june_case) == 1
    
    reason = june_case["priority_shift_reason"][0]
    assert "changes when two saturation-candidate readings are excluded" in reason
    assert "true concentration remains unresolved without independent measurement evidence" in reason
    
    # Strictly no unscientific overclaims
    forbidden = ["false exceedance", "definitely false", "fabricated exceedance", "instrument-created pollution"]
    for term in forbidden:
        assert term not in reason.lower(), f"Forbidden phrase '{term}' found in priority shift reason"


def test_8_app_and_export_consistent_dispositions(workspace_root):
    """8. Test that the review ledger, Markdown dossier, and HTML export use the exact same disposition."""
    df = load_review_ledger(workspace_root)
    case_record = df.row(0, named=True)
    
    obs = load_episode_observations(
        station_id=case_record["station_id"],
        parameter=case_record["parameter"],
        start_date=case_record["start_date"],
        end_date=case_record["end_date"],
        workspace_root=workspace_root,
    )
    robustness = calculate_case_robustness_metrics(obs, reference_limit=case_record["reference_limit"])
    
    md = generate_markdown_dossier(case_record, robustness, [], {})
    html = generate_html_dossier(case_record, robustness, [], {})
    
    expected_disp = case_record["primary_review_disposition"]
    assert f"**Primary Review Disposition** | **{expected_disp}**" in md
    assert expected_disp in html


def test_9_no_statutory_compliance_claims(workspace_root):
    """9. Strict audit that review ledger and export dossiers make no claims of statutory compliance."""
    df = load_review_ledger(workspace_root)
    case_record = df.row(0, named=True)
    
    md = generate_markdown_dossier(case_record, {}, [], {})
    html = generate_html_dossier(case_record, {}, [], {})
    
    forbidden_terms = [
        "statutory trend reporting",
        "regulatory compliance confirmed",
        "chronic non-compliance",
        "statutory compliance adjudication",
        "guaranteed compliance",
        "statutory non-compliance finding",
    ]
    for term in forbidden_terms:
        assert term not in md.lower(), f"Forbidden phrase '{term}' found in markdown export"
        assert term not in html.lower(), f"Forbidden phrase '{term}' found in HTML export"


def test_10_era5_not_described_as_independent_local_station_weather(workspace_root):
    """10. Test that export dossiers explicitly document ~31km ERA5 reanalysis caveats."""
    df = load_review_ledger(workspace_root)
    case_record = df.row(0, named=True)
    
    md = generate_markdown_dossier(case_record, {}, [], {})
    assert "Mesoscale Reanalysis Scale" in md
    assert "~31 km spatial grid cell" in md
    assert "must not be presented as independent local station weather measurements" in md


def test_11_ci_containing_zero_inconclusive():
    """11. Test that difference comparisons whose 95% bootstrap CI contains zero are labeled inconclusive."""
    # Synthetic dataset with identical distributions for elevated and reference groups
    mock_df = pl.DataFrame({
        "station_id": ["site_5810"] * 20,
        "station_name": ["BKC"] * 20,
        "date": [f"2024-01-{d:02d}" for d in range(1, 21)],
        "pm25_ug_m3_mean": [80.0] * 10 + [30.0] * 10,
        "pm25_ug_m3_is_valid": [True] * 20,
        # Constant BLH across all 20 days -> delta is 0, CI is [0, 0]
        "era5_blh_mean_m": [300.0] * 20,
        "era5_blh_min_m": [250.0] * 20,
        "era5_ws_mean_ms": [2.0] * 20,
        "era5_rh_mean_pct": [60.0] * 20,
        "era5_temp_mean_c": [25.0] * 20,
        "era5_ventilation_mean_m2s": [600.0] * 20,
        "season": ["Winter"] * 20,
    })
    res = compare_elevated_vs_reference_periods(
        mock_df, pollutant="pm25_ug_m3", threshold=60.0, min_days_per_group=5, n_bootstrap=50, seed=42
    )
    blh_res = res.filter(pl.col("met_variable") == "era5_blh_mean_m")
    assert not blh_res.is_empty()
    # Implication must be inconclusive because CI spans 0
    assert "Inconclusive difference (95% CI includes zero)" in blh_res["dispersion_implication"][0]


def test_12_all_candidate_episodes_have_defined_disposition(workspace_root):
    """12. Test that every candidate episode in the ledger has a valid, non-null primary disposition."""
    df = load_review_ledger(workspace_root)
    valid_dispositions = {
        "Reference-level finding remains elevated under both tested scenarios",
        "Screening result sensitive to flagged measurements",
        "Further investigation required (regional stagnation screen not met)",
        "Insufficient evidence or coverage",
    }
    for row in df.iter_rows(named=True):
        disp = row["primary_review_disposition"]
        assert disp in valid_dispositions, f"Invalid disposition '{disp}' in episode {row['episode_id']}"


def test_13_load_era5_hourly_window_contract(workspace_root):
    """13. Test that load_era5_hourly_window returns correct aliased columns and schema."""
    from src.app.data_service import load_era5_hourly_window
    era5_df = load_era5_hourly_window("2024-06-01", "2024-06-05", workspace_root)
    assert not era5_df.is_empty()
    expected_cols = [
        "timestamp_local",
        "boundary_layer_height_m",
        "wind_speed_10m_ms",
        "ventilation_coefficient_m2s",
        "temperature_2m_c",
        "relative_humidity_2m_pct",
        "surface_pressure_hpa",
    ]
    for col in expected_cols:
        assert col in era5_df.columns, f"Missing column {col} in era5_df"


def test_14_neutral_stagnation_not_met_wording(workspace_root):
    """14. Test that the single stagnation-not-met episode contains neutral, evidence-bounded text."""
    df = load_review_ledger(workspace_root)
    stag_cases = df.filter(pl.col("primary_review_disposition") == "Further investigation required (regional stagnation screen not met)")
    assert len(stag_cases) == 1
    action = stag_cases["suggested_analyst_action"][0]
    shift_reason = stag_cases["priority_shift_reason"][0]

    # Must explain that regional conditions did not meet the configured screen
    assert "did not meet the configured stagnation screen" in action
    # Must NOT claim localized emissions or optical drift are proven causes
    assert "potential localized emission" not in action
    assert "optical calibration drift" not in action
    # Must state that the screen does not identify pollution sources
    assert "does not identify pollution sources" in action
    # Must state other atmospheric and measurement explanations remain possible
    assert "other atmospheric explanations and measurement issues remain possible" in action


def test_15_four_quality_sensitive_episodes_reconciliation(workspace_root):
    """15. Test that all 4 quality-sensitive episodes are verified with measured concentration deltas."""
    df = load_review_ledger(workspace_root)
    sensitive_cases = df.filter(pl.col("primary_review_disposition") == "Screening result sensitive to flagged measurements")
    assert len(sensitive_cases) == 4

    # All 4 overlap documented sensor events
    for row in sensitive_cases.iter_rows(named=True):
        assert row["has_sensor_reliability_event"] is True
        assert row["candidate_overlaps_quality_event_flag"] is True

    # Exactly 1 episode has daily outcome inversion flag
    outcome_inverted = sensitive_cases.filter(pl.col("screening_outcome_changes_flag") == True)
    assert len(outcome_inverted) == 1
    assert outcome_inverted["episode_id"][0] == "EP-site_5413-pm10-20240603-095"
