from ._anvil_designer import AssetListFormTemplate
from anvil import *
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

class AssetListForm(AssetListFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.load_filters()
    self.load_assets()

  def load_filters(self):
    """Populate filter dropdowns"""
    locations = app_tables.locations.search()
    location_names = ["All"] + [loc['location_name'] for loc in locations]
    self.dd_filter_location.items = location_names
    self.dd_filter_location.selected_value = "All"

    categories = app_tables.asset_categories.search()
    category_names = ["All"] + [cat['category_name'] for cat in categories]
    self.dd_filter_category.items = category_names
    self.dd_filter_category.selected_value = "All"

    self.dd_filter_status.items = ["All", "In Service", "In Storage", "Retired", "Disposed"]
    self.dd_filter_status.selected_value = "All"

  def load_assets(self):
    """Load assets based on filters"""
    query = {}

    if self.dd_filter_location.selected_value != "All":
      location = app_tables.locations.get(location_name=self.dd_filter_location.selected_value)
      query['location'] = location

    if self.dd_filter_category.selected_value != "All":
      category = app_tables.asset_categories.get(category_name=self.dd_filter_category.selected_value)
      query['category'] = category

    if self.dd_filter_status.selected_value != "All":
      query['status'] = self.dd_filter_status.selected_value

    assets = app_tables.assets.search(**query)
    self.repeating_panel_assets.items = list(assets)

  @handle("dd_filter_location", "change")
  def dd_filter_location_change(self, **event_args):
    """This method is called when dd_filter_location selection changes"""
    self.load_assets()

  @handle("dd_filter_category", "change")
  def dd_filter_category_change(self, **event_args):
    """This method is called when dd_filter_category selection changes"""
    self.load_assets()

  @handle("dd_filter_status", "change")
  def dd_filter_status_change(self, **event_args):
    """This method is called when dd_filter_status selection changes"""
    self.load_assets()

  @handle("btn_back", "click")
  def btn_back_click(self, **event_args):
    """This method is called when btn_back is clicked"""
    open_form('MainForm')

  @handle("repeating_panel_assets", "x-refresh-data")
  def refresh_data(self, **event_args):
    """Refresh the asset list"""
    self.load_assets()

  @handle("repeating_panel_assets", "x-edit-asset")
  def edit_asset(self, asset, **event_args):
    """Handle edit asset event from row template"""
    from ..AssetDetailForm import AssetDetailForm
    get_open_form().content_panel.clear()
    get_open_form().content_panel.add_component(AssetDetailForm(item=asset))