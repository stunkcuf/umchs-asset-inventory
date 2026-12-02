"""Review and transfer selected assets from closed sites to AOC storage."""

import re
from datetime import datetime, timezone

import anvil.server
import anvil.users
import anvil.tables as tables
from anvil.tables import app_tables

from .inventory_workspace import require_user


BUILT_IN = re.compile(
  r'\b(?:air conditioners?|ac|hvac|heat pumps?|heaters?|furnaces?|boilers?|'
  r'roof(?:ing)?|plumbing|electrical panels?|lighting|fire alarms?|'
  r'carpet|flooring|parking lots?|paint|foundations?|ductwork|sump pumps?)\b'
)


def normalized(value):
  return ' '.join(re.sub(r'[^a-z0-9]+', ' ', (value or '').lower()).split())


def stay_reason(asset):
  if normalized(asset['status']) in ('retired', 'disposed'):
    return 'Retired or disposed'
  category = asset['category']
  if BUILT_IN.search(normalized(asset['asset_name'])) or (
    category and (BUILT_IN.search(normalized(category['category_name'])) or
                  normalized(category['category_type']) == 'facility improvements')
  ):
    return 'Built-in equipment'
  return ''


def closed_site_and_storage(site_id):
  site = app_tables.locations.get_by_id(site_id)
  if not site or normalized(site['status']) != 'closed':
    raise ValueError('Choose a closed site to review a transfer.')
  storage_names = {'storage aoc barn', 'aoc storage', 'aoc barn storage'}
  active = [row for row in app_tables.locations.search() if normalized(row['status']) == 'active']
  destinations = [row for row in active if normalized(row['location_code']) == 'storage'
                  and normalized(row['location_type']) == 'storage']
  if not destinations:
    destinations = [row for row in active if normalized(row['location_name']) in storage_names]
  if len(destinations) != 1 or destinations[0].get_id() == site_id:
    raise ValueError('The inventory needs one active AOC storage location before assets can be moved.')
  return site, destinations[0]


MOBILITY_VALUES = ('Movable', 'Built in', 'Needs review')


def storage_tables():
  return (getattr(app_tables, 'asset_storage_profiles', None),
          getattr(app_tables, 'asset_transfer_history', None))


def retired(asset):
  return normalized(asset['status']) in ('retired', 'disposed')


def by_asset_profile(profiles):
  if profiles is None:
    return {}
  return {row['asset'].get_id(): row for row in profiles.search() if row['asset']}


@anvil.server.callable
def locations_with_transfer_status():
  require_user()
  locations = list(app_tables.locations.search())
  closed_ids = {row.get_id() for row in locations if normalized(row['status']) == 'closed'}
  pending_ids = set()
  profiles, _ = storage_tables()
  classified = by_asset_profile(profiles) if closed_ids else {}
  if closed_ids:
    for asset in app_tables.assets.search():
      location = asset['location']
      if not location or location.get_id() not in closed_ids or retired(asset):
        continue
      saved = classified.get(asset.get_id())
      if (saved and saved['mobility'] != 'Built in') or (not saved and not stay_reason(asset)):
        pending_ids.add(location.get_id())
  return [{
    'location': row,
    'transfer_pending': row.get_id() in pending_ids,
    'no_movable_assets': row.get_id() in closed_ids and row.get_id() not in pending_ids,
  } for row in locations]


@anvil.server.callable
def review_closed_site_transfer(site_id):
  require_user()
  site, storage = closed_site_and_storage(site_id)
  profiles, history = storage_tables()
  if profiles is None or history is None:
    raise ValueError('AOC transfer needs the asset_storage_profiles and asset_transfer_history tables in Anvil.')
  classified = by_asset_profile(profiles)
  assets = []
  for row in app_tables.assets.search(location=site):
    category = row['category']
    saved = classified.get(row.get_id())
    hint = stay_reason(row)
    assets.append({
      'id': row.get_id(), 'name': row['asset_name'] or 'Unnamed asset',
      'serial': row['serial_number'], 'model': row['model'],
      'category': category['category_name'] if category else '',
      'retired': retired(row), 'hint': hint,
      'mobility': saved['mobility'] if saved else ('Built in' if hint else 'Needs review'),
    })
  assets.sort(key=lambda row: (row['retired'], row['name'].casefold(), row['id']))
  return {'source': site['location_name'], 'destination': storage['location_name'], 'assets': assets}


@anvil.server.callable
@tables.in_transaction
def save_closed_site_review(site_id, decisions, moved_ids):
  require_user()
  site, storage = closed_site_and_storage(site_id)
  profiles, history = storage_tables()
  if profiles is None or history is None:
    raise ValueError('AOC transfer history has not been set up in Anvil.')
  moved = set(moved_ids)
  if moved - set(decisions) or any(decisions[key] != 'Movable' for key in moved):
    raise ValueError('Only assets confirmed as movable can be transferred.')
  rows = {}
  for key, mobility in decisions.items():
    if mobility not in MOBILITY_VALUES:
      raise ValueError('Select a recognized storage classification.')
    row = app_tables.assets.get_by_id(key)
    if not row or not row['location'] or row['location'].get_id() != site_id or retired(row):
      raise ValueError('An asset changed since review. Open the transfer again before saving.')
    rows[key] = row

  for key, row in rows.items():
    current = profiles.get(asset=row)
    if current:
      current['mobility'] = decisions[key]
    else:
      profiles.add_row(asset=row, mobility=decisions[key])
    if key in moved:
      history.add_row(asset=row, source_name=site['location_name'], destination_name=storage['location_name'],
                      previous_status=row['status'], moved_at=datetime.now(timezone.utc),
                      moved_by=anvil.users.get_user())
      row.update(location=storage, status='In Storage')
  return {'count': len(moved), 'destination': storage['location_name']}

@anvil.server.callable
def transfer_closed_site_assets(site_id, asset_ids):
  require_user()
  raise ValueError('Refresh the app and review which assets are movable before transferring them.')
