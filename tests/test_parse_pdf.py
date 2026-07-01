"""Unit tests for scripts/parse-pdf.py."""
import sys
import os
import pytest
import pandas as pd
import numpy as np
from unittest.mock import MagicMock, patch

# Add scripts directory to path so we can import the module
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

# Import using importlib since the module name contains a hyphen
import importlib.util

spec = importlib.util.spec_from_file_location(
    "parse_pdf",
    os.path.join(os.path.dirname(__file__), "..", "scripts", "parse-pdf.py"),
)
parse_pdf_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parse_pdf_mod)

parse_month = parse_pdf_mod.parse_month
validate_data = parse_pdf_mod.validate_data
parse_value = parse_pdf_mod.parse_value
parse_page = parse_pdf_mod.parse_page
parse_pdf = parse_pdf_mod.parse_pdf
COLUMNS = parse_pdf_mod.COLUMNS


class TestParseMonth:
    """Tests for parse_month function."""

    def test_standard_month(self):
        assert parse_month("January - 2020") == "2020-01"

    def test_december(self):
        assert parse_month("December - 2019") == "2019-12"

    def test_single_digit_month(self):
        assert parse_month("March - 2005") == "2005-03"

    def test_november_1998_first_month(self):
        """The dataset starts from November 1998."""
        assert parse_month("November - 1998") == "1998-11"

    def test_february_2023_latest(self):
        """The dataset goes up to February 2023."""
        assert parse_month("February - 2023") == "2023-02"

    def test_invalid_month_raises(self):
        with pytest.raises(ValueError):
            parse_month("InvalidMonth - 2020")

    def test_wrong_format_raises(self):
        with pytest.raises(ValueError):
            parse_month("2020-01")

    def test_empty_string_raises(self):
        with pytest.raises(ValueError):
            parse_month("")


class TestParseValue:
    """Tests for parse_value function."""

    def test_simple_integer(self):
        assert parse_value("123") == 123

    def test_comma_separated(self):
        assert parse_value("1,234") == 1234

    def test_large_number(self):
        assert parse_value("1,234,567") == 1234567

    def test_zero(self):
        assert parse_value("0") == 0

    def test_empty_string_returns_none(self):
        assert parse_value("") is None

    def test_null_returns_none(self):
        assert parse_value(None) is None

    def test_nan_returns_none(self):
        assert parse_value(float("nan")) is None

    def test_single_digit(self):
        assert parse_value("5") == 5

    def test_no_commas_large(self):
        assert parse_value("999999") == 999999


class TestValidateData:
    """Tests for validate_data function."""

    def _make_valid_df(self):
        """Create a minimal valid DataFrame for testing."""
        numeric_cols = COLUMNS[2:]
        data = []
        # Row 1: Alabama
        row1 = {"month": "2020-01", "state": "Alabama"}
        for col in numeric_cols:
            row1[col] = 100
        data.append(row1)
        # Row 2: Alaska
        row2 = {"month": "2020-01", "state": "Alaska"}
        for col in numeric_cols:
            row2[col] = 200
        data.append(row2)
        # Totals row: sum of above
        totals_row = {"month": "2020-01", "state": "Totals"}
        for col in numeric_cols:
            totals_row[col] = 300
        data.append(totals_row)

        df = pd.DataFrame(data)
        # Fix horizontal totals: totals column should be sum of other numeric cols
        # Each row has the same value in every numeric column, so totals = value * (len(numeric_cols) - 1)
        # Actually, totals is one of the numeric columns. For h_colsum == h_total * 2:
        # h_colsum = sum of all numeric cols including totals = N * value
        # h_total = value
        # We need N * value == value * 2, so N == 2
        # That means we need only 2 numeric columns total (including totals).
        # Let's rebuild with correct math.
        # validate_data checks: v_colsum == v_total * 2 and h_colsum == h_total * 2
        # v_total is the last row (Totals), v_colsum is sum of all rows
        # For v: sum_all = total_row_val + other_rows_sum = total_row_val * 2
        #   => other_rows_sum == total_row_val
        # For h: sum of all numeric cols in a row = 2 * totals_col_value
        #   => sum of non-totals numeric cols = totals_col_value
        # So if we have 24 non-totals numeric columns and each has value X,
        # then totals should be 24 * X
        non_totals_cols = [c for c in numeric_cols if c != "totals"]
        n_cols = len(non_totals_cols)

        data = []
        # Row 1
        row1 = {"month": "2020-01", "state": "Alabama"}
        for col in non_totals_cols:
            row1[col] = 10
        row1["totals"] = 10 * n_cols
        data.append(row1)
        # Row 2
        row2 = {"month": "2020-01", "state": "Alaska"}
        for col in non_totals_cols:
            row2[col] = 20
        row2["totals"] = 20 * n_cols
        data.append(row2)
        # Totals row
        totals_row = {"month": "2020-01", "state": "Totals"}
        for col in non_totals_cols:
            totals_row[col] = 30  # 10 + 20
        totals_row["totals"] = 30 * n_cols
        data.append(totals_row)

        df = pd.DataFrame(data, columns=COLUMNS)
        return df

    def test_valid_data_passes(self):
        """validate_data should not raise for valid data."""
        df = self._make_valid_df()
        validate_data(df)  # Should not raise

    def test_empty_data_raises(self):
        """validate_data should raise for empty DataFrame."""
        df = pd.DataFrame(columns=COLUMNS)
        with pytest.raises(Exception, match="No data found"):
            validate_data(df)

    def test_vertical_totals_mismatch_raises(self):
        """validate_data should raise when vertical totals don't match."""
        df = self._make_valid_df()
        # Corrupt a vertical total
        df.loc[df.index[-1], "permit"] = 999
        with pytest.raises(Exception, match="Vertical totals don't match"):
            validate_data(df)

    def test_horizontal_totals_mismatch_raises(self):
        """validate_data should raise when horizontal totals don't match."""
        df = self._make_valid_df()
        # Corrupt a single non-totals value in row 0 while keeping vertical
        # totals consistent. This makes horizontal totals fail for that row.
        df.loc[0, "permit"] = 11  # was 10
        df.loc[df.index[-1], "permit"] = 31  # was 30, keeps vertical sum correct
        with pytest.raises(Exception, match="Horizontal totals don't match"):
            validate_data(df)


class TestParsePage:
    """Tests for parse_page function."""

    def test_returns_none_when_no_red_chars(self):
        """Pages without red month text should return None."""
        mock_page = MagicMock()
        mock_page.chars = [
            {"non_stroking_color": (0, 0, 0), "text": "X", "x0": 0, "top": 0}
        ]
        result = parse_page(mock_page)
        assert result is None

    def test_returns_none_for_empty_chars(self):
        """Pages with no chars at all should return None."""
        mock_page = MagicMock()
        mock_page.chars = []
        result = parse_page(mock_page)
        assert result is None


class TestParsePdf:
    """Tests for parse_pdf function."""

    def test_filters_out_totals_rows(self):
        """parse_pdf should exclude rows where state == 'Totals'."""
        # Create two mock DataFrames that parse_page would return
        non_totals_cols = [c for c in COLUMNS[2:] if c != "totals"]
        n_cols = len(non_totals_cols)

        rows = []
        for state in ["Alabama", "Alaska", "Totals"]:
            row = {"month": "2020-01", "state": state}
            for col in non_totals_cols:
                row[col] = 10
            row["totals"] = 10 * n_cols
            rows.append(row)

        df = pd.DataFrame(rows, columns=COLUMNS)

        mock_pdf = MagicMock()
        mock_page = MagicMock()
        mock_pdf.pages = [mock_page]

        with patch.object(parse_pdf_mod, "parse_page", return_value=df):
            result = parse_pdf(mock_pdf)

        assert "Totals" not in result["state"].values
        assert len(result) == 2

    def test_skips_none_pages(self):
        """parse_pdf should skip pages that return None."""
        non_totals_cols = [c for c in COLUMNS[2:] if c != "totals"]
        n_cols = len(non_totals_cols)

        row = {"month": "2020-01", "state": "Alabama"}
        for col in non_totals_cols:
            row[col] = 10
        row["totals"] = 10 * n_cols
        df = pd.DataFrame([row], columns=COLUMNS)

        mock_pdf = MagicMock()
        mock_pdf.pages = [MagicMock(), MagicMock(), MagicMock()]

        # First page returns None, second returns data, third returns None
        with patch.object(
            parse_pdf_mod, "parse_page", side_effect=[None, df, None]
        ):
            result = parse_pdf(mock_pdf)

        assert len(result) == 1
        assert result["state"].iloc[0] == "Alabama"

    def test_concatenates_multiple_pages(self):
        """parse_pdf should concatenate data from multiple pages."""
        non_totals_cols = [c for c in COLUMNS[2:] if c != "totals"]
        n_cols = len(non_totals_cols)

        def make_df(month, state):
            row = {"month": month, "state": state}
            for col in non_totals_cols:
                row[col] = 10
            row["totals"] = 10 * n_cols
            return pd.DataFrame([row], columns=COLUMNS)

        df1 = make_df("2020-01", "Alabama")
        df2 = make_df("2020-02", "Alaska")

        mock_pdf = MagicMock()
        mock_pdf.pages = [MagicMock(), MagicMock()]

        with patch.object(parse_pdf_mod, "parse_page", side_effect=[df1, df2]):
            result = parse_pdf(mock_pdf)

        assert len(result) == 2
        assert list(result["month"]) == ["2020-01", "2020-02"]

    def test_resets_index(self):
        """parse_pdf should reset the index after concatenation."""
        non_totals_cols = [c for c in COLUMNS[2:] if c != "totals"]
        n_cols = len(non_totals_cols)

        row = {"month": "2020-01", "state": "Alabama"}
        for col in non_totals_cols:
            row[col] = 10
        row["totals"] = 10 * n_cols
        df = pd.DataFrame([row], columns=COLUMNS)

        mock_pdf = MagicMock()
        mock_pdf.pages = [MagicMock()]

        with patch.object(parse_pdf_mod, "parse_page", return_value=df):
            result = parse_pdf(mock_pdf)

        assert list(result.index) == [0]


class TestColumns:
    """Tests for the COLUMNS constant."""

    def test_columns_length(self):
        assert len(COLUMNS) == 27

    def test_first_column_is_month(self):
        assert COLUMNS[0] == "month"

    def test_second_column_is_state(self):
        assert COLUMNS[1] == "state"

    def test_last_column_is_totals(self):
        assert COLUMNS[-1] == "totals"

    def test_all_columns_are_strings(self):
        assert all(isinstance(c, str) for c in COLUMNS)

    def test_no_duplicate_columns(self):
        assert len(COLUMNS) == len(set(COLUMNS))
