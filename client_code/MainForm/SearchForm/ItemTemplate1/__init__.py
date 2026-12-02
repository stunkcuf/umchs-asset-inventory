from ._anvil_designer import ItemTemplate1Template
from anvil import *
import anvil.users
import anvil.server
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

class ItemTemplate1(ItemTemplate1Template):
  def __init__(self, **properties):
    self.init_components(**properties)

  @handle("btn_edit", "click")
  def btn_edit_click(self, **event_args):
    """Edit this asset"""
    self.parent.raise_event('x-edit-asset', asset=self.item)

  @handle("btn_delete", "click")
  def btn_delete_click(self, **event_args):
    """Delete this asset"""
    confirm = alert(
      f"Are you sure you want to delete {self.item['asset_name']}?",
      buttons=[("Delete", True), ("Cancel", False)]
    )

    if confirm:
      try:
        anvil.server.call('delete_asset_without_repairs', self.item.get_id())
      except Exception as error:
        alert(str(error), title='Could not delete asset')
        return
      alert("Asset deleted!")
      self.parent.raise_event('x-refresh-data')
