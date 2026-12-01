"""Inventory browsing and ticket-system CSV transfer using existing tables."""

import csv
import io

import anvil
import anvil.server
import anvil.tables as tables
import anvil.users
from anvil.tables import app_tables


def require_user():
  if not anvil.users.get_user():
    raise ValueError('Sign in to use Asset Inventory.')


def lookup_options():
  return {
    'locations': sorted(((r['location_name'], r) for r in app_tables.locations.search()),
                        key=lambda pair: (pair[0] or '').lower()),
    'categories': sorted(((r['category_name'], r) for r in app_tables.asset_categories.search()),
                         key=lambda pair: (pair[0] or '').lower()),
  }


def linked_name(row, field, name):
  linked = row[field]
  return linked[name] if linked else ''


def matching_assets(location, category, status, term):
  criteria = {}
  if location:
    criteria['location'] = location
  if category:
    criteria['category'] = category
  if status:
    criteria['status'] = status
  term = (term or '').strip().casefold()
  for asset in app_tables.assets.search(**criteria):
    if not term or any(term in (value or '').casefold() for value in (
      asset['asset_name'], asset['make_brand'], asset['model'], asset['serial_number'],
      linked_name(asset, 'location', 'location_name'),
      linked_name(asset, 'category', 'category_name'),
    )):
      yield asset


@anvil.server.callable
def inventory_page(location=None, category=None, status=None, term='', page=0, include_options=False):
  require_user()
  assets = sorted(matching_assets(location, category, status, term),
                  key=lambda row: ((row['asset_name'] or '').casefold(), row.get_id()))
  page_size = 12
  page = max(0, min(page, (len(assets) - 1) // page_size))
  start = page * page_size
  result = {'assets': assets[start:start + page_size], 'total': len(assets), 'page': page, 'page_size': page_size}
  if include_options:
    result.update(lookup_options())
  return result


@anvil.server.callable
def inventory_asset_options():
  require_user()
  return lookup_options()


@anvil.server.callable
def inventory_assets_csv(location=None, category=None, status=None, term=''):
  require_user()
  output = io.StringIO(newline='')
  output.write('sep=,\r\n')
  writer = csv.writer(output)
  writer.writerow(('Name', 'Quantity', 'SerialNumber', 'Location', 'Comments', 'Manufacturer',
                   'Supplier', 'Type', 'Assigned To', 'Company'))
  for asset in matching_assets(location, category, status, term):
    writer.writerow((
      asset['asset_name'], asset['quantity'], asset['serial_number'],
      linked_name(asset, 'location', 'location_name'), asset['notes'], asset['make_brand'],
      asset['purchased_from'] or linked_name(asset, 'vendor', 'vendor_name'),
      linked_name(asset, 'category', 'category_name'), '', '',
    ))
  return anvil.BlobMedia('text/csv', output.getvalue().encode('utf-8-sig'), name='assets.csv')


@anvil.server.callable
@tables.in_transaction
def delete_inventory_reference(kind, row_id):
  require_user()
  references = {
    'location': (app_tables.locations, 'location'),
    'category': (app_tables.asset_categories, 'category'),
  }
  if kind not in references:
    raise ValueError('Unknown inventory record type.')
  table, field = references[kind]
  row = table.get_by_id(row_id)
  if not row:
    raise ValueError(f'This {kind} no longer exists.')
  if next(iter(app_tables.assets.search(**{field: row})), None) is not None:
    raise ValueError(f'This {kind} is linked to existing assets. Move those assets before deleting it.')
  row.delete()
