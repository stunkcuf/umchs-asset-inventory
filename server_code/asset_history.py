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
  return [repair_details(row) for row in rows]


def repair_review_reasons(row):
  reasons = []
  for field, label in (('repair_date', 'Date unknown'), ('description', 'Description missing'),
                       ('cost', 'Cost unknown'), ('location_name', 'Location missing')):
    if row[field] is None or row[field] == '':
      reasons.append(label)
  if row['review_status'] == 'Possible duplicate':
    reasons.append('Verify whether this is a separate expense')
  return reasons


def repair_details(row):
  return {
    'id': row.get_id(), 'date': row['repair_date'].isoformat() if row['repair_date'] else 'Date unknown',
    'repair_date': row['repair_date'], 'description': row['description'],
    'location': row['location_name'], 'cost': row['cost'], 'work_order': row['work_order'],
    'status': row['review_status'], 'reasons': repair_review_reasons(row),
  }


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


def repair_fields(asset, repair_date, description, cost, work_order, location_name):
  if repair_date is not None and (not isinstance(repair_date, date) or repair_date > date.today()):
    raise ValueError('Choose a completed date or leave it blank.')
  return {
    'asset': asset, 'repair_date': repair_date, 'description': (description or '').strip(),
    'cost': repair_cost(cost), 'work_order': (work_order or '').strip(),
    'location_name': (location_name or '').strip(),
  }


def repair_text_key(value):
  return ' '.join((value or '').casefold().split())


def repairs_match(row, fields):
  ticket_key = repair_text_key(fields['work_order'])
  if ticket_key and repair_text_key(row['work_order']) == ticket_key:
    return True
  return (
    all(repair_text_key(row[field]) == repair_text_key(fields[field])
        for field in ('description', 'location_name', 'work_order'))
    and all(row[field] == fields[field] for field in ('repair_date', 'cost'))
  )


@anvil.server.callable
def related_asset_repairs(repair_id):
  require_user()
  table = require_repair_table()
  target = table.get_by_id(repair_id)
  if not target or not target['asset']:
    return []
  return [repair_details(row) for row in table.search(asset=target['asset'])
          if row.get_id() != repair_id and repairs_match(row, target)]


@anvil.server.callable
@tables.in_transaction
def record_asset_repair(asset_id, repair_date, description, cost, work_order='', location_name=''):
  require_user()
  table = require_repair_table()
  asset = asset_by_id(asset_id)
  fields = repair_fields(asset, repair_date, description, cost, work_order, location_name)
  if not any(fields[field] not in (None, '') for field in ('repair_date', 'description', 'cost', 'work_order', 'location_name')):
    raise ValueError('Enter any known repair detail.')
  possible_duplicate = any(repairs_match(row, fields) for row in table.search(asset=asset))
  row = table.add_row(**fields, review_status='Possible duplicate' if possible_duplicate else None)
  return repair_details(row)


@anvil.server.callable
@tables.in_transaction
def review_asset_repair(repair_id, original, repair_date, description, cost, work_order, location_name, decision):
  require_user()
  row = require_repair_table().get_by_id(repair_id)
  if not row or repair_details(row) != original:
    raise ValueError('This repair changed. Reopen it before reviewing.')
  if decision not in ('Separate expense', 'Confirmed duplicate', None):
    raise ValueError('Choose a valid review decision.')
  fields = repair_fields(row['asset'], repair_date, description, cost, work_order, location_name)
  row.update(**fields, review_status=decision or row['review_status'])
  return repair_details(row)


def excluded_repair(row):
  return row['review_status'] in ('Possible duplicate', 'Confirmed duplicate')


@anvil.server.callable
def inventory_repair_spending(year):
  require_user()
  if not isinstance(year, int) or not 1900 <= year < 9999:
    raise ValueError('Enter a valid report year.')
  table = require_repair_table()
  locations = {}
  undated = {'count': 0, 'unknown': 0, 'total': Decimal(0)}
  held = 0
  for row in table.search():
    repaired = row['repair_date']
    if repaired is not None and repaired.year != year:
      continue
    if excluded_repair(row):
      held += 1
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
    'excluded_duplicates': held,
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
  reviews = getattr(app_tables, 'asset_edit_reviews', None)
  if reviews is not None and next(iter(reviews.search(asset_id=asset_id, resolution=None)), None) is not None:
    raise ValueError('This asset has saved changes waiting for review in Data Quality.')
  history = getattr(app_tables, 'asset_transfer_history', None)
  if history is not None and next(iter(history.search(asset=asset)), None) is not None:
    raise ValueError('This asset has transfer history. Retire or dispose of it to keep the record.')
  profiles = getattr(app_tables, 'asset_storage_profiles', None)
  profile = profiles.get(asset=asset) if profiles is not None else None
  if profile:
    profile.delete()
  asset.delete()
