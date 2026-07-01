#!/usr/bin/env python
import sys
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import seaborn as sb

sb.set()

AREA_CHART_DEFAULTS = {
    "kind": "area",
    "figsize": (12, 8),
    "color": "#000000",
    "alpha": 0.5,
}


def load_checks(input_stream=None):
    if input_stream is None:
        input_stream = sys.stdin
    return (
        pd.read_csv(input_stream)
        .assign(
            month_dt=lambda df: pd.to_datetime(df["month"], format="%Y-%m")
        )
    )


def style_area_chart(ax, title):
    ax.figure.set_facecolor("#FFFFFF")
    ax.set_title(title, fontsize=24)
    plt.setp(ax.get_yticklabels(), fontsize=12)
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.set_xlabel("")


def save_chart(output_stream=None):
    if output_stream is None:
        output_stream = sys.stdout.buffer
    plt.savefig(output_stream)
