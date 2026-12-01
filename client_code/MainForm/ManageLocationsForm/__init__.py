from ._anvil_designer import ManageLocationsFormTemplate
from anvil import *
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

class ManageLocationsForm(ManageLocationsFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.repeating_panel_locations.set_event_handler('x-refresh-data', self.refresh)
    self.load_locations()

  def load_locations(self):
    """Load all locations"""
    locations = app_tables.locations.search()
    self.repeating_panel_locations.items = locations

  @handle("btn_add_location", "click")
  def btn_add_location_click(self, **event_args):
    """Add new location"""
    name_box = TextBox(placeholder="Location name")
    if alert(name_box, title="Add location", buttons=[("Save", True), ("Cancel", False)]):
      location_name = (name_box.text or '').strip()
      if location_name:
        if list(app_tables.locations.search(location_name=location_name)):
          alert('A location with that name already exists.')
          return
        app_tables.locations.add_row(
          location_name=location_name,
          location_type="Childcare Center",
          status="Active"
        )
        alert("Location added!")
        self.load_locations()

  def refresh(self, **event_args):
    self.load_locations()

  @handle("btn_back", "click")
  def btn_back_click(self, **event_args):
    """Go back to main form"""
    get_open_form().show_assets()