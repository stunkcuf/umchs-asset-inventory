from ._anvil_designer import ManageCategoriesFormTemplate
from anvil import *
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

class ManageCategoriesForm(ManageCategoriesFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.repeating_panel_categories.set_event_handler('x-refresh-data', self.refresh)
    self.load_categories()

  def load_categories(self):
    """Load all categories"""
    categories = app_tables.asset_categories.search()
    self.repeating_panel_categories.items = categories

  @handle("btn_add_category", "click")
  def btn_add_category_click(self, **event_args):
    """Add new category"""
    name_box = TextBox(placeholder="Category name")
    if alert(name_box, title="Add category", buttons=[("Save", True), ("Cancel", False)]):
      category_name = (name_box.text or '').strip()
      if category_name:
        if list(app_tables.asset_categories.search(category_name=category_name)):
          alert('A category with that name already exists.')
          return
        app_tables.asset_categories.add_row(
          category_name=category_name,
          category_type="Other",
          requires_serial_number=False,
          typical_lifespan_years=10
        )
        alert("Category added!")
        self.load_categories()

  def refresh(self, **event_args):
    self.load_categories()

  @handle("btn_back", "click")
  def btn_back_click(self, **event_args):
    """Go back to main form"""
    get_open_form().show_assets()