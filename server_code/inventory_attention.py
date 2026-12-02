"""Saved submissions and possible duplicates for Data Quality review."""

import anvil.server
from anvil.tables import app_tables

from .asset_history import repair_details, repair_table
from .inventory_workspace import reference_name_key, reference_tables, require_user


@anvil.server.callable
def inventory_attention():
  require_user()
  duplicates = []
  for kind, (table, field) in reference_tables().items():
    groups = {}
    for row in table.search():
      key = reference_name_key(row[field])
      if key:
        groups.setdefault(key, []).append({'name': row[field], 'id': row.get_id()})
    duplicates.extend({'kind': kind, 'matches': matches} for matches in groups.values() if len(matches) > 1)

  repairs = []
  table = repair_table()
  if table is not None:
    for row in table.search():
      repair = repair_details(row)
      if repair['reasons'] and repair['status'] != 'Confirmed duplicate' and row['asset']:
        repairs.append({'repair': repair, 'asset': row['asset']})
  return {
    'duplicates': duplicates,
    'repairs': repairs,
    'edits': [{'id': row.get_id(), 'name': row['asset_name'], 'author': row['submitted_by'],
               'submitted_at': row['submitted_at']}
              for row in app_tables.asset_edit_reviews.search(resolution=None)],
  }
