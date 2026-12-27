import calendar
from datetime import date, timedelta
from anvil.js.window import window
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
    self._last_breakpoint = None
    self._resize_timer = None
    self._resize_handler = None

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
    self._attach_resize_listener()

  def _attach_resize_listener(self):
    if self._resize_handler is not None:
      return
    try:
      prev = getattr(window, "_hem_dashboard_resize_handler", None)
      if prev is not None:
        window.removeEventListener("resize", prev)
    except Exception:
      pass
    try:
      def on_resize(*_args):
        if self._resize_timer is not None:
          window.clearTimeout(self._resize_timer)

        def refresh():
          self._resize_timer = None
          if self.rows is None:
            return
          if not self.plot_1.visible:
            return
          bp = self._get_breakpoint()
          if bp != self._last_breakpoint:
            self.draw_chart()
          else:
            try:
              self.plot_1.redraw()
            except Exception:
              pass

        self._resize_timer = window.setTimeout(refresh, 180)

      self._resize_handler = on_resize
      window._hem_dashboard_resize_handler = on_resize
      window.addEventListener("resize", self._resize_handler)
    except Exception:
      pass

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

  def _get_breakpoint(self):
    try:
      w = window.innerWidth
    except Exception:
      return "desktop"
    if w < 480:
      return "small_mobile"
    if w < 768:
      return "mobile"
    if w < 1024:
      return "tablet"
    return "desktop"

  def _is_mobile(self):
    return self._get_breakpoint() in ("small_mobile", "mobile")

  def draw_chart(self):
    yr, mo = self.current_month.year, self.current_month.month
    bp = self._get_breakpoint()
    self._last_breakpoint = bp
    mob = bp in ("small_mobile", "mobile")
    small_mob = bp == "small_mobile"
    tablet = bp == "tablet"

    chart_height = 260 if small_mob else (300 if mob else (360 if tablet else 420))

    # Set the component height FIRST, so the very first draw already has the
    # right size (this was why the x-axis dates were cut off until you changed month)
    try:
      self.plot_1.height = chart_height
    except Exception:
      pass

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
    colors = ["#3b82f6" if v == top else "#26385f" for v in ys]

    # Tooltips (fewer lines on phones so the box fits the screen)
    max_lines = 3 if mob else 5
    tips = []
    for d in days:
      if d not in totals:
        tips.append(
          "<span style='color:#8892a8'>%s</span><br>No expenses"
          % date(yr, mo, d).strftime("%d/%m/%Y")
        )
        continue
      ranked = sorted(items[d].items(), key=lambda x: -x[1])
      lines = []
      for (name, kind), amt in ranked[:max_lines]:
        # phones: shorter names and tags so the tooltip stays inside the chart
        shown = name if (not mob or len(name) <= 12) else name[:11] + "…"
        if kind == "Travel":
          tag = "<span style='color:#e67e22'>[%s]</span>" % ("T" if mob else "Travel")
        else:
          tag = "<span style='color:#7aa7ff'>[%s]</span>" % ("R" if mob else "Regular")
        lines.append("• %s: Rs.%s %s" % (shown, format(amt, ",.0f"), tag))
      if len(ranked) > max_lines:
        lines.append("+%d more" % (len(ranked) - max_lines))
      tips.append(
        "<b>Rs.%s</b><br>"
        "<span style='color:#8892a8'>%s</span><br>"
        "%s<br>%s"
        % (
          format(totals[d], ",.0f"),
          date(yr, mo, d).strftime("%d/%m/%Y"),
          "────────" if mob else "──────────────",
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

    # Phones: label 1, 5, 10, 15...; tablets: every 2nd day; desktop: every day
    if mob:
      x_ticks = {
        "tickmode": "array",
        "tickvals": [str(d) for d in days if d == 1 or d % 5 == 0],
      }
    elif tablet:
      x_ticks = {
        "tickmode": "array",
        "tickvals": [str(d) for d in days if d == 1 or d % 2 == 0],
      }
    else:
      x_ticks = {"tickmode": "linear"}

    annotations = []
    if top:  # label only the highest day
      annotations.append({
        "x": str(ys.index(top) + 1),
        "y": top,
        "text": "<b>Rs %s</b>" % format(top, ",.0f"),
        "showarrow": False,
        "yshift": 14,
        "font": {"size": 11 if mob else 12, "color": "#7aa7ff"},
      })

    self.plot_1.layout = {
      "autosize": True,  # fills the panel, no desktop-width overflow
      "height": chart_height,  # adapts smoothly to phone/tablet/desktop
      "font": {"family": "Inter, Roboto, sans-serif", "color": "#e8ecf5"},
      "barcornerradius": 6 if small_mob else 8,
      "bargap": 0.28 if mob else 0.35,
      "hovermode": "x",  # hover anywhere in the day's column
      "showlegend": False,
      "plot_bgcolor": "rgba(0,0,0,0)",
      "paper_bgcolor": "rgba(0,0,0,0)",
      "margin": {
        "l": 42 if small_mob else (46 if mob else 56),
        "r": 12,
        "t": 32,
        "b": 32,
      },
      "annotations": annotations,
      "xaxis": {
        "type": "category",
        "fixedrange": True,
        "tickangle": 0,
        "tickfont": {"size": 9 if small_mob else (10 if mob else 11), "color": "#8892a8"},
        "showgrid": False,
        "automargin": True,  # always leave room for the date labels
        **x_ticks,
      },
      "yaxis": {
        "gridcolor": "#1b2540",
        "zeroline": False,
        "fixedrange": True,
        "tickprefix": "Rs ",
        "tickformat": "~s",
        "tickfont": {"size": 9 if small_mob else (10 if mob else 11), "color": "#8892a8"},
        "automargin": True,
        "range": [0, (top * 1.24) if top else 1],
      },
      "hoverlabel": {
        "bgcolor": "#111a30",
        "bordercolor": "#28345a",
        "font": {"color": "#e8ecf5", "size": 11 if mob else 13},
        "align": "left",
        "namelength": -1,
      },
    }

    self.plot_1.config = {"responsive": True, "displayModeBar": False}
    try:
      self.plot_1.redraw()  # re-measure once the layout has settled
    except Exception:
      pass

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
