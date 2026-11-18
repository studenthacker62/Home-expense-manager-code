from datetime import date, timedelta

import anvil.server
import anvil.tables as tables
import anvil.tables.query as q
import plotly.graph_objects as go
from anvil import *
from anvil.tables import app_tables

from ._anvil_designer import DashboardTemplate


class Dashboard(DashboardTemplate):
  def __init__(self, **properties):
    super().__init__(**properties)

    daily_total_balance = anvil.server.call("add_daily_total")
    self.daily_balance_label.text = str(daily_total_balance)

    monthly_total_balance = anvil.server.call("add_monthly_total")
    self.monthly_balance_label.text = str(monthly_total_balance)

    yearly_total_balance = anvil.server.call("add_yearly_total")
    self.yearly_balance_label.text = str(yearly_total_balance)

  @handle("plot_1", "show")
  def plot_1_show(self, **event_args):
      rows = anvil.server.call("get_expense_points")

      # Per day: total, and amount per item name (same name gets added together)
      totals, items = {}, {}
      for r in rows:
          d = r["time"].date()
          totals[d] = totals.get(d, 0) + r["amount"]
          day_items = items.setdefault(d, {})
          day_items[r["thing"]] = day_items.get(r["thing"], 0) + r["amount"]

      days = sorted(totals)
      xs = [d.strftime("%b %d") for d in days]
      ys = [totals[d] for d in days]
      colors = ["#7c5cf0" if y == max(ys) else "#cfc4f7" for y in ys]

      # Tooltip text for each day
      tips = []
      for d in days:
          ranked = sorted(items[d].items(), key=lambda x: -x[1])   # biggest first
          lines = ["• %s: %s" % (t, format(a, ",.0f")) for t, a in ranked[:5]]
          if len(ranked) > 5:
              lines.append("+%d more" % (len(ranked) - 5))
          tips.append(
              "<b>Rs %s</b><br>"
              "<span style='color:#888'>%s</span><br>"
              "──────────────<br>%s"
              % (format(totals[d], ",.0f"), d.strftime("%d/%m/%Y"), "<br>".join(lines))
          )

      self.plot_1.data = [go.Bar(
          x=xs, y=ys,
          marker=dict(color=colors),
          hovertext=tips,
          hovertemplate="%{hovertext}<extra></extra>",
      )]
      self.plot_1.layout = {
          "title": "Spending",
          "barcornerradius": 8,
          "bargap": 0.35,
          "plot_bgcolor": "white",
          "paper_bgcolor": "white",
          "xaxis": {"type": "category", "fixedrange": True},
          "yaxis": {"gridcolor": "#eee", "zeroline": False, "fixedrange": True},
          "hoverlabel": {
              "bgcolor": "white",
              "bordercolor": "#e5e5e5",
              "font": {"color": "#222", "size": 13},
              "align": "left",
          },
      }

  @handle("outlined_button_1", "click")
  def outlined_button_1_click(self, **event_args):
    open_form("Add_expenses")

  @handle("outlined_button_2", "click")
  def outlined_button_2_click(self, **event_args):
    open_form("Daily_expenses")

  @handle("outlined_button_3", "click")
  def outlined_button_3_click(self, **event_args):
    open_form("Monthly_expenses")

  @handle("outlined_button_4", "click")
  def outlined_button_4_click(self, **event_args):
    open_form("Statictis")
