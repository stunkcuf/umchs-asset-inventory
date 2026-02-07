from ._anvil_designer import SearchFormTemplate
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

class SearchForm(SearchFormTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)

  def btn_search_click(self, **event_args):
    """This method is called when btn_search is clicked"""
    search_text = self.txt_search.text.lower()

    if not search_text:
      alert("Please enter a search term")
      return

    # Search across multiple fields
    results = []
    all_assets = app_tables.assets.search()

    for asset in all_assets:
      # Check each field
      if (search_text in str(asset['asset_name']).lower() or
          search_text in str(asset['make_brand']).lower() or
          search_text in str(asset['model']).lower() or
          search_text in str(asset['serial_number']).lower()):
        results.append(asset)

    self.data_grid_results.items = results

    if len(results) == 0:
      alert(f"No assets found matching '{search_text}'")

  def btn_back_click(self, **event_args):
    """This method is called when btn_back is clicked"""
    from .MainForm import MainForm
    get_open_form().content_panel.clear()