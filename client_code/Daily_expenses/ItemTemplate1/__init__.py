from ._anvil_designer import ItemTemplate1Template
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server


class ItemTemplate1(ItemTemplate1Template):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    super().__init__(**properties)

    day_name = self.item["day_name"]
    things = self.item["things"]
    day = self.item["day"]
    type=self.item["type"]
    month = self.item["month_name"]
    year = self.item["year"]
    total = self.item["total"]

    self.label_1.text = f"{day_name}, {day} {month} {year} spending: Rs.{total:,.0f} ({type})"
    self.label_4.text = "\n\n".join(t["things"] for t in things)
    self.label_5.text = "\n\n".join(f"Rs.{t['amount']:,.0f}" for t in things)

  # Any code you write here will run before the form opens.
