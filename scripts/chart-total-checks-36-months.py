#!/usr/bin/env python
from matplotlib.dates import MonthLocator
from chart_utils import load_checks, style_area_chart, save_chart, AREA_CHART_DEFAULTS

checks = load_checks()

checks["year_int"] = checks["month"].apply(lambda x: int(x.split("-")[0]))
checks["month_int"] = checks["month"].apply(lambda x: int(x.split("-")[1]))

latest_month_count = (
    checks
    .iloc[0]
    .pipe(lambda x: x["month_int"] + (x["year_int"] * 12))
)

totals = (
    checks
    .loc[lambda df: (df["month_int"] + (df["year_int"] * 12)) 
        > (latest_month_count - 12*3)]
    .groupby("month_dt")
    ["totals"]
    .sum()
)

ax = totals.plot(**AREA_CHART_DEFAULTS)
style_area_chart(ax, "NICS Background Check Totals — Past 36 Months")

ax.xaxis.set_minor_locator(MonthLocator(range(1, 13)))

save_chart()
