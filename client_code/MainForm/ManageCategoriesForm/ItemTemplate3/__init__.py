from ._anvil_designer import ItemTemplate3Template
from anvil import *
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

class ItemTemplate3(ItemTemplate3Template):
  def __init__(self, **properties):
    self.init_components(**properties)

  @handle("btn_edit", "click")
  def btn_edit_click(self, **event_args):
    """Edit this category"""
    result = alert(
      content=TextBox(placeholder="Typical Lifespan (years)", text=str(self.item['typical_lifespan_years'] or '')),
      title=f"Edit {self.item['category_name']}",
      buttons=[("Save", True), ("Cancel", False)]
    )
  
    if result:
      try:
        new_lifespan = int(result.text)
        self.item['typical_lifespan_years'] = new_lifespan
        alert("Lifespan updated!")
      except:
        alert("Please enter a valid number")

  @handle("btn_delete", "click")
  def btn_delete_click(self, **event_args):
    """Delete this category"""
    confirm = alert(
      f"Are you sure you want to delete {self.item['category_name']}?",
      buttons=[("Delete", True), ("Cancel", False)]
    )

    if confirm:
      self.item.delete()
      self.parent.raise_event('x-refresh-data')