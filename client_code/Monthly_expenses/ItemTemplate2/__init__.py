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

    # Keep original component populated and intact
    self.label_1.text = f"{month} {year} spending: Rs.{total:,.0f}"
    self.outlined_card_1.visible = False

    # Minimal Bordered Row: Month/Year + subtle subtitle on left, total on right
    row = FlowPanel(role="monthly-row", spacing="none")

    left = ColumnPanel(role="monthly-left")
    left.add_component(Label(text=f"{month} {year}", role="monthly-name"))
    left.add_component(Label(text="Monthly spending", role="monthly-sub"))

    row.add_component(left)
    row.add_component(Label(text=f"Rs.{total:,.0f}", role="monthly-amount", align="right"))
    self.add_component(row)

    # Any code you write here will run before the form opens.
