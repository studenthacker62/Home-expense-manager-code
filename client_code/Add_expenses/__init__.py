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
    if self.expense_type == "Travel":
      anvil.server.call("add_expense", amount, thing, "Travel")
    elif self.expense_type == "Regular":
      anvil.server.call("add_expense", amount, thing, "Regular")

    Notification("Expense is added").show()
    self.clear_inputs()

  def clear_inputs(self):
    self.amount_text_box.text = None
    self.things_drop_down.selected_value = None
    self.outlined_card_1.visible = False
    self.regular.role = "select_off"
    self.regular.icon = ""
    self.traveling.role = "select_off"
    self.traveling.icon = ""

  @handle("traveling", "click")
  def traveling_click(self, **event_args):
    """Toggle Traveling. Only one of Regular / Traveling can be selected."""
    if self.traveling.role == "select_on":
      # Pressed again: deselect
      self.traveling.role = "select_off"
      self.traveling.icon = ""
      self.expense_type = None
      self.outlined_card_1.visible = False
    else:
      # Select Traveling, deselect Regular
      self.traveling.role = "select_on"
      self.traveling.icon = "fa:check"
      self.regular.role = "select_off"
      self.regular.icon = ""
      self.expense_type = "Travel"
      self.outlined_card_1.visible = True

  @handle("regular", "click")
  def regular_click(self, **event_args):
    """Toggle Regular. Only one of Regular / Traveling can be selected."""
    if self.regular.role == "select_on":
      # Pressed again: deselect
      self.regular.role = "select_off"
      self.regular.icon = ""
      self.expense_type = None
      self.outlined_card_1.visible = False
    else:
      # Select Regular, deselect Traveling
      self.regular.role = "select_on"
      self.regular.icon = "fa:check"
      self.traveling.role = "select_off"
      self.traveling.icon = ""
      self.expense_type = "Regular"
      self.outlined_card_1.visible = True
    # self.clear_inputs()

