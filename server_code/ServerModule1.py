import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.email
import anvil.server
from datetime import datetime
from zoneinfo import ZoneInfo


@anvil.server.callable
def add_expense(amount, thing):
  app_tables.expense_table.add_row(
    Amount=amount, Things=thing, Time=datetime.now(ZoneInfo("Asia/Karachi"))
  )
