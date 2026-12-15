from ._anvil_designer import SearchFormTemplate
from anvil import *
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
import anvil.server

class SearchForm(SearchFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)

  def do_search(self):
    """Perform the search"""
    search_text = self.txt_search.text.lower()

    if not search_text:
      alert("Please enter a search term")
      return

    results = anvil.server.call('inventory_search_assets', search_text)

    self.repeating_panel_results.items = results

    if len(results) == 0:
      alert(f"No assets found matching '{search_text}'")
    else:
      alert(f"Found {len(results)} assets")

  @handle("btn_search", "click")
  def btn_search_click(self, **event_args):
    """This method is called when btn_search is clicked"""
    self.do_search()

  @handle("txt_search", "pressed_enter")
  def txt_search_pressed_enter(self, **event_args):
    """This method is called when the user presses Enter in txt_search"""
    self.do_search()

  @handle("btn_back", "click")
  def btn_back_click(self, **event_args):
    """This method is called when btn_back is clicked"""
    open_form('MainForm')