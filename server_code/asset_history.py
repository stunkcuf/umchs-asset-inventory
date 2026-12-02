"""Repair records and spending totals attached to inventory assets."""

from datetime import date
from decimal import Decimal, InvalidOperation

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from .inventory_workspace import require_user


def repair_table():
  return getattr(app_tables, 'asset_repairs', None)


def require_repair_table():
  table = repair_table()
  if table is None:
    raise ValueError('Repair history is waiting for the asset_repairs table to be added in Anvil.')
  return table


def asset_by_id(asset_id):
  asset = app_tables.assets.get_by_id(asset_id)
  if not asset:
    raise ValueError('This asset no longer exists.')
  return asset


@anvil.server.callable
def asset_repair_history(asset_id):
  require_user()
  asset = asset_by_id(asset_id)
  rows = require_repair_table().search(tables.order_by('repair_date', ascending=False), asset=asset)
  return [{
    'date': row['repair_date'].isoformat() if row['repair_date'] else 'Date unknown', 'description': row['description'],
    'location': row['location_name'], 'cost': row['cost'], 'work_order': row['work_order'],
  } for row in rows]


def repair_cost(value):
  if not (value or '').strip():
    return None
  try:
    amount = Decimal(value.strip())
    if not amount.is_finite() or amount < 0 or amount != amount.quantize(Decimal('0.01')):
      raise ValueError
  except (InvalidOperation, ValueError):
    raise ValueError('Enter a nonnegative repair cost with up to two decimal places.')
  converted = float(amount)
  if converted == float('inf'):
    raise ValueError('Enter a repair cost within the supported range.')
  return converted


@anvil.server.callable
@tables.in_transaction
def record_asset_repair(asset_id, repair_date, description, cost, work_order='', location_name='', allow_same_work_order=False):
  require_user()
  table = require_repair_table()
  asset = asset_by_id(asset_id)
  description = (description or '').strip()
  if not description or (repair_date is not None and
                         (not isinstance(repair_date, date) or repair_date > date.today())):
    raise ValueError('Enter a description and a valid completed date, or leave the date blank if unknown.')
  fields = {
    'asset': asset, 'repair_date': repair_date, 'description': description,
    'cost': repair_cost(cost), 'work_order': (work_order or '').strip(),
    'location_name': (location_name or '').strip(),
  }
  if next(iter(table.search(**fields)), None) is not None:
    return False
  ticket_key = ' '.join(fields['work_order'].casefold().split())
  if ticket_key and not allow_same_work_order:
    if any(' '.join((row['work_order'] or '').casefold().split()) == ticket_key
           for row in table.search(asset=asset)):
      return 'same_work_order'
  table.add_row(**fields)
  return True


@anvil.server.callable
def inventory_repair_spending(year):
  require_user()
  if not isinstance(year, int) or not 1900 <= year < 9999:
    raise ValueError('Enter a valid report year.')
  table = require_repair_table()
  locations = {}
  undated = {'count': 0, 'unknown': 0, 'total': Decimal(0)}
  for row in table.search():
    repaired = row['repair_date']
    if repaired is not None and repaired.year != year:
      continue
    if repaired is None:
      group = undated
    else:
      location = row['location_name'] or 'Location not recorded'
      group = locations.setdefault(location, {'location': location, 'count': 0, 'unknown': 0, 'total': Decimal(0)})
    group['count'] += 1
    if row['cost'] is None:
      group['unknown'] += 1
    else:
      group['total'] += Decimal(str(row['cost']))
  return {
    'locations': [{**group, 'total': float(group['total'])} for _, group in sorted(locations.items())],
    'undated': {**undated, 'total': float(undated['total'])},
  }


@anvil.server.callable
@tables.in_transaction
def delete_asset_without_repairs(asset_id):
  require_user()
  asset = asset_by_id(asset_id)
  table = repair_table()
  if table is not None and next(iter(table.search(asset=asset)), None) is not None:
    raise ValueError('This asset has repair history. Set its status to Retired or Disposed to keep the record.')
  history = getattr(app_tables, 'asset_transfer_history', None)
  if history is not None and next(iter(history.search(asset=asset)), None) is not None:
    raise ValueError('This asset has transfer history. Retire or dispose of it to keep the record.')
  profiles = getattr(app_tables, 'asset_storage_profiles', None)
  profile = profiles.get(asset=asset) if profiles is not None else None
  if profile:
    profile.delete()
  asset.delete()
