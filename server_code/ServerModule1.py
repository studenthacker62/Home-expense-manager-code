import calendar
from datetime import datetime
from zoneinfo import ZoneInfo

import anvil.email
import anvil.server
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


@anvil.server.callable
def add_expense(amount, thing, type):
  now = datetime.now(ZoneInfo("Asia/Karachi"))
  app_tables.expense_table.add_row(Amount=amount, Things=thing, Time=now, Type=type)


@anvil.server.callable
def add_yearly_total():
  now = datetime.now(ZoneInfo("Asia/Karachi"))
  rows = app_tables.expense_table.search(q.fetch_only("Time", "Amount"))
  total = 0
  for row in rows:
    if row["Time"].year == now.year:
      total += row["Amount"] or 0
  return total


@anvil.server.callable
def add_monthly_total():
  now = datetime.now(ZoneInfo("Asia/Karachi"))
  rows = app_tables.expense_table.search(q.fetch_only("Time", "Amount"))
  total = 0
  for row in rows:
    if row["Time"].month == now.month and row["Time"].year == now.year:
      total += row["Amount"] or 0
  return total


@anvil.server.callable
def add_daily_total():
  now = datetime.now(ZoneInfo("Asia/Karachi"))
  rows = app_tables.expense_table.search(q.fetch_only("Time", "Amount"))
  total = 0
  for row in rows:
    if (
      row["Time"].month == now.month
      and row["Time"].year == now.year
      and row["Time"].day == now.day
    ):
      total += row["Amount"] or 0
  return total


@anvil.server.callable
def monthly_expense_summary():
  expenses = app_tables.expense_table.search(q.fetch_only("Time", "Amount"))
  monthly_totals: dict[tuple[int, int, str], int] = {}

  for row in expenses:
    month = int(row["Time"].month)
    year = int(row["Time"].year)
    amount = row["Amount"] or 0

    key = (year, month)
    monthly_totals[key] = monthly_totals.get(key, 0) + amount

  result = []
  for key, amount in sorted(monthly_totals.items(), reverse=True):
    # amount is total after adding expenses of every month
    result.append({
      "month_name": calendar.month_name[key[1]],
      "year": key[0],
      "total": amount,
    })

  return result


@anvil.server.callable
def daily_expense_summary(selected_date=None):
  expenses = app_tables.expense_table.search()

  daily_totals: dict[tuple[int, int, int], int] = {}
  daily_things: dict[tuple[int, int, int, str], list[dict]] = {}
  # daily_totals = {
  #     (2026, 10, 13): 500,
  #     (2026, 10, 14): 300
  # }

  for row in expenses:
    expense_time = row["Time"]

    day = int(expense_time.day)
    month = int(expense_time.month)
    year = int(expense_time.year)

    type = row["Type"]
    amount = row["Amount"] or 0
    things = row["Things"]
    if selected_date is not None:
      if (
        day != selected_date.day
        or month != selected_date.month
        or year != selected_date.year
      ):
        continue

    key = (year, month, day, type)
    daily_totals[key] = daily_totals.get(key, 0) + amount
    daily_things.setdefault(key, []).append({
      "things": things,
      "amount": amount,
      "type": type,
    })

  result = []
  for key, amount in sorted(daily_totals.items(), reverse=True):
    year, month, day, type = key
    # amount is total after adding expenses of every month
    result.append({
      "day": day,
      "day_name": calendar.day_name[datetime(year, month, day).weekday()],
      "month_name": calendar.month_name[month],
      "year": year,
      "type": type,
      "total": amount,
      "things": daily_things[key],
    })

  return result


@anvil.server.callable
def get_expense_points():
  rows = app_tables.expense_table.search(tables.order_by("Time"))
  return [
    {"time": r["Time"], "amount": r["Amount"], "thing": r["Things"], "type": r["Type"]}
    for r in rows
  ]


TYPE_COLUMN = "Type"


@anvil.server.callable
def get_expense_pie_data():
  rows = app_tables.expense_table.search()
  total = {}
  travel_total = 0
  travel_details = {}
  for row in rows:
    thing = row["Things"]
    amount = row["Amount"]

    if row[TYPE_COLUMN] == "Travel":
      travel_total += amount
      travel_details[thing] = travel_details.get(thing, 0) + amount
    else:  # "Regular" or blank (None)
      total[thing] = total.get(thing, 0) + amount
  grand_total = sum(total.values()) + travel_total
  if grand_total == 0:
    return []
  result = [
    {
      "thing": thing,
      "amount": amount,
      "percent": round(amount / grand_total * 100, 1),
      "details": None,
    }
    for thing, amount in total.items()
  ]
  if travel_total > 0:
    result.append({
      "thing": "Travel",
      "amount": travel_total,
      "percent": round(travel_total / grand_total * 100, 1),
      "details": [
        {
          "thing": thing,
          "amount": amount,
          "percent": round(amount / travel_total * 100, 1),
        }
        for thing, amount in travel_details.items()
      ],
    })

  return result

  return [{"thing": thing, "amount": amount} for thing, amount in total.items()]


@anvil.server.callable
def get_stats():
  rows = app_tables.expense_table.search(q.fetch_only("Things", "Amount", "Time"))

  expensive = {}
  expensive_thing_amount = 0
  expensive_thing = None
  total = 0
  daily_spending = {}

  # for finding expensive_thing_amount expensive_thing
  for row in rows:
    thing = row["Things"]
    amount = row["Amount"]
    expensive[thing] = amount

  for thing, amount in expensive.items():
    if amount > expensive_thing_amount:
      expensive_thing_amount = amount
      expensive_thing = thing

  for row in rows:
    time = row["Time"]
    day = time.day
    month = time.month
    year = time.year
    amount = row["Amount"]
    key = (year, month, day)
    daily_spending[key] = daily_spending.get(key, 0) + amount

  highest_day = None
  highest_day_amount = 0

  # for finding day with highest spending
  for date, amount in daily_spending.items():
    if amount > highest_day_amount:
      highest_day_amount = amount
      highest_day = date

  # for calculating total
  for row in rows:
    amount = row["Amount"]
    total += amount
  # for calculatig average of months:

  spending_per_month = {}
  for row in rows:
    time = row["Time"]
    month = time.month
    year = time.year
    amount = row["Amount"]
    key = (month, year)
    spending_per_month[key] = spending_per_month.get(key, 0) + amount

  monthly_average = 0
  no_of_months = 0
  highest_month = None
  highest_month_amount = 0

  for (month, year), amount in spending_per_month.items():
    if amount > highest_month_amount:
      highest_month_amount = amount
      highest_month = month

  if highest_month is not None:
    highest_month = calendar.month_name[highest_month]
  no_of_months = len(spending_per_month)
  if no_of_months > 0:
    monthly_average = sum(spending_per_month.values()) / no_of_months

  return (
    total,
    expensive_thing_amount,
    expensive_thing,
    highest_day,
    highest_month,
    highest_month_amount,
    monthly_average,
    highest_day_amount,
  )
