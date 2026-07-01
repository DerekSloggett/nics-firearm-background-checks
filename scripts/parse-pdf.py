#!/usr/bin/env python
import pandas as pd
import datetime
import pdfplumber
from pdfplumber.utils import within_bbox, extract_text
from operator import itemgetter
import sys, os

COLUMNS = [
    "month",
    "state",
    "permit",
    "permit_recheck",
    "handgun",
    "long_gun",
    "other",
    "multiple",
    "admin",
    "prepawn_handgun",
    "prepawn_long_gun",
    "prepawn_other",
    "redemption_handgun",
    "redemption_long_gun",
    "redemption_other",
    "returned_handgun",
    "returned_long_gun",
    "returned_other",
    "rentals_handgun",
    "rentals_long_gun",
    "private_sale_handgun",
    "private_sale_long_gun",
    "private_sale_other",
    "return_to_seller_handgun",
    "return_to_seller_long_gun",
    "return_to_seller_other",
    "totals"
]

def parse_month(month_str):
    d = datetime.datetime.strptime(month_str, "%B - %Y")
    return d.strftime("%Y-%m")

def validate_data(checks):
    if len(checks) == 0:
        raise ValueError("No data found.")

    ## Test vertical totals
    # [2:] because first two columns are month and state name
    for c in COLUMNS[2:]:
        v_total = checks[c].iloc[-1]
        v_colsum = checks[c].sum()
        if v_colsum != (v_total * 2):
            raise ValueError(
                "Vertical totals don't match on {0}: "
                "column sum {1} != 2 * total {2}.".format(c, v_colsum, v_total)
            )

    ## Test horizontal totals
    h_colsums = checks.sum(axis=1, numeric_only=True)
    h_totals = checks["totals"].fillna(0)
    zipped = zip(checks["state"], h_colsums, h_totals)
    for state, h_colsum, h_total in zipped:
        if h_colsum != (h_total * 2):
            raise ValueError(
                "Horizontal totals don't match on {0}: "
                "row sum {1} != 2 * total {2}.".format(state, h_colsum, h_total)
            )

def parse_value(x):
    if pd.isnull(x) or x == "": return None
    try:
        return int(x.replace(",", ""))
    except (ValueError, AttributeError) as e:
        raise ValueError("Cannot parse value {0!r}: {1}".format(x, e)) from e

def parse_page(page):
    month_chars = [ c for c in page.chars if c["non_stroking_color"] == (1, 0, 0) ]
    if len(month_chars) == 0:
        return None

    month_text = extract_text(month_chars, x_tolerance=2)
    month = parse_month(month_text)
    sys.stderr.write("\r" + month)

    state_words = [ w for w in page.extract_words() if w["text"] == "State" ]
    if len(state_words) == 0:
        raise ValueError(
            "Could not find 'State' header on page for {0}.".format(month)
        )

    if len(page.rects) == 0:
        raise ValueError(
            "No table borders found on page for {0}.".format(month)
        )

    table_crop = page.crop((
        0,
        state_words[0]["bottom"],
        page.width,
        page.rects[-1]["bottom"],
    ))

    if len(table_crop.chars) == 0:
        raise ValueError(
            "No text found in table region for {0}.".format(month)
        )

    edge_xs = list(set(map(itemgetter("x0"), table_crop.edges)))
    leftmost_char = min(map(itemgetter("x0"), table_crop.chars))

    _table = table_crop.extract_table({
        "horizontal_strategy": "text",
        "vertical_strategy": "explicit",
        "explicit_vertical_lines": [ leftmost_char ] + edge_xs,
        "intersection_tolerance": 5,
        "text_y_tolerance": 0,
        "text_x_tolerance": 2,
    })

    if _table is None or len(_table) == 0:
        raise ValueError(
            "Table extraction returned no rows for {0}.".format(month)
        )

    table = pd.DataFrame([ [ month ] + row for row in _table ])

    if len(table.columns) != len(COLUMNS):
        raise ValueError(
            "Expected {0} columns but got {1} for {2}.".format(
                len(COLUMNS), len(table.columns), month
            )
        )

    table.columns = COLUMNS
    table[table.columns[2:]] = table[table.columns[2:]].applymap(parse_value)

    table.loc[(table["state"] == "llinois"), "state"] = "Illinois"
    table = table.loc[lambda df: df["state"].fillna("").str.strip() != ""]
    try:
        validate_data(table)
    except ValueError as e:
        raise ValueError("Invalid data for {0}: {1}".format(month, e)) from e

    return table

def parse_pdf(pdf):
    checks_dfs = [ df for df in map(parse_page, pdf.pages) if df is not None ]
    if len(checks_dfs) == 0:
        raise ValueError("No data pages found in PDF.")
    checks = pd.concat(checks_dfs).reset_index(drop=True)

    return checks[checks["state"] != "Totals"]

if __name__ == "__main__":
    try:
        with pdfplumber.open(sys.stdin.buffer) as pdf:
            checks = parse_pdf(pdf)
    except Exception as e:
        sys.stderr.write("\nError parsing PDF: {0}\n".format(e))
        sys.exit(1)

    checks.to_csv(sys.stdout, index=False, float_format="%.0f")

    sys.stderr.write("\r\n")
