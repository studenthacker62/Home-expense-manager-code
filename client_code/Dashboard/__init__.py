from ._anvil_designer import DashboardTemplate
from anvil import *
import plotly.graph_objects as go


class Dashboard(DashboardTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    super().__init__(**properties)

    # Any code you write here will run before the form opens.

  @handle("outlined_button_1", "click")
  def outlined_button_1_click(self, **event_args):
    """This method is called when the button is clicked"""
    open_form("Add_expenses")

  @handle("outlined_button_2", "click")
  def outlined_button_2_click(self, **event_args):
    """This method is called when the button is clicked"""
    open_form('Daily_expenses')

  @handle("outlined_button_3", "click")
  def outlined_button_3_click(self, **event_args):
    """This method is called when the button is clicked"""
    open_form('Monthly_expenses')
