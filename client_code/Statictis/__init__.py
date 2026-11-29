import math

import anvil.server
import anvil.tables as tables
import anvil.tables.query as Q
from anvil import *
from anvil.tables import app_tables
from plotly import graph_objects as go

from ._anvil_designer import StatictisTemplate


class Statictis(StatictisTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    (
      total,
      expensive_thing_amount,
      expensive_thing,
      highest_day,
      highest_month,
      highest_month_amount,
      monthly_average,
      highest_day_amount,
    ) = anvil.server.call("get_stats")
    year, month, day = highest_day
    self.label_7.text = f"Rs.{total:,.0f}"
    self.label_13.text = str(expensive_thing)
    self.label_15.text = f"Rs.{expensive_thing_amount:,.0f}"
    self.label_8.text = f"{day}/{month}/{year}"
    self.label_9.text = str(highest_month)
    self.label_10.text = f"Rs.{monthly_average:,.0f}"
    self.label_17.text = f"Rs.{highest_month_amount:,.0f}"
    self.label_19.text = f"Rs.{highest_day_amount:,.0f}"

  @handle("outlined_button_1", "click")
  def outlined_button_1_click(self, **event_args):
    """This method is called when the button is clicked"""
    open_form("Dashboard")

  @handle("plot_1", "show")
  def plot_1_show(self, **event_args):
    data = anvil.server.call("get_expense_pie_data")
    if not data:
      return

    total = sum(item["amount"] for item in data)

    # Biggest first
    items = sorted(data, key=lambda x: -x["amount"])

    # Bright neon accents stay distinct against the dark chart background.
    palette = [
      "#00e5ff",  # electric cyan
      "#a64dff",  # neon violet
      "#ff3dac",  # hot pink
      "#b8ff00",  # acid green
      "#ff9d00",  # neon amber
      "#00ffa3",  # mint green
      "#ff4d5e",  # neon coral
      "#536dff",  # electric indigo
      "#f500ff",  # neon magenta
      "#ffe600",  # bright yellow
    ]
    colors = [palette[i % len(palette)] for i in range(len(items))]

    # Drawing size: at least 3% of the ring so tiny items stay visible
    weights = [max(it["amount"], 0.03 * total) for it in items]
    wsum = sum(weights)

    # Hover text: Travel lists each item's share of travel
    def build_tip(item):
      lines = [
        "<b>%s</b>" % item["thing"],
        "Rs.%s" % format(item["amount"], ",.0f"),
        "%.2f%%" % item["percent"],
      ]

      if item["details"]:
        lines.append("<br><b>Travel breakdown</b>")
        # Most expensive first
        for d in sorted(item["details"], key=lambda x: -x["amount"]):
          lines.append(
            "%s: Rs.%s (%.2f%%)" % (
              d["thing"],
              format(d["amount"], ",.0f"),
              d["percent"],
            )
          )

      return "<br>".join(lines)

    # One rounded arc per item
    traces, start = [], 90
    for i, (item, w) in enumerate(zip(items, weights)):
      span = 360 * w / wsum
      pad = min(4, span / 3)
      n = int(span * 2) + 2
      angles = [
        math.radians(start - pad - (span - 2 * pad) * k / (n - 1)) for k in range(n)
      ]
      start -= span
      tip = build_tip(item)
      traces.append(
        go.Scatter(
          x=[math.cos(a) for a in angles],
          y=[math.sin(a) for a in angles],
          mode="lines",
          line=dict(color=colors[i], width=14, shape="spline"),
          text=[tip] * n,
          hovertemplate="%{text}<extra></extra>",
        )
      )

    self.plot_1.data = traces
    self.plot_1.layout = {
      "showlegend": False,
      "paper_bgcolor": "rgba(0,0,0,0)",
      "plot_bgcolor": "rgba(0,0,0,0)",
      "margin": {"t": 20, "b": 20, "l": 20, "r": 20},
      "xaxis": {"visible": False, "range": [-1.15, 1.15], "fixedrange": True},
      "yaxis": {
        "visible": False,
        "range": [-1.15, 1.15],
        "scaleanchor": "x",
        "fixedrange": True,
      },
      "annotations": [
        {
          "text": "Total Expenses",
          "showarrow": False,
          "x": 0.5,
          "y": 0.57,
          "xref": "paper",
          "yref": "paper",
          "font": {"size": 15, "color": "#8892a8"},
        },
        {
          "text": "<b>Rs %s</b>" % format(total, ",.0f"),
          "showarrow": False,
          "x": 0.5,
          "y": 0.46,
          "xref": "paper",
          "yref": "paper",
          "font": {"size": 26, "color": "#e8ecf5"},
        },
      ],
      "hoverlabel": {
        "bgcolor": "#111a30",
        "bordercolor": "#28345a",
        "align": "left",
        "font": {
          "color": "#e8ecf5",
          "size": 13,
        },
      },
    }
