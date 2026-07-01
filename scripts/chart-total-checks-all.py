#!/usr/bin/env python
import sys, os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import seaborn as sb
sb.set()

try:
    checks = (
        pd.read_csv(sys.stdin)
        .assign(
            month_dt = lambda df: pd.to_datetime(df["month"], format = "%Y-%m")
        )
    )
except pd.errors.EmptyDataError:
    sys.stderr.write("Error: no CSV data provided on stdin.\n")
    sys.exit(1)
except KeyError as e:
    sys.stderr.write("Error: missing expected column in CSV: {0}\n".format(e))
    sys.exit(1)

if len(checks) == 0:
    sys.stderr.write("Error: CSV contains no data rows.\n")
    sys.exit(1)

totals = checks.groupby("month_dt")["totals"].sum()

ax = totals.plot(kind="area", figsize=(12, 8), color="#000000", alpha=0.5)

ax.figure.set_facecolor("#FFFFFF")
ax.set_title(
    "Monthly NICS Background Check Totals Since Nov. 1998",
    fontsize=24
)

plt.setp(ax.get_yticklabels(), fontsize=12)
ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))

ax.set_xlabel("")

plt.savefig(sys.stdout.buffer)
