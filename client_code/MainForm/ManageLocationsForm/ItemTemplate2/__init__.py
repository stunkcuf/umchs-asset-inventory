from ._anvil_designer import ItemTemplate2Template
from anvil import *
import anvil.server

class ItemTemplate2(ItemTemplate2Template):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.btn_storage_transfer.visible = bool(self.item and self.item['transfer_pending'])
    self.transfer_status.visible = bool(self.item and self.item['no_movable_assets'])

  @handle("btn_edit", "click")
  def btn_edit_click(self, **event_args):
    existing_name = self.item['location']['location_name'] or ''
    existing_status = self.item['location']['status']
    name = TextBox(text=existing_name, placeholder='Location name')
    status_values = ['Active', 'Closed']
    if existing_status not in status_values:
      status_values.insert(0, (existing_status or 'No status', existing_status))
    status = DropDown(items=status_values, selected_value=existing_status)
    editor = ColumnPanel()
    editor.add_component(Label(text='Location name'))
    editor.add_component(name)
    editor.add_component(Label(text='Status'))
    editor.add_component(status)

    if not alert(editor, title='Edit location', buttons=[('Cancel', False), ('Save', True)]):
      return
    new_name = (name.text or '').strip()
    if not new_name:
      alert('Enter a location name.')
      return
    try:
      matches = anvil.server.call('save_inventory_reference', 'location', new_name,
                        row_id=self.item['location'].get_id(), status=status.selected_value)
      if matches:
        alert('Saved. Verify matching location names in Reports → Data Quality → Needs attention.',
              title='Possible duplicate')
      else:
        Notification('Location updated.', style='success').show()
      if status.selected_value == 'Closed' and existing_status != 'Closed':
        self.review_storage_transfer()
      self.parent.raise_event('x-refresh-data')
    except Exception as error:
      alert(str(error), title='Unable to update location')

  @handle('btn_storage_transfer', 'click')
  def storage_transfer_click(self, **event_args):
    self.review_storage_transfer()
    self.parent.raise_event('x-refresh-data')

  def review_storage_transfer(self):
    site_id = self.item['location'].get_id()
    try:
      data = anvil.server.call('review_closed_site_transfer', site_id)
      if not data['assets']:
        alert('No movable assets remain at this site.')
        return
      panel = ColumnPanel()
      panel.add_component(Label(text=f"Confirm what can move to {data['destination']}. Check only assets physically moved."))
      decisions = {}
      selections = {}
      for asset in data['assets']:
        label = ' · '.join(value for value in (asset['name'], asset['category'], asset['model'],
                         f"Serial {asset['serial']}" if asset['serial'] else '') if value)
        if asset['retired']:
          panel.add_component(Label(text=f'{label} · Stays at the original site (retired or disposed)'))
          continue
        card = ColumnPanel(role='inventory-card')
        card.add_component(Label(text=label, bold=True))
        mobility = DropDown(items=['Needs review', 'Movable', 'Built in'], selected_value=asset['mobility'])
        selected = CheckBox(text='Moved to AOC storage', enabled=mobility.selected_value == 'Movable')

        def update_mobility(mobility=mobility, selected=selected, **event_args):
          selected.enabled = mobility.selected_value == 'Movable'
          if not selected.enabled:
            selected.checked = False

        mobility.set_event_handler('change', update_mobility)
        if asset['hint'] == 'Built-in equipment':
          card.add_component(Label(text='Suggested: Built in. Change only after verifying the equipment.'))
        card.add_component(mobility)
        card.add_component(selected)
        panel.add_component(card)
        decisions[asset['id']] = mobility
        selections[asset['id']] = selected
      buttons = [('Cancel', False), ('Save review', True)] if decisions else [('Close', False)]
      if alert(panel, title=f"Storage transfer · {data['source']}", large=True, buttons=buttons):
        selected = [key for key, choice in selections.items() if choice.checked]
        result = anvil.server.call('save_closed_site_review', site_id,
                                   {key: control.selected_value for key, control in decisions.items()}, selected)
        message = f"{result['count']} moved to {result['destination']}." if result['count'] else 'Transfer review saved.'
        Notification(message, style='success').show()
    except Exception as error:
      alert(str(error), title='Could not transfer assets')

  @handle("btn_delete", "click")
  def btn_delete_click(self, **event_args):
    """Delete this location"""
    confirm = alert(
      f"Are you sure you want to delete {self.item['location']['location_name']}?",
      buttons=[("Delete", True), ("Cancel", False)]
    )

    if confirm:
      try:
        anvil.server.call('delete_inventory_reference', 'location', self.item['location'].get_id())
        self.parent.raise_event('x-refresh-data')
      except Exception as error:
        alert(str(error), title='Unable to delete location')