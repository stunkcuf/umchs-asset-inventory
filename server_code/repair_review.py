"""Flag repair-like inventory rows for human review."""

import re

import anvil.server
from anvil.tables import app_tables

from .inventory_workspace import require_user


REPAIR_WORDS = re.compile(r'\b(?:repair(?:ed|s)?|replaced|parts? and labo[u]?r|service call|rebuilt)\b', re.I)
COMPONENT_NAME = re.compile(r'\b(?:blower motor|fan motor|motor replacement|replacement motor|capacitor|circuit board)\b', re.I)
NOTES_AMOUNT = re.compile(r'\$\s*\d')


def repair_review_reasons(asset):
  name = asset['asset_name'] or ''
  notes = asset['notes'] or ''
  original, replacement = asset['original_cost'], asset['current_replacement_cost']
  if not ((original is not None and original > 0) or (replacement is not None and replacement > 0)
          or NOTES_AMOUNT.search(notes)):
    return []
  reasons = []
  if REPAIR_WORDS.search(notes):
    reasons.append('Notes mention repair work')
  if REPAIR_WORDS.search(name) or COMPONENT_NAME.search(name):
    reasons.append('Name suggests a repair or replacement part')
  if reasons and original is not None and replacement is not None and 0 < original < replacement:
    reasons.append('Recorded purchase cost is lower than recorded replacement cost')
  return reasons


@anvil.server.callable
def inventory_possible_repair_rows():
  require_user()
  results = []
  for asset in app_tables.assets.search():
    reasons = repair_review_reasons(asset)
    if reasons:
      results.append((asset, reasons))
  return sorted(results, key=lambda match: (match[0]['asset_name'] or '').casefold())
