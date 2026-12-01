from ._anvil_designer import ItemTemplate2Template
from anvil import *
import anvil.server
from anvil.tables import app_tables

class ItemTemplate2(ItemTemplate2Template):
  def __init__(self, **properties):
    self.init_components(**properties)

  @handle("btn_edit", "click")
  def btn_edit_click(self, **event_args):
    existing_name = self.item['location_name'] or ''
    existing_status = self.item['status']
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
      if new_name != existing_name and list(app_tables.locations.search(location_name=new_name)):
        alert('A location with that name already exists.')
        return
      self.item.update(location_name=new_name, status=status.selected_value)
      self.parent.raise_event('x-refresh-data')
      Notification('Location updated.', style='success').show()
    except Exception as error:
      alert(str(error), title='Unable to update location')

  @handle("btn_delete", "click")
  def btn_delete_click(self, **event_args):
    """Delete this location"""
    confirm = alert(
      f"Are you sure you want to delete {self.item['location_name']}?",
      buttons=[("Delete", True), ("Cancel", False)]
    )

    if confirm:
      try:
        anvil.server.call('delete_inventory_reference', 'location', self.item.get_id())
        self.parent.raise_event('x-refresh-data')
      except Exception as error:
        alert(str(error), title='Unable to delete location')