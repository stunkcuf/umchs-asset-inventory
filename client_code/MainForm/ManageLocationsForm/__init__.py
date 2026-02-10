from ._anvil_designer import ManageLocationsFormTemplate
from anvil import *
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

class ManageLocationsForm(ManageLocationsFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.load_locations()

  def load_locations(self):
    """Load all locations"""
    locations = app_tables.locations.search()
    self.repeating_panel_locations.items = locations

  @handle("btn_add_location", "click")
  def btn_add_location_click(self, **event_args):
    """Add new location"""
    result = alert(
      content=TextBox(placeholder="Location Name"),
      title="Add New Location",
      buttons=[("Save", True), ("Cancel", False)]
    )

    if result:
      location_name = result.text
      if location_name:
        app_tables.locations.add_row(
          location_name=location_name,
          location_type="Childcare Center",
          status="Active"
        )
        alert("Location added!")
        self.load_locations()

  @handle("btn_back", "click")
  def btn_back_click(self, **event_args):
    """Go back to main form"""
    open_form('MainForm')