"""Inventory browsing and ticket-system CSV transfer using existing tables."""

import csv
import io
import hashlib
import json
from datetime import date, datetime, timezone

import anvil
import anvil.server
import anvil.tables as tables
import anvil.users
from anvil.tables import app_tables

from .asset_values import valid_number, valid_year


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

EDITABLE_ASSET_FIELDS = (
  'asset_name', 'category', 'location', 'make_brand', 'model', 'serial_number',
  'purchase_date', 'purchased_from', 'original_cost', 'current_replacement_cost',
  'expected_lifespan_years', 'target_replacement_year', 'condition', 'status', 'quantity', 'notes'
)
ASSET_STATUSES = ('In Service', 'In Storage', 'Retired', 'Disposed')
ASSET_CONDITIONS = ('Good', 'Fair', 'Poor', 'Needs Replacement')


def asset_revision(asset):
  values = []
  for field in EDITABLE_ASSET_FIELDS:
    value = asset[field]
    if field in ('category', 'location') and value:
      value = value.get_id()
    values.append(value)
  values.append(asset_mobility(asset)['value'])
  photo = asset['photo']
  if photo:
    values.append((photo.name, photo.content_type, photo.length))
  return hashlib.sha256(repr(values).encode('utf-8')).hexdigest()


def asset_mobility(asset):
  profiles = getattr(app_tables, 'asset_storage_profiles', None)
  row = profiles.get(asset=asset) if profiles is not None else None
  return {'available': profiles is not None, 'value': row['mobility'] if row else None}


@anvil.server.callable
def inventory_asset_snapshot(asset_id):
  require_user()
  asset = app_tables.assets.get_by_id(asset_id)
  if not asset:
    raise ValueError('This asset no longer exists.')
  return {'asset': asset, 'revision': asset_revision(asset), 'mobility': asset_mobility(asset)}


def validate_asset_values(values):
  if not (values['asset_name'] or '').strip() or not values['category'] or not values['location']:
    raise ValueError('Enter an asset name and choose a category and location.')
  for field in ('original_cost', 'current_replacement_cost'):
    if values[field] is not None and not valid_number(values[field]):
      raise ValueError('Asset costs must be nonnegative numbers.')
  quantity = values['quantity']
  if quantity is not None and not valid_number(quantity, whole=True):
    raise ValueError('Quantity must be a nonnegative whole number.')
  lifespan = values['expected_lifespan_years']
  if lifespan is not None and (not valid_number(lifespan) or lifespan <= 0):
    raise ValueError('Expected lifespan must be greater than zero.')
  year = values['target_replacement_year']
  if year is not None and not valid_year(year):
    raise ValueError('Enter a four-digit target replacement year (1900–9999).')
  purchased = values['purchase_date']
  if purchased is not None and (not isinstance(purchased, date) or purchased > date.today()):
    raise ValueError('Purchase date cannot be in the future.')
  if values['status'] is not None and values['status'] not in ASSET_STATUSES:
    raise ValueError('Select a valid asset status.')
  if values['condition'] is not None and values['condition'] not in ASSET_CONDITIONS:
    raise ValueError('Select a valid asset condition.')


@anvil.server.callable
@tables.in_transaction
def save_inventory_asset(values, asset_id=None, expected_revision=None, mobility=None):
  require_user()
  if set(values) - {*EDITABLE_ASSET_FIELDS, 'photo'} or not set(EDITABLE_ASSET_FIELDS) <= set(values):
    raise ValueError('The asset form must be reloaded before saving.')
  asset = None
  if asset_id:
    asset = app_tables.assets.get_by_id(asset_id)
    if not asset or asset_revision(asset) != expected_revision:
      save_asset_edit_for_review(asset_id, values, mobility, expected_revision)
      return 'needs_review'
  apply_asset_values(asset, values, mobility)


def apply_asset_values(asset, values, mobility):
  validate_asset_values(values)
  if mobility not in (None, 'Movable', 'Built in', 'Needs review'):
    raise ValueError('Select a recognized storage classification.')
  profiles = getattr(app_tables, 'asset_storage_profiles', None)
  if mobility and profiles is None:
    raise ValueError('Asset storage classification is waiting for the Anvil schema update.')
  if asset:
    asset.update(**values)
  else:
    asset = app_tables.assets.add_row(**values)
  if mobility:
    profile = profiles.get(asset=asset)
    if profile:
      profile['mobility'] = mobility
    else:
      profiles.add_row(asset=asset, mobility=mobility)


def save_asset_edit_for_review(asset_id, values, mobility, revision):
  payload = dict(values)
  photo = payload.pop('photo', None)
  for field in ('category', 'location'):
    row = payload[field]
    payload[field] = row.get_id() if row else None
  if payload['purchase_date']:
    payload['purchase_date'] = payload['purchase_date'].isoformat()
  app_tables.asset_edit_reviews.add_row(
    asset_id=asset_id, asset_name=values['asset_name'], submitted_at=datetime.now(timezone.utc),
    submitted_by=anvil.users.get_user()['email'], base_revision=revision,
    proposed=json.dumps({'values': payload, 'mobility': mobility}), photo=photo,
  )


def asset_edit_review(review_id):
  row = app_tables.asset_edit_reviews.get_by_id(review_id)
  if not row or row['resolution']:
    raise ValueError('This saved edit has already been reviewed.')
  return row


@anvil.server.callable
def inventory_asset_edit_comparison(review_id):
  require_user()
  review = asset_edit_review(review_id)
  proposal = json.loads(review['proposed'])
  values = proposal['values']
  asset = app_tables.assets.get_by_id(review['asset_id'])
  fields = []
  for field, proposed in values.items():
    current = asset[field] if asset else None
    if field in ('category', 'location'):
      table, name_field = reference_tables()[field]
      row = table.get_by_id(proposed) if proposed else None
      proposed_label = row[name_field] if row else (f'Missing record ({proposed})' if proposed else None)
      if (current.get_id() if current else None) != proposed:
        fields.append((field, current[name_field] if current else None, proposed_label))
      continue
    if field == 'purchase_date' and current:
      current = current.isoformat()
    if current != proposed:
      fields.append((field, current, proposed))
  current_mobility = asset_mobility(asset)['value'] if asset else None
  if proposal['mobility'] and proposal['mobility'] != current_mobility:
    fields.append(('mobility', current_mobility, proposal['mobility']))
  if review['photo']:
    fields.append(('photo', asset['photo'] if asset else None, review['photo']))
  return {'fields': fields, 'revision': asset_revision(asset) if asset else None}


@anvil.server.callable
@tables.in_transaction
def resolve_inventory_asset_edit(review_id, revision, selected):
  require_user()
  review = asset_edit_review(review_id)
  asset = app_tables.assets.get_by_id(review['asset_id'])
  if not asset or asset_revision(asset) != revision:
    raise ValueError('The asset changed or is unavailable. The saved edit is still available in Data Quality.')
  proposal = json.loads(review['proposed'])
  updates = {}
  for field in selected:
    if field in EDITABLE_ASSET_FIELDS:
      value = proposal['values'][field]
      if field in ('category', 'location') and value:
        value = reference_tables()[field][0].get_by_id(value)
        if not value:
          raise ValueError(f'The proposed {field} is unavailable. Choose another field or keep the current record.')
      if field == 'purchase_date' and value:
        value = date.fromisoformat(value)
      updates[field] = value
  if 'photo' in selected and review['photo']:
    updates['photo'] = review['photo']
  if updates or 'mobility' in selected:
    values = {field: asset[field] for field in EDITABLE_ASSET_FIELDS}
    values.update(updates)
    apply_asset_values(asset, values, proposal['mobility'] if 'mobility' in selected else None)
  review['resolution'] = 'Applied selected fields' if selected else 'Kept current values'


def reference_tables():
  return {
    'location': (app_tables.locations, 'location_name'),
    'category': (app_tables.asset_categories, 'category_name'),
  }


def reference_name_key(value):
  return ' '.join((value or '').strip().casefold().split())


@anvil.server.callable
@tables.in_transaction
def save_inventory_reference(kind, name, row_id=None, status=None, years=None):
  require_user()
  name = (name or '').strip()
  settings = reference_tables()
  if not name or kind not in settings:
    raise ValueError('Enter a valid inventory reference name.')
  table, field = settings[kind]
  existing = table.get_by_id(row_id) if row_id else None
  if row_id and not existing:
    raise ValueError(f'This {kind} no longer exists.')
  matches = [row[field] for row in table.search()
             if reference_name_key(row[field]) == reference_name_key(name) and row.get_id() != row_id]
  if existing and kind == 'category':
    if not valid_number(years, minimum=1, whole=True):
      raise ValueError('Enter a positive whole number of years.')
    existing.update(category_name=name, typical_lifespan_years=years)
  elif existing:
    if status not in ('Active', 'Closed') and status != existing['status']:
      raise ValueError('Choose an active or closed location status.')
    existing.update(location_name=name, status=status)
  elif kind == 'location':
    table.add_row(location_name=name, location_type='Childcare Center', status='Active')
  else:
    table.add_row(category_name=name, category_type='Other',
                  requires_serial_number=False, typical_lifespan_years=10)
  return matches

@anvil.server.callable
@tables.in_transaction
def update_inventory_category_lifespan(category_id, years):
  require_user()
  if not valid_number(years, minimum=1, whole=True):
    raise ValueError('Enter a positive whole number of years.')
  row = app_tables.asset_categories.get_by_id(category_id)
  if not row:
    raise ValueError('This category no longer exists.')
  row['typical_lifespan_years'] = years


@anvil.server.callable
def inventory_category_rows():
  require_user()
  return list(app_tables.asset_categories.search())


@anvil.server.callable
def inventory_search_assets(term):
  require_user()
  term = (term or '').strip().casefold()
  return list(matching_assets(None, None, None, term)) if term else []
