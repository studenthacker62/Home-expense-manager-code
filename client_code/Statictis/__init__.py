import math

import anvil.js
import anvil.server
import anvil.tables as tables
import anvil.tables.query as Q
from anvil import *
from anvil.js.window import document, window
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
    self._pie_data = None
    self._pie_items = []
    self._tooltip_el = None
    self._tooltip_bound_el = None
    self._bind_timer = None
    self._bind_attempts = 0
    self._scroll_hide_handler = None
    self._outside_click_handler = None
    self._last_breakpoint = None
    self._resize_timer = None
    self._resize_handler = None

  @handle("outlined_button_1", "click")
  def outlined_button_1_click(self, **event_args):
    """This method is called when the button is clicked"""
    self._cancel_bind_retry()
    self._hide_tooltip()
    open_form("Dashboard")

  def _cancel_bind_retry(self):
    try:
      if self._bind_timer is not None:
        window.clearTimeout(self._bind_timer)
        self._bind_timer = None
    except Exception:
      pass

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
      existing = document.getElementById("hem-pie-tooltip")
      if existing is not None:
        self._tooltip_el = existing
        return existing
      el = document.createElement("div")
      el.id = "hem-pie-tooltip"
      el.className = "hem-pie-tooltip"
      el.setAttribute("role", "tooltip")
      document.body.appendChild(el)
      self._tooltip_el = el
      return el
    except Exception:
      return None

  def _hide_tooltip(self, *_args):
    try:
      if self._tooltip_el is not None:
        self._tooltip_el.classList.remove("is-visible")
    except Exception:
      pass

  def _build_tooltip_html(self, item):
    name = self._escape_html(item["thing"])
    amount = format(item["amount"], ",.0f")
    percent = "%.2f%%" % item["percent"]

    html = (
      '<div class="hem-tt-header">'
      '<span class="hem-tt-name">%s</span>'
      '<span class="hem-tt-pct">%s</span>'
      '</div>'
      '<div class="hem-tt-total">Rs. %s</div>'
    ) % (name, percent, amount)

    details = item.get("details")
    if details:
      rows = []
      for d in sorted(details, key=lambda x: -x["amount"]):
        d_name = self._escape_html(d["thing"])
        d_amt = format(d["amount"], ",.0f")
        d_pct = "%.2f%%" % d["percent"]
        rows.append(
          '<div class="hem-tt-sub-row">'
          '<span class="hem-tt-sub-name">%s</span>'
          '<div class="hem-tt-sub-right">'
          '<span class="hem-tt-sub-amt">Rs. %s</span>'
          '<span class="hem-tt-sub-pct">%s</span>'
          '</div>'
          '</div>' % (d_name, d_amt, d_pct)
        )
      html += (
        '<div class="hem-tt-divider"></div>'
        '<div class="hem-tt-sub-heading">Sub-expenses</div>'
        '<div class="hem-tt-sub-list">%s</div>' % "".join(rows)
      )

    return html

  def _position_tooltip(self, el, plot_el, event_data):
    try:
      rect = plot_el.getBoundingClientRect()
      cx = rect.left + rect.width / 2
      cy = rect.top + rect.height / 2

      tip_rect = el.getBoundingClientRect()
      tip_w = tip_rect.width or 280
      tip_h = tip_rect.height or 100
      vw = window.innerWidth
      vh = window.innerHeight
      pad = 12
      gap = 18

      ev = getattr(event_data, "event", None)
      px = getattr(ev, "clientX", None) if ev is not None else None
      py = getattr(ev, "clientY", None) if ev is not None else None

      # Touch fallback when clientX/Y is inside changedTouches
      if (px is None or py is None) and ev is not None:
        touches = getattr(ev, "changedTouches", None) or getattr(ev, "touches", None)
        if touches and len(touches) > 0:
          px = touches[0].clientX
          py = touches[0].clientY

      if px is None or py is None:
        px, py = cx, cy

      # On narrow phones, anchor cleanly below/above the chart ring so center total stays clear
      if vw < 640:
        left = (vw - tip_w) / 2
        if rect.bottom + 8 + tip_h <= vh - pad:
          top = rect.bottom + 8
        elif rect.top - tip_h - 8 >= pad:
          top = rect.top - tip_h - 8
        else:
          top = vh - tip_h - pad
      else:
        dx = px - cx
        dy = py - cy
        # Prefer placing outside left/right of the ring so central total stays unobstructed
        if abs(dx) >= abs(dy) * 0.45:
          if dx >= 0:
            left = px + gap
            if left + tip_w > vw - pad:
              left = rect.right + 10 if rect.right + 10 + tip_w <= vw - pad else px - tip_w - gap
          else:
            left = px - tip_w - gap
            if left < pad:
              left = rect.left - tip_w - 10 if rect.left - tip_w - 10 >= pad else px + gap
          top = py - tip_h / 2
        else:
          left = px - tip_w / 2
          if dy < 0:
            top = py - tip_h - gap
            if top < pad:
              top = rect.bottom + 8 if rect.bottom + 8 + tip_h <= vh - pad else py + gap
          else:
            top = py + gap
            if top + tip_h > vh - pad:
              top = rect.top - tip_h - 8 if rect.top - tip_h - 8 >= pad else py - tip_h - gap

      # Clamp strictly inside viewport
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

  def _bind_tooltip_events(self, is_retry=False):
    try:
      if not is_retry:
        self._bind_attempts = 0
        self._cancel_bind_retry()

      self._ensure_tooltip()
      root_node = anvil.js.get_dom_node(self.plot_1)
      plot_el = root_node.querySelector(".js-plotly-plot")

      # On initial load Anvil mounts Plotly asynchronously, so retry briefly
      if plot_el is None or not hasattr(plot_el, "on"):
        if self._bind_attempts < 30:
          self._bind_attempts += 1
          self._bind_timer = window.setTimeout(
            lambda: self._bind_tooltip_events(is_retry=True), 100
          )
        return

      self._bind_timer = None
      if self._tooltip_bound_el is plot_el:
        return
      self._tooltip_bound_el = plot_el

      def on_hover(event_data):
        try:
          pts = event_data.points
          if not pts or len(pts) == 0:
            return
          idx = int(pts[0].curveNumber)
          if idx < 0 or idx >= len(self._pie_items):
            return
          item = self._pie_items[idx]
          el = self._ensure_tooltip()
          if el is None:
            return
          el.innerHTML = self._build_tooltip_html(item)
          el.style.visibility = "hidden"
          el.classList.add("is-visible")
          self._position_tooltip(el, plot_el, event_data)
          el.style.visibility = "visible"
        except Exception:
          pass

      def on_unhover(_event_data=None):
        self._hide_tooltip()

      plot_el.on("plotly_hover", on_hover)
      plot_el.on("plotly_unhover", on_unhover)
      plot_el.on("plotly_click", on_hover)

      if self._scroll_hide_handler is None:
        self._scroll_hide_handler = lambda *_a: self._hide_tooltip()
        prev_scroll = getattr(window, "_hem_pie_scroll_hide", None)
        if prev_scroll is not None:
          window.removeEventListener("scroll", prev_scroll, True)
        window._hem_pie_scroll_hide = self._scroll_hide_handler
        window.addEventListener("scroll", self._scroll_hide_handler, True)

      if self._outside_click_handler is None:
        def on_doc_click(ev):
          try:
            target = getattr(ev, "target", None)
            if target is not None and not plot_el.contains(target):
              self._hide_tooltip()
          except Exception:
            self._hide_tooltip()

        self._outside_click_handler = on_doc_click
        prev_click = getattr(window, "_hem_pie_doc_click", None)
        if prev_click is not None:
          document.removeEventListener("click", prev_click)
        window._hem_pie_doc_click = self._outside_click_handler
        document.addEventListener("click", self._outside_click_handler)
    except Exception:
      if self._bind_attempts < 30:
        self._bind_attempts += 1
        try:
          self._bind_timer = window.setTimeout(
            lambda: self._bind_tooltip_events(is_retry=True), 100
          )
        except Exception:
          pass

  def _get_breakpoint(self):
    try:
      w = window.innerWidth
    except Exception:
      return "desktop"
    if w < 420:
      return "small_mobile"
    if w < 768:
      return "mobile"
    if w < 1024:
      return "tablet"
    return "desktop"

  @handle("plot_1", "show")
  def plot_1_show(self, **event_args):
    data = anvil.server.call("get_expense_pie_data")
    if not data:
      return
    self._pie_data = data
    self.draw_pie_chart()
    self._attach_resize_listener()

  def _attach_resize_listener(self):
    if self._resize_handler is not None:
      return
    try:
      prev = getattr(window, "_hem_stats_resize_handler", None)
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
          if not self._pie_data or not self.plot_1.visible:
            return
          bp = self._get_breakpoint()
          if bp != self._last_breakpoint:
            self.draw_pie_chart()
          else:
            try:
              self.plot_1.redraw()
            except Exception:
              pass

        self._resize_timer = window.setTimeout(refresh, 180)

      self._resize_handler = on_resize
      window._hem_stats_resize_handler = on_resize
      window.addEventListener("resize", self._resize_handler)
    except Exception:
      pass

  def draw_pie_chart(self):
    data = self._pie_data
    if not data:
      return

    bp = self._get_breakpoint()
    self._last_breakpoint = bp
    small_mob = bp == "small_mobile"
    mob = bp in ("small_mobile", "mobile")
    tablet = bp == "tablet"

    chart_height = 280 if small_mob else (320 if mob else (380 if tablet else 420))
    line_width = 10 if small_mob else (12 if mob else 14)
    title_font = 12 if small_mob else (13 if mob else 15)
    amount_font = 18 if small_mob else (21 if mob else 26)
    pad_margin = 10 if small_mob else (14 if mob else 20)

    try:
      self.plot_1.height = chart_height
    except Exception:
      pass

    total = sum(item["amount"] for item in data)

    # Biggest first
    items = sorted(data, key=lambda x: -x["amount"])
    self._pie_items = items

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

    # One rounded arc per item (hover handled by custom compact HTML tooltip)
    traces, start = [], 90
    for i, (item, w) in enumerate(zip(items, weights)):
      span = 360 * w / wsum
      pad = min(4, span / 3)
      n = int(span * 2) + 2
      angles = [
        math.radians(start - pad - (span - 2 * pad) * k / (n - 1)) for k in range(n)
      ]
      start -= span
      traces.append(
        go.Scatter(
          x=[math.cos(a) for a in angles],
          y=[math.sin(a) for a in angles],
          mode="lines",
          line=dict(color=colors[i], width=line_width, shape="spline"),
          hoverinfo="none",
        )
      )

    self.plot_1.data = traces
    self.plot_1.layout = {
      "autosize": True,
      "height": chart_height,
      "showlegend": False,
      "paper_bgcolor": "rgba(0,0,0,0)",
      "plot_bgcolor": "rgba(0,0,0,0)",
      "margin": {"t": pad_margin, "b": pad_margin, "l": pad_margin, "r": pad_margin},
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
          "font": {"size": title_font, "color": "#8892a8"},
        },
        {
          "text": "<b>Rs %s</b>" % format(total, ",.0f"),
          "showarrow": False,
          "x": 0.5,
          "y": 0.46,
          "xref": "paper",
          "yref": "paper",
          "font": {"size": amount_font, "color": "#e8ecf5"},
        },
      ],
      "hoverlabel": {
        "bgcolor": "#111a30",
        "bordercolor": "#28345a",
        "align": "left",
        "font": {
          "color": "#e8ecf5",
          "size": 11 if mob else 13,
        },
      },
    }
    self.plot_1.config = {"responsive": True, "displayModeBar": False}
    try:
      self.plot_1.redraw()
    except Exception:
      pass
    self._bind_tooltip_events()
