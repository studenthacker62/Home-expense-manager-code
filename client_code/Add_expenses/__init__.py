from ._anvil_designer import Add_expensesTemplate
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server


class Add_expenses(Add_expensesTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    super().__init__(**properties)
    # Any code you write here will run before the form opens.

  @handle("back_button", "click")
  def back_button_click(self, **event_args):
    """This method is called when the button is clicked"""
    open_form("Dashboard")

  @handle("Enter_button", "click")
  def Enter_button_click(self, **event_args):
    """This method is called when the button is clicked"""
    amount = self.amount_text_box.text
    thing = self.things_drop_down.selected_value

    if amount is None:
      Notification("Please enter amount").show()
      return
    if amount <= 0:
      Notification("Please enter positive amount").show()
      return
    if type(amount) is float:
      Notification("Please enter integer").show()
      return
    if not thing:
      Notification("Please select category").show()
      return

    anvil.server.call("add_expense", amount, thing)
    Notification("Expense is added").show()
    self.clear_inputs()

  def clear_inputs(self):
    self.amount_text_box.text = None
    self.things_drop_down.selected_value = None

  @handle("traveling", "click")
  def traveling_click(self, **event_args):
    """This method is called when the button is clicked"""
    pass  # Write Code Here
