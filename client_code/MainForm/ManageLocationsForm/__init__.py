from ._anvil_designer import ManageLocationsFormTemplate
from anvil import *
import anvil.server

class ManageLocationsForm(ManageLocationsFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.repeating_panel_locations.set_event_handler('x-refresh-data', self.refresh)
    self.load_locations()

  def load_locations(self):
    """Load all locations"""
    self.repeating_panel_locations.items = anvil.server.call('locations_with_transfer_status')

  @handle("btn_add_location", "click")
  def btn_add_location_click(self, **event_args):
    """Add new location"""
    name_box = TextBox(placeholder="Location name")
    if alert(name_box, title="Add location", buttons=[("Save", True), ("Cancel", False)]):
      location_name = (name_box.text or '').strip()
      try:
        matches = anvil.server.call('save_inventory_reference', 'location', location_name)
      except Exception as error:
        alert(str(error), title='Could not add location')
        return
      if matches:
        alert('Saved. Verify matching location names in Reports → Data Quality → Needs attention.',
              title='Possible duplicate')
      else:
        Notification('Location added.', style='success').show()
      self.load_locations()

  def refresh(self, **event_args):
    self.load_locations()

  @handle("btn_back", "click")
  def btn_back_click(self, **event_args):
    """Go back to main form"""
    get_open_form().show_assets()