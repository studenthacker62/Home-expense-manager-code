from ._anvil_designer import Monthly_expensesTemplate
from anvil import *

class Monthly_expenses(Monthly_expensesTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    super().__init__(**properties)

    # Any code you write here will run before the form opens.
