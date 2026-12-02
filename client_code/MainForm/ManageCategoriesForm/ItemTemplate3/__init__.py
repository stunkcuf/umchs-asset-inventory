from ._anvil_designer import ItemTemplate3Template
from anvil import *
import anvil.server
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
    current = self.item['typical_lifespan_years']
    lifespan = TextBox(placeholder='Typical lifespan in years', text='' if current is None else str(current))
    if alert(lifespan, title=f"Edit {self.item['category_name']}", buttons=[('Save', True), ('Cancel', False)]):
      try:
        years = float(lifespan.text)
        if not years.is_integer() or years <= 0:
          raise ValueError
      except (TypeError, ValueError):
        alert('Enter a positive whole number of years.')
        return
      try:
        anvil.server.call('update_inventory_category_lifespan', self.item.get_id(), int(years))
        self.parent.raise_event('x-refresh-data')
      except Exception as error:
        alert(str(error), title='Unable to update category')

  @handle("btn_delete", "click")
  def btn_delete_click(self, **event_args):
    """Delete this category"""
    confirm = alert(
      f"Are you sure you want to delete {self.item['category_name']}?",
      buttons=[("Delete", True), ("Cancel", False)]
    )

    if confirm:
      try:
        anvil.server.call('delete_inventory_reference', 'category', self.item.get_id())
        self.parent.raise_event('x-refresh-data')
      except Exception as error:
        alert(str(error), title='Unable to delete category')