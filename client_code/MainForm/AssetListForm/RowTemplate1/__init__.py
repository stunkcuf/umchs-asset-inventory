from ._anvil_designer import RowTemplate1Template
from anvil import *
import anvil.users
import anvil.server
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

class RowTemplate1(RowTemplate1Template):
  def __init__(self, **properties):
    self.init_components(**properties)

  @handle("btn_edit", "click")
  def btn_edit_click(self, **event_args):
    """Edit this asset"""
    # Raise an event to the parent form with the asset item
    self.parent.raise_event('x-edit-asset', asset=self.item)

  @handle("btn_delete", "click")
  def btn_delete_click(self, **event_args):
    """Delete this asset"""
    confirm = alert(
      f"Are you sure you want to delete {self.item['asset_name']}?",
      buttons=[("Delete", True), ("Cancel", False)]
    )

    if confirm:
      self.item.delete()
      alert("Asset deleted!")
      self.parent.raise_event('x-refresh-data')