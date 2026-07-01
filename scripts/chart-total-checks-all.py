#!/usr/bin/env python
from chart_utils import load_checks, style_area_chart, save_chart, AREA_CHART_DEFAULTS

checks = load_checks()

totals = checks.groupby("month_dt")["totals"].sum()

ax = totals.plot(**AREA_CHART_DEFAULTS)
style_area_chart(ax, "Monthly NICS Background Check Totals Since Nov. 1998")

save_chart()
