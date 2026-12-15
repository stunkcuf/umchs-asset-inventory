"""Staff enrollment for approved UMCHS email addresses."""

from datetime import datetime
import re

import anvil.server
import anvil.tables as tables
import anvil.users
from anvil.tables import app_tables


def staff_email(value):
  if not isinstance(value, str):
    raise ValueError('Enter your @umchs.org email address.')
  email = value.strip().lower()
  if len(email) > 254 or not re.fullmatch(r"[a-z0-9_+%-]+(?:\.[a-z0-9_+%-]+)*@umchs\.org", email):
    raise ValueError('Enter your @umchs.org email address.')
  return email


def require_admin():
  user = anvil.users.get_user()
  if not user or (user['role'] or '').strip().lower() != 'admin':
    raise PermissionError('An administrator must review access requests.')
  return user


@anvil.server.callable
@tables.in_transaction
def request_staff_access(email):
  email = staff_email(email)
  if not app_tables.users.get(email=email) and not app_tables.staff_access_requests.get(email=email):
    app_tables.staff_access_requests.add_row(email=email, requested_at=datetime.now(), status='pending')


@anvil.server.callable
def list_staff_access_requests():
  require_admin()
  return [
    (row['email'], row['status'])
    for row in app_tables.staff_access_requests.search(tables.order_by('requested_at', ascending=False))
    if row['status'] in ('pending', 'approved')
  ]


@anvil.server.callable
@tables.in_transaction
def review_staff_access(email, approve):
  admin = require_admin()
  email = staff_email(email)
  if type(approve) is not bool:
    raise ValueError('Choose approve or deny.')
  request = app_tables.staff_access_requests.get(email=email)
  if not request or request['status'] != 'pending':
    raise ValueError('This request is no longer pending.')
  if approve:
    if app_tables.users.get(email=email):
      raise ValueError('An account already exists. Review it in the Users service.')
    # The new account has no password. The setup link can only be used from the approved mailbox.
    app_tables.users.add_row(email=email, role='staff', enabled=True, confirmed_email=True)
  request.update(
    status='approved' if approve else 'denied',
    reviewed_at=datetime.now(), reviewed_by=admin['email'],
  )


@anvil.server.callable
def send_staff_setup_link(email):
  require_admin()
  email = staff_email(email)
  request = app_tables.staff_access_requests.get(email=email)
  user = app_tables.users.get(email=email)
  if not request or request['status'] != 'approved' or not user or not user['enabled'] or user['role'] != 'staff':
    raise ValueError('This address has no approved staff enrollment.')
  anvil.users.send_password_reset_email(email)
