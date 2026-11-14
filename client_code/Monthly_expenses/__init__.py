from ._anvil_designer import Monthly_expensesTemplate
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server


class Monthly_expenses(Monthly_expensesTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    super().__init__(**properties)
    self.repeating_panel_1.items = anvil.server.call("monthly_expense_summary")

    # Any code you write here will run before the form opens.

  @handle("outlined_button_1", "click")
  def outlined_button_1_click(self, **event_args):
    """This method is called when the button is clicked"""
    open_form("Dashboard")
