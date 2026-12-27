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
    expense_type = self.item["type"]
    month = self.item["month_name"]
    year = self.item["year"]
    total = self.item["total"]

    # Keep original component texts populated and components intact
    self.label_1.text = f"{day_name}, {day} {month} {year} spending: Rs.{total:,.0f} ({expense_type})"
    self.label_4.text = "\n\n".join(t["things"] for t in things)
    self.label_5.text = "\n\n".join(f"Rs.{t['amount']:,.0f}" for t in things)

    # Render clean, structured mobile-friendly day card & row-divided table
    self.label_1.visible = False
    self.outlined_card_2.visible = False
    self.outlined_card_3.visible = False
    self.spacer_1.visible = False

    badge_role = (
      "daily-badge-travel" if expense_type == "Travel" else "daily-badge-regular"
    )

    header = ColumnPanel(role="daily-header")
    header.add_component(
      Label(text=f"{day_name}, {day} {month} {year}", role="daily-date")
    )
    meta = FlowPanel(role="daily-meta", spacing="none")
    meta.add_component(Label(text=f"Rs.{total:,.0f}", role="daily-total"))
    meta.add_component(Label(text=str(expense_type), role=badge_role))
    header.add_component(meta)
    self.add_component(header)

    table = ColumnPanel(role="daily-table")
    thead = FlowPanel(role="daily-table-head", spacing="none")
    thead.add_component(Label(text="Products / Services", role="daily-th-left"))
    thead.add_component(Label(text="Price", role="daily-th-right"))
    table.add_component(thead)

    for idx, t in enumerate(things):
      row_role = (
        "daily-table-row-last" if idx == len(things) - 1 else "daily-table-row"
      )
      row = FlowPanel(role=row_role, spacing="none")
      row.add_component(Label(text=str(t["things"]), role="daily-td-name"))
      row.add_component(Label(text=f"Rs.{t['amount']:,.0f}", role="daily-td-price"))
      table.add_component(row)

    self.add_component(table)

  # Any code you write here will run before the form opens.
