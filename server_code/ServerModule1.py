import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.email
import anvil.server
from datetime import datetime
from zoneinfo import ZoneInfo


@anvil.server.callable
def add_expense(amount, thing):
  now = datetime.now(ZoneInfo("Asia/Karachi"))
  app_tables.expense_table.add_row(
    Amount=amount, Things=thing, Time=now, Month=now.month, Day=now.day, Year=now.year
  )


@anvil.server.callable
def add_yearly_total():
  now = datetime.now(ZoneInfo("Asia/Karachi"))
  rows = app_tables.expense_table.search(Year=now.year)
  total = 0
  for row in rows:
    total += row["Amount"] or 0
  return total


@anvil.server.callable
def add_monthly_total():
  now = datetime.now(ZoneInfo("Asia/Karachi"))
  rows = app_tables.expense_table.search(Month=now.month, Year=now.year)
  total = 0
  for row in rows:
    total += row["Amount"] or 0
  return total


@anvil.server.callable
def add_daily_total():
  now = datetime.now(ZoneInfo("Asia/Karachi"))
  rows = app_tables.expense_table.search(Day=now.day, Month=now.month, Year=now.year)
  total = 0
  for row in rows:
    total += row["Amount"] or 0
  return total
