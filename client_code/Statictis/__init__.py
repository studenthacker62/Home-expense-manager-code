from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server
from ._anvil_designer import StatictisTemplate
from plotly import graph_objects as go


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
    self.label_7.text = str(total)
    self.label_13.text = str(expensive_thing)
    self.label_15.text = str(expensive_thing_amount)
    self.label_8.text = f"{day}-{month}-{year}"
    self.label_9.text = str(highest_month)
    self.label_10.text = str(monthly_average)
    self.label_17.text = str(highest_month_amount)
    self.label_19.text = str(highest_day_amount)

  @handle("outlined_button_1", "click")
  def outlined_button_1_click(self, **event_args):
    """This method is called when the button is clicked"""
    open_form("Dashboard")

  @handle("plot_1", "show")
  def plot_1_show(self, **event_args):
    """This method is called when the Plot is shown on the screen"""
    rows = anvil.server.call("get_expense_pie_data")
    things = [r["thing"] for r in rows]
    amounts = [r["amount"] for r in rows]
    self.plot_1.data = [
      go.Pie(
        labels=things,
        values=amounts,
        hole=0.3,
        textinfo="label+percent",
        hovertemplate="Thing: %{label}<br>"
        "Amount: Rs. %{value}<br>"
        "Percentage: %{percent}"
        "<extra></extra>",
      )
    ]
    self.plot_1.layout = {
      "title": "Expense Distribution",
      "showlegend": True,
      "margin": {"t": 50},
    }
