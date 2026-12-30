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
    self._pie_arcs = []
    self._tooltip_el = None
    self._tooltip_bound_el = None
    self._active_arc_idx = None
    self._tooltip_pinned = False
    self._last_touch_ts = 0
    self._touch_start_xy = None
    self._touch_moved = False
    self._scroll_hide_handler = None
    self._outside_click_handler = None
    self._last_breakpoint = None
    self._resize_timer = None
    self._resize_handler = None

  @handle("outlined_button_1", "click")
  def outlined_button_1_click(self, **event_args):
    """This method is called when the button is clicked"""
    self._hide_tooltip()
    open_form("Dashboard")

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
        existing.setAttribute("role", "tooltip")
        if "hem-pie-tooltip" not in (existing.getAttribute("class") or ""):
          existing.classList.add("hem-pie-tooltip")
        self._tooltip_el = existing
        return existing
      el = document.createElement("div")
      el.id = "hem-pie-tooltip"
      el.setAttribute("class", "hem-pie-tooltip")
      el.setAttribute("role", "tooltip")
      document.body.appendChild(el)
      self._tooltip_el = el
      return el
    except Exception:
      return None

  def _hide_tooltip(self, *_args):
    try:
      self._active_arc_idx = None
      self._tooltip_pinned = False
      if self._tooltip_el is not None:
        self._tooltip_el.classList.remove("is-visible")
        self._tooltip_el.classList.remove("is-pinned")
        self._tooltip_el.style.visibility = "hidden"
    except Exception:
      pass

  def _build_tooltip_html(self, item, pinned=False):
    name = self._escape_html(item["thing"])
    amount = format(item["amount"], ",.0f")
    percent = "%.2f%%" % item["percent"]

    close_btn = (
      '<button type="button" class="hem-tt-close" aria-label="Close tooltip">&times;</button>'
      if pinned
      else ""
    )

    html = (
      '<div class="hem-tt-header">'
      '<span class="hem-tt-name">%s</span>'
      '<div class="hem-tt-header-right">'
      '<span class="hem-tt-pct">%s</span>'
      '%s'
      '</div>'
      '</div>'
      '<div class="hem-tt-total">Rs. %s</div>'
    ) % (name, percent, close_btn, amount)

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

  def _position_tooltip_at(self, el, ring_rect, px, py):
    try:
      cx = ring_rect.left + ring_rect.width / 2
      cy = ring_rect.top + ring_rect.height / 2

      tip_rect = el.getBoundingClientRect()
      tip_w = tip_rect.width or 288
      tip_h = tip_rect.height or 100
      vw = window.innerWidth
      vh = window.innerHeight
      pad = 12
      gap = 18

      # On narrow phones, anchor cleanly below/above the ring so center total stays clear
      if vw < 640:
        left = (vw - tip_w) / 2
        if ring_rect.bottom + 10 + tip_h <= vh - pad:
          top = ring_rect.bottom + 10
        elif ring_rect.top - tip_h - 10 >= pad:
          top = ring_rect.top - tip_h - 10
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
              left = ring_rect.right + 10 if ring_rect.right + 10 + tip_w <= vw - pad else px - tip_w - gap
          else:
            left = px - tip_w - gap
            if left < pad:
              left = ring_rect.left - tip_w - 10 if ring_rect.left - tip_w - 10 >= pad else px + gap
          top = py - tip_h / 2
        else:
          left = px - tip_w / 2
          if dy < 0:
            top = py - tip_h - gap
            if top < pad:
              top = ring_rect.bottom + 10 if ring_rect.bottom + 10 + tip_h <= vh - pad else py + gap
          else:
            top = py + gap
            if top + tip_h > vh - pad:
              top = ring_rect.top - tip_h - 10 if ring_rect.top - tip_h - 10 >= pad else py - tip_h - gap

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

  def _hit_test_arc(self, root_node, px, py, touch=False):
    """Map viewport (px, py) to a donut arc index using exact ring geometry."""
    if not self._pie_arcs:
      return None, None
    try:
      plot_area = root_node.querySelector(".nsewdrag") or root_node.querySelector(".js-plotly-plot") or root_node
      rect = plot_area.getBoundingClientRect()
      if rect.width <= 0 or rect.height <= 0:
        return None, None

      cx = rect.left + rect.width / 2
      cy = rect.top + rect.height / 2
      # Axis range is [-1.22, 1.22] with scaleanchor='x', ring sits at unit radius 1.0
      ring_r = min(rect.width, rect.height) / 2.44
      dx = px - cx
      dy = py - cy
      dist = math.sqrt(dx * dx + dy * dy)

      # Slightly wider radial hit band for fingers on touchscreens
      band = 38 if touch else 30
      if abs(dist - ring_r) > band:
        return None, rect

      # Arcs start at 12 o'clock (90 deg math) and progress clockwise
      theta_deg = math.degrees(math.atan2(-dy, dx))
      cw_deg = (90.0 - theta_deg) % 360.0

      for idx, (cw_start, cw_end) in enumerate(self._pie_arcs):
        if cw_start <= cw_deg <= cw_end:
          return idx, rect
      return None, rect
    except Exception:
      return None, None

  def _show_tooltip_for_idx(self, idx, rect, px, py, pinned=False):
    if idx is None or idx < 0 or idx >= len(self._pie_items):
      return
    el = self._ensure_tooltip()
    if el is None:
      return
    if self._active_arc_idx != idx or self._tooltip_pinned != pinned:
      el.innerHTML = self._build_tooltip_html(self._pie_items[idx], pinned=pinned)
      self._active_arc_idx = idx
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
            if target is not None and hasattr(target, "closest") and target.closest(".hem-tt-close"):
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
        idx, rect = self._hit_test_arc(root_node, px, py, touch=is_touch)
        if idx is None:
          self._hide_tooltip()
          return
        if is_touch:
          try:
            ev.preventDefault()
          except Exception:
            pass
        # Toggle off if tapping the exact same already-pinned slice
        if (
          self._tooltip_pinned
          and self._active_arc_idx == idx
          and self._tooltip_el is not None
          and self._tooltip_el.classList.contains("is-visible")
        ):
          self._hide_tooltip()
          return
        self._show_tooltip_for_idx(idx, rect, px, py, pinned=True)

      def on_move(ev):
        # Ignore synthetic mousemove fired after touch gestures
        if self._now_ms() - self._last_touch_ts < 700:
          return
        # Keep mobile-tapped tooltip pinned until explicitly dismissed
        if self._tooltip_pinned:
          return
        px, py = get_xy(ev)
        if px is None or py is None:
          return
        idx, rect = self._hit_test_arc(root_node, px, py, touch=False)
        if idx is None:
          self._hide_tooltip()
          return
        self._show_tooltip_for_idx(idx, rect, px, py, pinned=False)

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
        # Only pin via click on touch-sized / coarse-pointer viewports; preserve desktop hover
        is_narrow = False
        try:
          is_narrow = window.innerWidth < 768
        except Exception:
          pass
        if is_narrow:
          handle_tap(ev, is_touch=True)
        else:
          handle_tap(ev, is_touch=False)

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
          # Keep pinned touch tooltips visible while user reads/scrolls
          if not self._tooltip_pinned:
            self._hide_tooltip()

        self._scroll_hide_handler = on_scroll
        prev_scroll = getattr(window, "_hem_pie_scroll_hide", None)
        if prev_scroll is not None:
          window.removeEventListener("scroll", prev_scroll, True)
        window._hem_pie_scroll_hide = self._scroll_hide_handler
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
        prev_click = getattr(window, "_hem_pie_doc_click", None)
        if prev_click is not None:
          document.removeEventListener("click", prev_click)
        window._hem_pie_doc_click = self._outside_click_handler
        document.addEventListener("click", self._outside_click_handler)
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
    n_items = len(data)
    if n_items <= 8:
      line_width = 18 if small_mob else (22 if mob else (25 if tablet else 28))
    elif n_items <= 12:
      line_width = 16 if small_mob else (19 if mob else (22 if tablet else 24))
    else:
      line_width = 14 if small_mob else (17 if mob else (19 if tablet else 21))
    title_font = 10 if small_mob else (11 if mob else (12 if tablet else 13))
    amount_font = 19 if small_mob else (22 if mob else (26 if tablet else 30))
    pad_margin = 10 if small_mob else (14 if mob else (16 if tablet else 20))
    axis_limit = 1.22

    try:
      self.plot_1.height = chart_height
    except Exception:
      pass

    total = sum(item["amount"] for item in data)

    # Biggest first
    items = sorted(data, key=lambda x: -x["amount"])
    self._pie_items = items

    # Vibrant, evenly saturated palette matching the reference doughnut
    palette = [
      "#06C8DB",  # cyan / turquoise
      "#9B6BFF",  # bright purple
      "#14C882",  # emerald green / teal
      "#FF4D6D",  # vivid coral pink
      "#FFB014",  # amber orange / gold
      "#22A7F5",  # bright sky blue
      "#14B8A6",  # bright teal
      "#F045A8",  # vibrant rose magenta
      "#5B7BFF",  # electric royal blue
      "#3FD05E",  # vivid lime green
      "#FF7A2F",  # warm bright tangerine
      "#C75CFF",  # vivid orchid purple
    ]
    colors = [palette[i % len(palette)] for i in range(len(items))]

    # Drawing size: at least 3% of the ring so tiny items stay visible
    weights = [max(it["amount"], 0.03 * total) for it in items]
    wsum = sum(weights)

    # Compute rounded-cap angular half-extent so gaps stay small and consistent
    est_inner = max(160, chart_height - 2 * pad_margin)
    est_ring_r = est_inner / (2 * axis_limit)
    cap_deg = math.degrees((line_width / 2.0) / est_ring_r)
    gap_deg = math.degrees(3.5 / est_ring_r)
    desired_pad = cap_deg + gap_deg / 2.0

    # Subtle dark outer/inner track framing the thick rounded segments
    track_angles = [math.radians(k * 2) for k in range(181)]
    traces = [
      go.Scatter(
        x=[math.cos(a) for a in track_angles],
        y=[math.sin(a) for a in track_angles],
        mode="lines",
        line=dict(color="#151f33", width=line_width + 4),
        hoverinfo="none",
      )
    ]

    # One thick rounded arc per item (store exact clockwise angular spans for hit-testing)
    arcs, start = [], 90
    for i, (item, w) in enumerate(zip(items, weights)):
      span = 360 * w / wsum
      cw_start = 90.0 - start
      cw_end = cw_start + span
      arcs.append((cw_start, cw_end))
      pad = min(desired_pad, max(0.6, span * 0.44))
      draw_span = max(0.4, span - 2 * pad)
      n = max(4, int(draw_span * 2) + 2)
      angles = [
        math.radians(start - pad - draw_span * k / (n - 1)) for k in range(n)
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
    self._pie_arcs = arcs

    self.plot_1.data = traces
    self.plot_1.layout = {
      "autosize": True,
      "height": chart_height,
      "showlegend": False,
      "dragmode": False,
      "paper_bgcolor": "rgba(0,0,0,0)",
      "plot_bgcolor": "rgba(0,0,0,0)",
      "margin": {"t": pad_margin, "b": pad_margin, "l": pad_margin, "r": pad_margin},
      "xaxis": {"visible": False, "range": [-axis_limit, axis_limit], "fixedrange": True},
      "yaxis": {
        "visible": False,
        "range": [-axis_limit, axis_limit],
        "scaleanchor": "x",
        "fixedrange": True,
      },
      "annotations": [
        {
          "text": "<b>TOTAL EXPENSES</b>",
          "showarrow": False,
          "x": 0.5,
          "y": 0.565,
          "xref": "paper",
          "yref": "paper",
          "font": {"size": title_font, "color": "#8e9bb3"},
        },
        {
          "text": "<b>Rs %s</b>" % format(total, ",.0f"),
          "showarrow": False,
          "x": 0.5,
          "y": 0.455,
          "xref": "paper",
          "yref": "paper",
          "font": {"size": amount_font, "color": "#ffffff"},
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
    self.plot_1.config = {
      "responsive": True,
      "displayModeBar": False,
      "scrollZoom": False,
      "doubleClick": False,
    }
    try:
      self.plot_1.redraw()
    except Exception:
      pass
    self._bind_tooltip_events()
