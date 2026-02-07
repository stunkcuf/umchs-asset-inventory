from ._anvil_designer import AssetDetailFormTemplate
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

class AssetDetailForm(AssetDetailFormTemplate):
  def __init__(self, item=None, **properties):
    # Set Form properties and Data Bindings.
    self.item = item  # Existing asset or None for new
    self.init_components(**properties)
    self.load_dropdowns()

    if self.item:
      self.lbl_title.text = "Edit Asset"
      self.populate_form()
    else:
      self.lbl_title.text = "Add New Asset"

  def load_dropdowns(self):
    """Populate category and location dropdowns"""
    # Load categories
    categories = app_tables.asset_categories.search()
    self.dd_category.items = [(cat['category_name'], cat) for cat in categories]

    # Load locations
    locations = app_tables.locations.search()
    self.dd_location.items = [(loc['location_name'], loc) for loc in locations]

  def populate_form(self):
    """Fill form with existing asset data"""
    self.txt_asset_name.text = self.item['asset_name']
    self.dd_category.selected_value = self.item['category']
    self.dd_location.selected_value = self.item['location']
    self.txt_make_brand.text = self.item['make_brand']
    self.txt_model.text = self.item['model']
    self.txt_serial_number.text = self.item['serial_number']
    self.date_purchase_date.date = self.item['purchase_date']
    self.txt_purchased_from.text = self.item['purchased_from']
    self.txt_original_cost.text = self.item['original_cost']
    self.txt_replacement_cost.text = self.item['current_replacement_cost']
    self.txt_lifespan.text = self.item['expected_lifespan_years']
    self.txt_replacement_year.text = self.item['target_replacement_year']
    self.dd_condition.selected_value = self.item['condition']
    self.dd_status.selected_value = self.item['status']
    self.txt_quantity.text = self.item['quantity']
    self.txt_notes.text = self.item['notes']

    # Show photo if exists
    if self.item['photo']:
      self.img_photo.source = self.item['photo']
      self.img_photo.visible = True

  @handle("btn_save", "click")
  def btn_save_click(self, **event_args):
    """This method is called when btn_save is clicked"""
    # Validation
    if not self.txt_asset_name.text:
      alert("Asset name is required!")
      return
    if not self.dd_category.selected_value:
      alert("Category is required!")
      return
    if not self.dd_location.selected_value:
      alert("Location is required!")
      return

    # Prepare data
    data = {
      'asset_name': self.txt_asset_name.text,
      'category': self.dd_category.selected_value,
      'location': self.dd_location.selected_value,
      'make_brand': self.txt_make_brand.text,
      'model': self.txt_model.text,
      'serial_number': self.txt_serial_number.text,
      'purchase_date': self.date_purchase_date.date,
      'purchased_from': self.txt_purchased_from.text,
      'original_cost': self.txt_original_cost.text,
      'current_replacement_cost': self.txt_replacement_cost.text,
      'expected_lifespan_years': self.txt_lifespan.text,
      'target_replacement_year': self.txt_replacement_year.text,
      'condition': self.dd_condition.selected_value,
      'status': self.dd_status.selected_value,
      'quantity': self.txt_quantity.text or 1,
      'notes': self.txt_notes.text,
      'photo': self.file_photo.file
    }

    # Save
    if self.item:
      # Update existing
      self.item.update(**data)
      alert("Asset updated successfully!")
    else:
      # Create new
      app_tables.assets.add_row(**data)
      alert("Asset added successfully!")

    # Go back
    self.btn_cancel_click()

  @handle("btn_cancel", "click")
  def btn_cancel_click(self, **event_args):
    """This method is called when btn_cancel is clicked"""
    from .MainForm import MainForm
    get_open_form().content_panel.clear()

  @handle("img_photo", "change")
  def img_photo_change(self, file, **event_args):
    """This method is called when a new file is loaded into this FileLoader"""
    pass
