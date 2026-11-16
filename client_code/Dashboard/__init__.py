from ._anvil_designer import DashboardTemplate
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server
import plotly.graph_objects as go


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
    """This method is called when the Plot is shown on the screen"""
    rows = anvil.server.call("get_expense_points")
    xs = [r["time"] for r in rows]
    ys = [r["amount"] for r in rows]
    self.plot_1.data = [
      go.Scatter(
        x=xs,
        y=ys,
        mode="lines+markers",
        name="Expenses",
        text=[r["thing"] for r in rows],
        hovertemplate="%{text}<br>%{y}<br>%{x}<extra></extra>",
        line=dict(color="#6750A4", width=2),
      )
    ]
    self.plot_1.layout = {
      "title": "Expenses",
      "xaxis": {"title": "Time", "hoverformat": "%I:%M %p"},
      "yaxis": {"title": "Amount"},
      "margin": {"t": 50},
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
