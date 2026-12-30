import calendar
from datetime import date, timedelta
import anvil.js
from anvil.js.window import document, window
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
    self._day_data = []
    self._tooltip_el = None
    self._tooltip_bound_el = None
    self._active_day_idx = None
    self._tooltip_pinned = False
    self._last_touch_ts = 0
    self._touch_start_xy = None
    self._touch_moved = False
    self._scroll_hide_handler = None
    self._outside_click_handler = None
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

  def _escape_html(self, text):
    return (
      str(text)
      .replace("&", "&amp;")
      .replace("<", "&lt;")
      .replace(">", "&gt;")
      .replace('"', "&quot;")
      .replace("'", "&#39;")
    )

  def _ensure_tooltip(self):
    try:
      existing = document.getElementById("hem-bar-tooltip")
      if existing is not None:
        existing.setAttribute("role", "tooltip")
        if "hem-bar-tooltip" not in (existing.getAttribute("class") or ""):
          existing.classList.add("hem-bar-tooltip")
        self._tooltip_el = existing
        return existing
      el = document.createElement("div")
      el.id = "hem-bar-tooltip"
      el.setAttribute("class", "hem-bar-tooltip")
      el.setAttribute("role", "tooltip")
      document.body.appendChild(el)
      self._tooltip_el = el
      return el
    except Exception:
      return None

  def _hide_tooltip(self, *_args):
    try:
      self._active_day_idx = None
      self._tooltip_pinned = False
      if self._tooltip_el is not None:
        self._tooltip_el.classList.remove("is-visible")
        self._tooltip_el.classList.remove("is-pinned")
        self._tooltip_el.style.visibility = "hidden"
    except Exception:
      pass

  def _build_tooltip_html(self, entry, pinned=False):
    date_html = self._escape_html(entry["date_label"])
    close_btn = (
      '<button type="button" class="hem-bt-close" aria-label="Close tooltip">&times;</button>'
      if pinned
      else ""
    )
    header_html = (
      '<div class="hem-bt-header">'
      '<div class="hem-bt-date">%s</div>'
      '%s'
      '</div>' % (date_html, close_btn)
    )
    if not entry["has_data"]:
      return header_html + '<div class="hem-bt-empty">No expenses</div>'

    total_str = format(entry["total"], ",.0f")
    max_lines = 3 if window.innerWidth < 480 else 5
    ranked = entry["ranked"]

    rows = []
    for (name, kind), amt in ranked[:max_lines]:
      safe_name = self._escape_html(name)
      is_travel = kind == "Travel"
      badge_cls = "hem-bt-badge is-travel" if is_travel else "hem-bt-badge is-regular"
      badge_label = "Travel" if is_travel else "Regular"
      amt_str = format(amt, ",.0f")
      rows.append(
        '<div class="hem-bt-row">'
        '<span class="hem-bt-name">%s</span>'
        '<span class="%s">%s</span>'
        '<span class="hem-bt-amt">Rs. %s</span>'
        '</div>' % (safe_name, badge_cls, badge_label, amt_str)
      )

    html = (
      '%s'
      '<div class="hem-bt-total">Rs. %s</div>'
      '<div class="hem-bt-list">%s</div>'
    ) % (header_html, total_str, "".join(rows))

    remaining = len(ranked) - max_lines
    if remaining > 0:
      word = "item" if remaining == 1 else "items"
      html += (
        '<div class="hem-bt-divider"></div>'
        '<div class="hem-bt-more">+%d more %s</div>' % (remaining, word)
      )
    return html

  def _position_tooltip_at(self, el, plot_rect, px, py):
    try:
      tip_rect = el.getBoundingClientRect()
      tip_w = tip_rect.width or 320
      tip_h = tip_rect.height or 120
      vw = window.innerWidth
      vh = window.innerHeight
      pad = 12
      gap = 16

      if vw < 640:
        left = (vw - tip_w) / 2
        if plot_rect.bottom + 10 + tip_h <= vh - pad:
          top = plot_rect.bottom + 10
        elif plot_rect.top - tip_h - 10 >= pad:
          top = plot_rect.top - tip_h - 10
        else:
          top = vh - tip_h - pad
      else:
        mid_x = plot_rect.left + plot_rect.width / 2
        if px <= mid_x:
          left = px + gap
          if left + tip_w > vw - pad:
            left = px - tip_w - gap
        else:
          left = px - tip_w - gap
          if left < pad:
            left = px + gap
        top = py - tip_h / 2

      if left < pad:
        left = pad
      if left + tip_w > vw - pad:
        left = max(pad, vw - tip_w - pad)
      if top < pad:
        top = pad
      if top + tip_h > vh - pad:
        top = max(pad, vh - tip_h - pad)

      el.style.left = f"{left:.0f}px"
      el.style.top = f"{top:.0f}px"
    except Exception:
      pass

  def _hit_test_day(self, root_node, px, py):
    n = len(self._day_data)
    if n == 0:
      return None, None
    try:
      area = root_node.querySelector(".nsewdrag") or root_node.querySelector(".js-plotly-plot") or root_node
      rect = area.getBoundingClientRect()
      if rect.width <= 0 or rect.height <= 0:
        return None, None
      if px < rect.left or px > rect.right or py < rect.top or py > rect.bottom:
        return None, rect
      ratio = (px - rect.left) / rect.width
      idx = int(ratio * n)
      if idx < 0:
        idx = 0
      elif idx >= n:
        idx = n - 1
      return idx, rect
    except Exception:
      return None, None

  def _show_tooltip_for_day(self, idx, rect, px, py, pinned=False):
    if idx is None or idx < 0 or idx >= len(self._day_data):
      return
    el = self._ensure_tooltip()
    if el is None:
      return
    if self._active_day_idx != idx or self._tooltip_pinned != pinned:
      el.innerHTML = self._build_tooltip_html(self._day_data[idx], pinned=pinned)
      self._active_day_idx = idx
      self._tooltip_pinned = pinned
    if pinned:
      el.classList.add("is-pinned")
    else:
      el.classList.remove("is-pinned")
    el.style.visibility = "hidden"
    el.classList.add("is-visible")
    self._position_tooltip_at(el, rect, px, py)
    el.style.visibility = "visible"

  def _now_ms(self):
    try:
      return window.Date.now()
    except Exception:
      return 0

  def _bind_tooltip_events(self):
    try:
      el = self._ensure_tooltip()
      root_node = anvil.js.get_dom_node(self.plot_1)
      if root_node is None or self._tooltip_bound_el is root_node:
        return
      self._tooltip_bound_el = root_node

      # Delegate close button clicks/taps on the tooltip element itself
      if el is not None and not getattr(el, "_hem_close_bound", False):
        def on_tip_click(ev):
          try:
            target = getattr(ev, "target", None)
            if target is not None and hasattr(target, "closest") and target.closest(".hem-bt-close"):
              ev.stopPropagation()
              self._hide_tooltip()
          except Exception:
            self._hide_tooltip()

        el._hem_close_bound = True
        el.addEventListener("click", on_tip_click)

      def get_xy(ev):
        px = getattr(ev, "clientX", None)
        py = getattr(ev, "clientY", None)
        if px is None or py is None:
          touches = getattr(ev, "changedTouches", None) or getattr(ev, "touches", None)
          if touches and len(touches) > 0:
            px = touches[0].clientX
            py = touches[0].clientY
        return px, py

      def handle_tap(ev, is_touch=False):
        px, py = get_xy(ev)
        if px is None or py is None:
          return
        idx, rect = self._hit_test_day(root_node, px, py)
        if idx is None:
          self._hide_tooltip()
          return
        if is_touch:
          try:
            ev.preventDefault()
          except Exception:
            pass
        if (
          self._tooltip_pinned
          and self._active_day_idx == idx
          and self._tooltip_el is not None
          and self._tooltip_el.classList.contains("is-visible")
        ):
          self._hide_tooltip()
          return
        self._show_tooltip_for_day(idx, rect, px, py, pinned=True)

      def on_move(ev):
        # Ignore synthetic mousemove fired after touch gestures
        if self._now_ms() - self._last_touch_ts < 700:
          return
        # Keep tapped tooltip pinned until dismissed
        if self._tooltip_pinned:
          return
        px, py = get_xy(ev)
        if px is None or py is None:
          return
        idx, rect = self._hit_test_day(root_node, px, py)
        if idx is None:
          self._hide_tooltip()
          return
        self._show_tooltip_for_day(idx, rect, px, py, pinned=False)

      def on_touch_start(ev):
        self._last_touch_ts = self._now_ms()
        self._touch_moved = False
        px, py = get_xy(ev)
        self._touch_start_xy = (px, py) if (px is not None and py is not None) else None

      def on_touch_move(ev):
        self._last_touch_ts = self._now_ms()
        if self._touch_start_xy is None:
          return
        px, py = get_xy(ev)
        if px is None or py is None:
          return
        sx, sy = self._touch_start_xy
        if abs(px - sx) > 10 or abs(py - sy) > 10:
          self._touch_moved = True

      def on_touch_end(ev):
        self._last_touch_ts = self._now_ms()
        moved = self._touch_moved
        self._touch_start_xy = None
        self._touch_moved = False
        if moved:
          return
        handle_tap(ev, is_touch=True)

      def on_click(ev):
        # Skip synthetic click following a real touchend
        if self._now_ms() - self._last_touch_ts < 700:
          return
        is_narrow = False
        try:
          is_narrow = window.innerWidth < 768
        except Exception:
          pass
        handle_tap(ev, is_touch=is_narrow)

      def on_leave(_ev=None):
        if self._now_ms() - self._last_touch_ts < 700:
          return
        if self._tooltip_pinned:
          return
        self._hide_tooltip()

      root_node.addEventListener("mousemove", on_move)
      root_node.addEventListener("touchstart", on_touch_start)
      root_node.addEventListener("touchmove", on_touch_move)
      root_node.addEventListener("touchend", on_touch_end)
      root_node.addEventListener("click", on_click)
      root_node.addEventListener("mouseleave", on_leave)

      if self._scroll_hide_handler is None:
        def on_scroll(*_a):
          # Keep pinned touch tooltip visible while user reads/scrolls
          if not self._tooltip_pinned:
            self._hide_tooltip()

        self._scroll_hide_handler = on_scroll
        prev_scroll = getattr(window, "_hem_bar_scroll_hide", None)
        if prev_scroll is not None:
          window.removeEventListener("scroll", prev_scroll, True)
        window._hem_bar_scroll_hide = self._scroll_hide_handler
        window.addEventListener("scroll", self._scroll_hide_handler, True)

      if self._outside_click_handler is None:
        def on_doc_click(ev):
          try:
            target = getattr(ev, "target", None)
            if target is None:
              return
            if root_node.contains(target):
              return
            if self._tooltip_el is not None and self._tooltip_el.contains(target):
              return
            self._hide_tooltip()
          except Exception:
            self._hide_tooltip()

        self._outside_click_handler = on_doc_click
        prev_click = getattr(window, "_hem_bar_doc_click", None)
        if prev_click is not None:
          document.removeEventListener("click", prev_click)
        window._hem_bar_doc_click = self._outside_click_handler
        document.addEventListener("click", self._outside_click_handler)
    except Exception:
      pass

  def draw_chart(self):
    yr, mo = self.current_month.year, self.current_month.month
    self._hide_tooltip()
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

    # Store structured per-day entries for custom HTML tooltip
    day_data = []
    for d in days:
      d_obj = date(yr, mo, d)
      date_label = "%s, %d %s %d" % (
        calendar.day_abbr[d_obj.weekday()],
        d,
        calendar.month_abbr[mo],
        yr,
      )
      if d not in totals:
        day_data.append({
          "date_label": date_label,
          "has_data": False,
          "total": 0,
          "ranked": [],
        })
      else:
        ranked = sorted(items[d].items(), key=lambda x: -x[1])
        day_data.append({
          "date_label": date_label,
          "has_data": True,
          "total": totals[d],
          "ranked": ranked,
        })
    self._day_data = day_data

    self.month_label.text = self.current_month.strftime("%B %Y")
    self._update_nav_buttons()

    self.plot_1.data = [
      go.Bar(
        x=xs,
        y=ys,
        marker=dict(color=colors),
        hoverinfo="none",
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
      "dragmode": False,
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

    self.plot_1.config = {
      "responsive": True,
      "displayModeBar": False,
      "scrollZoom": False,
      "doubleClick": False,
    }
    try:
      self.plot_1.redraw()  # re-measure once the layout has settled
    except Exception:
      pass
    self._bind_tooltip_events()

  @handle("outlined_button_1", "click")
  def outlined_button_1_click(self, **event_args):
    self._hide_tooltip()
    open_form("Add_expenses")

  @handle("outlined_button_2", "click")
  def outlined_button_2_click(self, **event_args):
    self._hide_tooltip()
    open_form("Daily_expenses")

  @handle("outlined_button_3", "click")
  def outlined_button_3_click(self, **event_args):
    self._hide_tooltip()
    open_form("Monthly_expenses")

  @handle("outlined_button_4", "click")
  def outlined_button_4_click(self, **event_args):
    self._hide_tooltip()
    open_form("Statictis")
