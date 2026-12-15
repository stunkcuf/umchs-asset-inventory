"""Access request controls for the app's landing page."""

from anvil import Button, DropDown, TextBox, alert
import anvil.server


def enrollment_button(user):
  if user is None:
    button = Button(text='Request staff access')
    button.set_event_handler('click', request_access)
    return button
  if (user['role'] or '').strip().lower() == 'admin':
    button = Button(text='Review staff access requests')
    button.set_event_handler('click', review_access)
    return button


def request_access(**event_args):
  address = TextBox(placeholder='Your @umchs.org email')
  if alert(address, title='Request staff access', buttons=[('Submit', True), ('Cancel', False)]):
    try:
      anvil.server.call('request_staff_access', address.text)
      alert('If this address needs an account, an administrator can review the request.')
    except Exception as error:
      alert(str(error), title='Could not submit request')


def review_access(**event_args):
  try:
    requests = anvil.server.call('list_staff_access_requests')
    if not requests:
      alert('There are no pending or approved requests.')
      return
    choices = DropDown(items=[(f'{email} ({status})', (email, status)) for email, status in requests])
    if not alert(choices, title='Select a staff request', buttons=[('Review', True), ('Cancel', False)]):
      return
    email, status = choices.selected_value
    if status == 'pending':
      decision = alert(email, title='Review staff access', buttons=[
        ('Approve and email setup link', 'approve'), ('Deny', 'deny'), ('Cancel', None),
      ])
      if decision is None:
        return
      anvil.server.call('review_staff_access', email, decision == 'approve')
      if decision == 'deny':
        alert('Request denied.')
        return
    elif not alert(email, title='Send setup link again?', buttons=[('Send link', True), ('Cancel', False)]):
      return
    anvil.server.call('send_staff_setup_link', email)
    alert('Setup link sent to the approved UMCHS address.')
  except Exception as error:
    alert(str(error), title='Could not complete review')
