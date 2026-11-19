from ._anvil_designer import ItemTemplate2Template
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server


class ItemTemplate2(ItemTemplate2Template):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    super().__init__(**properties)
    month = self.item["month_name"]
    year = self.item["year"]
    total = self.item["total"]
    
    self.label_1.text = f"{month} {year} spending: Rs.{total:,.0f}"

    # Any code you write here will run before the form opens.
