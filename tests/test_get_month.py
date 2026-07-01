"""Unit tests for scripts/get-month.py."""
import sys
import os
import pytest
import datetime
from unittest.mock import MagicMock, patch
from io import BytesIO

# Import using importlib since the module name contains a hyphen
import importlib.util

spec = importlib.util.spec_from_file_location(
    "get_month",
    os.path.join(os.path.dirname(__file__), "..", "scripts", "get-month.py"),
)
get_month_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(get_month_mod)

parse_date = get_month_mod.parse_date


class TestParseDate:
    """Tests for parse_date function."""

    def _make_mock_pdf(self, text):
        """Create a mock PDF object with given page text."""
        mock_pdf = MagicMock()
        mock_page = MagicMock()
        mock_page.extract_text.return_value = text
        mock_pdf.pages = [mock_page]
        return mock_pdf

    def test_standard_date(self):
        pdf = self._make_mock_pdf("UPDATED: As of January 31, 2023\nSome other text")
        result = parse_date(pdf)
        assert result == datetime.datetime(2023, 1, 31)

    def test_february_date(self):
        pdf = self._make_mock_pdf("UPDATED: As of February 28, 2023\nMore text")
        result = parse_date(pdf)
        assert result == datetime.datetime(2023, 2, 28)

    def test_december_date(self):
        pdf = self._make_mock_pdf("UPDATED: As of December 15, 2022\nData follows")
        result = parse_date(pdf)
        assert result == datetime.datetime(2022, 12, 15)

    def test_early_date(self):
        pdf = self._make_mock_pdf("UPDATED: As of March 1, 2000\nContent")
        result = parse_date(pdf)
        assert result == datetime.datetime(2000, 3, 1)

    def test_returns_datetime_object(self):
        pdf = self._make_mock_pdf("UPDATED: As of June 30, 2021\nText")
        result = parse_date(pdf)
        assert isinstance(result, datetime.datetime)

    def test_missing_date_raises(self):
        """Should raise AttributeError when pattern not found."""
        pdf = self._make_mock_pdf("No date information here")
        with pytest.raises(AttributeError):
            parse_date(pdf)

    def test_extracts_text_with_x_tolerance(self):
        """Verify extract_text is called with x_tolerance=5."""
        pdf = self._make_mock_pdf("UPDATED: As of July 4, 2020\nMore")
        parse_date(pdf)
        pdf.pages[0].extract_text.assert_called_once_with(x_tolerance=5)

    def test_date_with_single_digit_day(self):
        pdf = self._make_mock_pdf("UPDATED: As of May 5, 2019\nText")
        result = parse_date(pdf)
        assert result == datetime.datetime(2019, 5, 5)

    def test_date_formatting_for_output(self):
        """Test that returned date can be formatted as YYYY-MM."""
        pdf = self._make_mock_pdf("UPDATED: As of November 30, 2022\nText")
        result = parse_date(pdf)
        assert result.strftime("%Y-%m") == "2022-11"
