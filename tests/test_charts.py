"""Unit tests for charting script data transformations."""
import sys
import os
import pytest
import pandas as pd
import numpy as np
from io import StringIO

# We test the data transformation logic that the charting scripts perform,
# without actually rendering plots.


@pytest.fixture
def sample_csv_data():
    """Create sample CSV data mimicking nics-firearm-background-checks.csv."""
    rows = []
    # Generate 40 months of data (more than 36 to test the 36-month filter)
    for year in [2020, 2021, 2022, 2023]:
        for month_num in range(1, 13):
            if year == 2023 and month_num > 2:
                break
            month_str = f"{year}-{month_num:02d}"
            for state in ["Alabama", "Alaska", "Arizona"]:
                rows.append({
                    "month": month_str,
                    "state": state,
                    "totals": 1000 + month_num * 10,
                })
    return pd.DataFrame(rows)


class TestChartTotalChecks36Months:
    """Tests for data transformations in chart-total-checks-36-months.py."""

    def test_month_dt_assignment(self, sample_csv_data):
        """Test that month_dt column is correctly created."""
        df = sample_csv_data.assign(
            month_dt=lambda df: pd.to_datetime(df["month"], format="%Y-%m")
        )
        assert "month_dt" in df.columns
        assert df["month_dt"].dtype == "datetime64[ns]"

    def test_year_int_extraction(self, sample_csv_data):
        """Test year extraction from month string."""
        df = sample_csv_data.copy()
        df["year_int"] = df["month"].apply(lambda x: int(x.split("-")[0]))
        assert df["year_int"].min() == 2020
        assert df["year_int"].max() == 2023

    def test_month_int_extraction(self, sample_csv_data):
        """Test month extraction from month string."""
        df = sample_csv_data.copy()
        df["month_int"] = df["month"].apply(lambda x: int(x.split("-")[1]))
        assert df["month_int"].min() == 1
        assert df["month_int"].max() == 12

    def test_36_month_filter(self, sample_csv_data):
        """Test that the 36-month filter correctly limits data.

        The actual script expects data sorted with latest month first
        (iloc[0] is the latest). This test mimics that ordering.
        """
        # Sort descending to match actual data ordering (latest first)
        df = sample_csv_data.sort_values("month", ascending=False).reset_index(drop=True)
        df["year_int"] = df["month"].apply(lambda x: int(x.split("-")[0]))
        df["month_int"] = df["month"].apply(lambda x: int(x.split("-")[1]))

        latest_month_count = (
            df.iloc[0].pipe(lambda x: x["month_int"] + (x["year_int"] * 12))
        )

        filtered = df.loc[
            lambda df: (df["month_int"] + (df["year_int"] * 12))
            > (latest_month_count - 12 * 3)
        ]

        # All months should be within last 36 months of the latest
        unique_months = filtered["month"].unique()
        assert len(unique_months) <= 36
        # The latest month should be included
        assert df["month"].iloc[0] in unique_months

    def test_groupby_totals(self, sample_csv_data):
        """Test groupby month_dt and sum of totals."""
        df = sample_csv_data.assign(
            month_dt=lambda df: pd.to_datetime(df["month"], format="%Y-%m")
        )
        totals = df.groupby("month_dt")["totals"].sum()
        # Each month has 3 states, so sum should be 3x individual total
        first_month_total = totals.iloc[0]
        assert first_month_total == 3 * (1000 + 1 * 10)  # 3 states * (1000 + 10)


class TestChartTotalChecksAll:
    """Tests for data transformations in chart-total-checks-all.py."""

    def test_month_dt_parsing(self, sample_csv_data):
        """Test month datetime parsing for all-time chart."""
        df = sample_csv_data.assign(
            month_dt=lambda df: pd.to_datetime(df["month"], format="%Y-%m")
        )
        assert df["month_dt"].iloc[0] == pd.Timestamp("2020-01-01")

    def test_groupby_sums_all_states(self, sample_csv_data):
        """Test that groupby sums totals across all states."""
        df = sample_csv_data.assign(
            month_dt=lambda df: pd.to_datetime(df["month"], format="%Y-%m")
        )
        totals = df.groupby("month_dt")["totals"].sum()
        # Should have one entry per unique month
        unique_months = sample_csv_data["month"].nunique()
        assert len(totals) == unique_months

    def test_totals_are_positive(self, sample_csv_data):
        """Test all totals are positive after groupby."""
        df = sample_csv_data.assign(
            month_dt=lambda df: pd.to_datetime(df["month"], format="%Y-%m")
        )
        totals = df.groupby("month_dt")["totals"].sum()
        assert (totals > 0).all()

    def test_chronological_order(self, sample_csv_data):
        """Test that grouped data maintains chronological order."""
        df = sample_csv_data.assign(
            month_dt=lambda df: pd.to_datetime(df["month"], format="%Y-%m")
        )
        totals = df.groupby("month_dt")["totals"].sum()
        dates = totals.index.tolist()
        assert dates == sorted(dates)
