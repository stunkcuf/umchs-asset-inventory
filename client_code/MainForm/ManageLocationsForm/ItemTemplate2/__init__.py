from ._anvil_designer import ItemTemplate2Template
from anvil import *
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

class ItemTemplate2(ItemTemplate2Template):
  def __init__(self, **properties):
    self.init_components(**properties)

  @handle("btn_edit", "click")
  def btn_edit_click(self, **event_args):
    """Edit this location"""
    new_status = alert(
      f"Change status for {self.item['location_name']}",
      buttons=[
        ("Active", "Active"),
        ("Closed", "Closed"),
        ("Cancel", None)
      ]
    )
  
    if new_status:
      self.item['status'] = new_status
      alert(f"Status updated to {new_status}")

  @handle("btn_delete", "click")
  def btn_delete_click(self, **event_args):
    """Delete this location"""
    confirm = alert(
      f"Are you sure you want to delete {self.item['location_name']}?",
      buttons=[("Delete", True), ("Cancel", False)]
    )

    if confirm:
      self.item.delete()
      self.parent.raise_event('x-refresh-data')