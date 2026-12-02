"""Export inventory audit data with durable links back to source records."""

import csv
import io

import anvil
import anvil.server
from anvil.tables import app_tables

from .asset_history import require_repair_table
from .inventory_workspace import linked_name, require_user


def audit_csv(filename, columns, rows):
  stream = io.StringIO(newline='')
  writer = csv.writer(stream)
  writer.writerow(columns)
  for row in rows:
    writer.writerow([("'" + value if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@'))
                     else value) for value in row])
  return anvil.BlobMedia('text/csv', stream.getvalue().encode('utf-8-sig'), name=filename)


@anvil.server.callable
def inventory_assets_audit_csv():
  require_user()
  return audit_csv('inventory-asset-audit.csv', (
    'Asset ID', 'Asset name', 'Category', 'Location code', 'Location', 'Status', 'Quantity',
    'Manufacturer', 'Model', 'Serial number', 'Purchase date', 'Whole-asset purchase cost',
    'Whole-asset replacement cost', 'Expected lifespan', 'Target replacement year', 'Notes',
  ), (
    (asset.get_id(), asset['asset_name'], linked_name(asset, 'category', 'category_name'),
     linked_name(asset, 'location', 'location_code'), linked_name(asset, 'location', 'location_name'),
     asset['status'], asset['quantity'], asset['make_brand'], asset['model'], asset['serial_number'],
     asset['purchase_date'], asset['original_cost'], asset['current_replacement_cost'],
     asset['expected_lifespan_years'], asset['target_replacement_year'], asset['notes'])
    for asset in app_tables.assets.search()
  ))


@anvil.server.callable
def inventory_repairs_audit_csv():
  require_user()
  return audit_csv('inventory-repair-audit.csv', (
    'Repair ID', 'Asset ID', 'Asset name', 'Repair date', 'Description', 'Cost',
    'Work order', 'Location at time of repair', 'Review status',
  ), (
    (repair.get_id(), repair['asset'].get_id() if repair['asset'] else '',
     linked_name(repair, 'asset', 'asset_name'), repair['repair_date'],
     repair['description'], repair['cost'], repair['work_order'], repair['location_name'], repair['review_status'])
    for repair in require_repair_table().search()
  ))


@anvil.server.callable
def inventory_transfers_audit_csv():
  require_user()
  history = getattr(app_tables, 'asset_transfer_history', None)
  if history is None:
    raise ValueError('Transfer history is waiting for the Anvil schema update.')
  return audit_csv('inventory-transfer-audit.csv', (
    'Transfer ID', 'Asset ID', 'Asset name', 'Original location', 'Destination',
    'Previous status', 'Transfer date and time (UTC)',
  ), (
    (entry.get_id(), entry['asset'].get_id() if entry['asset'] else '',
     linked_name(entry, 'asset', 'asset_name'), entry['source_name'], entry['destination_name'],
     entry['previous_status'], entry['moved_at'])
    for entry in history.search()
  ))
