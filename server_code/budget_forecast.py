"""Summarize replacement plans using the existing inventory fields."""

from datetime import date
from math import ceil

import anvil.server
from anvil.tables import app_tables

from .inventory_workspace import require_user
from .asset_values import replacement_value, unit_quantity, valid_number, valid_year


def replacement_year(asset):
  target = asset['target_replacement_year']
  if valid_year(target):
    return int(target)
  purchased = asset['purchase_date']
  category = asset['category']
  lifespan = asset['expected_lifespan_years']
  if lifespan is None and category:
    lifespan = category['typical_lifespan_years']
  if purchased and purchased <= date.today() and valid_number(lifespan) and lifespan > 0:
    estimated = purchased.year + ceil(lifespan)
    if valid_year(estimated):
      return estimated
  return None


def summarize_forecast(assets, current_year):
  years = range(current_year - 1, current_year + 4)
  groups = {year: {'count': 0, 'units': 0, 'unknown_quantity': 0, 'known_cost': 0, 'missing_cost': 0} for year in years}
  unscheduled = later = 0
  for asset in assets:
    if (asset['status'] or '').strip().lower() in ('retired', 'disposed'):
      continue
    year = replacement_year(asset)
    if year is None:
      unscheduled += 1
      continue
    if year > current_year + 3:
      later += 1
      continue
    group = groups[max(current_year - 1, year)]
    group['count'] += 1
    units = unit_quantity(asset)
    if units is None:
      group['unknown_quantity'] += 1
    else:
      group['units'] += units
    cost = replacement_value(asset)
    if cost is None:
      group['missing_cost'] += 1
    else:
      group['known_cost'] += cost
  return {
    'groups': [{'label': label, **groups[year]} for label, year in
               [('Overdue', current_year - 1)] + [(str(year), year) for year in range(current_year, current_year + 4)]],
    'unscheduled': unscheduled, 'later': later,
  }


@anvil.server.callable
def inventory_budget_forecast(current_year=None):
  require_user()
  return summarize_forecast(app_tables.assets.search(), current_year or date.today().year)
