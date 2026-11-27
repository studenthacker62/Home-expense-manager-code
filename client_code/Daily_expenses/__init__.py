from ._anvil_designer import Daily_expensesTemplate
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server


class Daily_expenses(Daily_expensesTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    super().__init__(**properties)
    self.all_expenses = anvil.server.call("daily_expense_summary")
    self.repeating_panel_1.items = self.all_expenses

    # Any code you write here will run before the form opens.

  @handle("outlined_button_1", "click")
  def outlined_button_1_click(self, **event_args):
    """This method is called when the button is clicked"""
    open_form("Dashboard")

  @handle("date_picker_1", "change")
  def date_picker_1_change(self, **event_args):
    """This method is called when the selected date changes"""
    pass  # Write Code Here

  @handle("search", "click")
  def search_click(self, **event_args):
    """This method is called when the button is clicked"""
    selected_date = self.date_picker_1.date

    if selected_date is None:
      self.repeating_panel_1.items = self.all_expenses
      return

    results = anvil.server.call("daily_expense_summary", selected_date)
    self.repeating_panel_1.items = results
