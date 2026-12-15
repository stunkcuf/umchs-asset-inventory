"""Report eligibility and data-quality checks for existing asset records."""

from datetime import date

import anvil.server
from anvil.tables import app_tables

from .asset_values import replacement_value, unit_quantity, valid_number, valid_year
from .inventory_workspace import require_user


def inactive(asset):
  return (asset['status'] or '').strip().casefold() in ('retired', 'disposed')


@anvil.server.callable
def inventory_insurance_summary():
  require_user()
  locations = {}
  categories = {}
  total = records = units = missing_cost = unknown_quantity = 0
  for asset in app_tables.assets.search():
    if inactive(asset):
      continue
    records += 1
    quantity = unit_quantity(asset)
    if quantity is None:
      unknown_quantity += 1
    else:
      units += quantity
    cost = replacement_value(asset)
    if cost is None:
      missing_cost += 1
      continue
    total += cost
    location, category = asset['location'], asset['category']
    location_name = location['location_name'] if location else 'No location'
    category_name = category['category_name'] if category else 'No category'
    locations[location_name or 'No location'] = locations.get(location_name or 'No location', 0) + cost
    categories[category_name or 'No category'] = categories.get(category_name or 'No category', 0) + cost
  return dict(total=total, records=records, units=units, missing_cost=missing_cost,
              unknown_quantity=unknown_quantity, locations=locations, categories=categories)


REQUIRED_FIELDS = ('Location', 'Category', 'Manufacturer', 'Purchase date',
                   'Replacement cost', 'Target replacement year')


def quality_issues(asset):
  missing = []
  invalid = []
  location, category = asset['location'], asset['category']
  if not location:
    missing.append('Location')
  if not category:
    missing.append('Category')
  if not (asset['make_brand'] or '').strip():
    missing.append('Manufacturer')
  fields = (
    ('Purchase date', asset['purchase_date'], lambda value: value <= date.today()),
    ('Replacement cost', asset['current_replacement_cost'], valid_number),
    ('Target replacement year', asset['target_replacement_year'], valid_year),
  )
  for label, value, check in fields:
    if value is None:
      missing.append(label)
    elif not check(value):
      invalid.append(label)
  if category and category['requires_serial_number'] and not (asset['serial_number'] or '').strip():
    missing.append('Serial number')
  if asset['quantity'] is not None and unit_quantity(asset) is None:
    invalid.append('Quantity')
  if asset['original_cost'] is not None and not valid_number(asset['original_cost']):
    invalid.append('Whole-asset purchase cost')
  lifespan = asset['expected_lifespan_years']
  if lifespan is not None and (not valid_number(lifespan) or lifespan <= 0):
    invalid.append('Expected lifespan')
  return missing, invalid


@anvil.server.callable
def inventory_data_quality():
  require_user()
  complete = 0
  rows = []
  for asset in app_tables.assets.search():
    location = asset['location']
    if inactive(asset) or (location and (location['status'] or '').strip().casefold() == 'closed'):
      continue
    missing, invalid = quality_issues(asset)
    if missing or invalid:
      rows.append({'asset': asset, 'missing': missing, 'invalid': invalid})
    else:
      complete += 1
  return {'complete': complete, 'rows': rows, 'required': REQUIRED_FIELDS}


@anvil.server.callable
def inventory_aging_rows(current_year):
  require_user()
  assets = app_tables.assets.search()

  aging_assets = []
  for asset in assets:
    if not inactive(asset) and asset['purchase_date'] and asset['purchase_date'].year <= current_year:
      purchase_year = asset['purchase_date'].year
      age = current_year - purchase_year
      lifespan = asset['expected_lifespan_years'] or (asset['category']['typical_lifespan_years'] if asset['category'] else None)

      if lifespan and lifespan > 0:
        remaining = lifespan - age
        aging_assets.append({
          'name': asset['asset_name'],
          'age': age,
          'lifespan': lifespan,
          'remaining': remaining,
          'location': asset['location']['location_name'] if asset['location'] else 'Unassigned'
        })

  # Sort by remaining years (lowest first)
  aging_assets.sort(key=lambda x: x['remaining'])
  return aging_assets[:20]


@anvil.server.callable
def inventory_location_report():
  require_user()
  minimum_cost = 5000
  lines = ['Location Inventory Report', f'Whole-asset purchase cost of ${minimum_cost:,.0f} or more']
  found = False
  unknown_costs = 0
  for location in app_tables.locations.search(status='Active'):
    assets = []
    for asset in app_tables.assets.search(location=location):
      cost = asset['original_cost']
      if inactive(asset):
        continue
      if cost is None or not 0 <= cost < float('inf'):
        unknown_costs += 1
      elif cost >= minimum_cost:
        assets.append((asset['asset_name'] or 'Unnamed asset', cost))
    if assets:
      found = True
      lines.extend(('', f"{location['location_name']} · {len(assets)} assets"))
      for name, cost in assets:
        lines.append(f'  • {name} · ${cost:,.2f}')

  if not found:
    lines.extend(('', 'No current assets at active locations meet the purchase-cost minimum.'))
  if unknown_costs:
    lines.extend(('', f'{unknown_costs} otherwise eligible records lack a valid purchase cost.'))
  return '\n'.join(lines)
