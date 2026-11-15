import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.email
import anvil.server
from datetime import datetime
from zoneinfo import ZoneInfo
import calendar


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


@anvil.server.callable
def monthly_expense_summary():
  expenses = app_tables.expense_table.search(
    q.fetch_only("Month", "Year", "Amount")
  )
  monthly_totals: dict[tuple[int, int], float] = {}

  for row in expenses:
    month = int(row["Month"])
    year = int(row["Year"])
    amount = row["Amount"] or 0.0

    key = (year, month)
    if key not in monthly_totals:
      monthly_totals[key] = 0.0
    monthly_totals[key] += amount
    
  result = []
  for key, amount in sorted(monthly_totals.items()):
    # amount is total after adding expenses of every month
    result.append({
      "month_name": calendar.month_name[key[1]],
      "year": key[0],
      "total": amount,
    })

  return result
