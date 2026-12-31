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
    self.expense_type = "Regular"
    self._apply_expense_type("Regular")

  def _apply_expense_type(self, expense_type):
    """Switch active expense type styling and form heading in place."""
    self.expense_type = expense_type
    is_regular = expense_type == "Regular"

    self.regular.role = "ae-type-on" if is_regular else "ae-type-off"
    self.traveling.role = "ae-type-off" if is_regular else "ae-type-on"
    self.form_heading_label.text = (
      "Regular Expense" if is_regular else "Traveling Expense"
    )
    self.outlined_card_1.visible = True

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
    if self.expense_type == "Travel":
      anvil.server.call("add_expense", amount, thing, "Travel")
    elif self.expense_type == "Regular":
      anvil.server.call("add_expense", amount, thing, "Regular")
    else:
      Notification("Please select expense type").show()
      return

    Notification("Expense is added").show()
    self.clear_inputs()

  def clear_inputs(self):
    self.amount_text_box.text = None
    self.things_drop_down.selected_value = None
    self._apply_expense_type(self.expense_type or "Regular")

  @handle("traveling", "click")
  def traveling_click(self, **event_args):
    """Select Traveling expense type."""
    if self.expense_type != "Travel":
      self._apply_expense_type("Travel")

  @handle("regular", "click")
  def regular_click(self, **event_args):
    """Select Regular expense type."""
    if self.expense_type != "Regular":
      self._apply_expense_type("Regular")
