import calendar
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
    self.daily_balance_label.text = f"Rs.{daily_total_balance:,.0f}"

    monthly_total_balance = anvil.server.call("add_monthly_total")
    self.monthly_balance_label.text = f"Rs.{monthly_total_balance:,.0f}"

    yearly_total_balance = anvil.server.call("add_yearly_total")
    self.yearly_balance_label.text = f"Rs.{yearly_total_balance:,.0f}"

    today = date.today()
    self.current_month = date(today.year, today.month, 1)
    self.rows = None

  def _shift_month(self, d, delta):
    m = d.month - 1 + delta
    return date(d.year + m // 12, m % 12 + 1, 1)

  @handle("plot_1", "show")
  def plot_1_show(self, **event_args):
    self.rows = anvil.server.call("get_expense_points")

    # If the current month has no expenses yet, open the latest month that does
    if self.rows:
      latest = max(r["time"] for r in self.rows)
      has_this_month = any(
        r["time"].year == self.current_month.year
        and r["time"].month == self.current_month.month
        for r in self.rows
      )
      if not has_this_month:
        self.current_month = date(latest.year, latest.month, 1)

    self.draw_chart()

  def _months_with_data(self):
    return {(r["time"].year, r["time"].month) for r in (self.rows or [])}

  def _update_nav_buttons(self):
    months = self._months_with_data()
    prev_m = self._shift_month(self.current_month, -1)
    next_m = self._shift_month(self.current_month, 1)
    self.prev_button.visible = (prev_m.year, prev_m.month) in months
    self.next_button.visible = (next_m.year, next_m.month) in months

  @handle("prev_button", "click")
  def prev_button_click(self, **event_args):
    prev_m = self._shift_month(self.current_month, -1)
    if (prev_m.year, prev_m.month) in self._months_with_data():
      self.current_month = prev_m
      self.draw_chart()

  @handle("next_button", "click")
  def next_button_click(self, **event_args):
    next_m = self._shift_month(self.current_month, 1)
    if (next_m.year, next_m.month) in self._months_with_data():
      self.current_month = next_m
      self.draw_chart()


  def draw_chart(self):
    yr, mo = self.current_month.year, self.current_month.month
  
    month_rows = [
      r for r in (self.rows or []) if r["time"].year == yr and r["time"].month == mo
    ]
  
    # Per day: total, and per (item name, type) amount
    totals = {}
    items = {}  # items[day] = {(name, type): amount}
    for r in month_rows:
      d = r["time"].day
      totals[d] = totals.get(d, 0) + r["amount"]
      day_items = items.setdefault(d, {})
      key = (r["thing"], r["type"])
      day_items[key] = day_items.get(key, 0) + r["amount"]
  
    days = range(1, calendar.monthrange(yr, mo)[1] + 1)
    xs = [str(d) for d in days]
    ys = [totals.get(d, 0) for d in days]
    top = max(ys) if any(ys) else None
    colors = ["#7c5cf0" if v == top else "#cfc4f7" for v in ys]
  
    # Tooltips
    tips = []
    for d in days:
      if d not in totals:
        tips.append("No expenses")
        continue
      ranked = sorted(items[d].items(), key=lambda x: -x[1])
      lines = []
      for (name, kind), amt in ranked[:5]:
        if kind == "Travel":
          tag = "<span style='color:#e67e22'>[Travel]</span>"
        else:
          tag = "<span style='color:#7c5cf0'>[Regular]</span>"
        lines.append("• %s: Rs.%s %s" % (name, format(amt, ",.0f"), tag))
      if len(ranked) > 5:
        lines.append("+%d more" % (len(ranked) - 5))
      tips.append(
        "<b>Rs.%s</b><br>"
        "<span style='color:#888'>%s</span><br>"
        "──────────────<br>%s"
        % (
          format(totals[d], ",.0f"),
          date(yr, mo, d).strftime("%d/%m/%Y"),
          "<br>".join(lines),
        )
      )
  
    self.month_label.text = self.current_month.strftime("%B %Y")
    self._update_nav_buttons()
  
    self.plot_1.data = [
      go.Bar(
        x=xs,
        y=ys,
        marker=dict(color=colors),
        hovertext=tips,
        hovertemplate="%{hovertext}<extra></extra>",
      )
    ]
    self.plot_1.layout = {
      "barcornerradius": 8,
      "bargap": 0.35,
      "plot_bgcolor": "white",
      "paper_bgcolor": "white",
      "xaxis": {
        "type": "category",
        "fixedrange": True,
        "tickangle": 0,  # horizontal labels
        "tickfont": {"size": 11},
        "title": "Day",
      },
      "yaxis": {
        "gridcolor": "#eee",
        "zeroline": False,
        "fixedrange": True,
        "range": [0, (top * 1.1) if top else 1],
      },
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
