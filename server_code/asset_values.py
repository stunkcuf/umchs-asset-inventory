"""Value rules shared by inventory writes and reports."""

from math import isfinite


def valid_number(value, minimum=0, whole=False):
  return (isinstance(value, (int, float)) and not isinstance(value, bool)
          and isfinite(value) and value >= minimum and (not whole or value == int(value)))


def valid_year(value):
  return valid_number(value, minimum=1900, whole=True) and value <= 9999


def replacement_value(asset):
  value = asset['current_replacement_cost']
  return value if valid_number(value) else None


def unit_quantity(asset):
  value = asset['quantity']
  return int(value) if valid_number(value, whole=True) else None
