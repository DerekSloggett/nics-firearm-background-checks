#!/usr/bin/env python
import pandas as pd
import pdfplumber
import requests
import datetime
import re
import sys
from io import BytesIO

def parse_date(pdf):
    if len(pdf.pages) == 0:
        raise ValueError("PDF has no pages.")

    text = pdf.pages[0].extract_text(x_tolerance=5)
    if not text:
        raise ValueError("Could not extract text from first page of PDF.")

    date_pat = r"UPDATED:\s+As of (.+)\n"
    match = re.search(date_pat, text)
    if match is None:
        raise ValueError(
            "Could not find 'UPDATED: As of ...' date pattern in PDF text."
        )

    updated_date = match.group(1)
    try:
        d = datetime.datetime.strptime(updated_date, "%B %d, %Y")
    except ValueError:
        raise ValueError(
            "Could not parse date {0!r}; expected format 'Month DD, YYYY'.".format(
                updated_date
            )
        )
    return d

if __name__ == "__main__":
    URL = "https://www.fbi.gov/file-repository/active_records_in_the_nics-index.pdf"
    try:
        response = requests.get(URL, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        sys.stderr.write("Error downloading PDF from {0}: {1}\n".format(URL, e))
        sys.exit(1)

    try:
        pdf = pdfplumber.load(BytesIO(response.content))
        d = parse_date(pdf)
    except Exception as e:
        sys.stderr.write("Error parsing PDF: {0}\n".format(e))
        sys.exit(1)

    print(d.strftime("%Y-%m"))
