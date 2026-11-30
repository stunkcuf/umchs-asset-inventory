from ._anvil_designer import AssetListFormTemplate
from anvil import *
import anvil.media
import anvil.server


class AssetListForm(AssetListFormTemplate):
  def __init__(self, focus_search=False, **properties):
    self.init_components(**properties)
    self.page = 0
    self.options_loaded = False
    self.search_term = ''
    self.focus_search = focus_search

  def form_show(self, **event_args):
    if not self.options_loaded:
      self.load_assets()
    if self.focus_search:
      self.txt_search.focus()
      self.focus_search = False

  def filters(self):
    return (
      self.dd_filter_location.selected_value, self.dd_filter_category.selected_value,
      self.dd_filter_status.selected_value, self.search_term,
    )

  def load_assets(self):
    self.result_count.text = 'Loading assets…'
    try:
      data = anvil.server.call('inventory_page', *self.filters(), page=self.page,
                               include_options=not self.options_loaded)
    except Exception:
      self.result_count.text = 'Assets could not be loaded. Select Search to try again.'
      return
    if not self.options_loaded:
      self.dd_filter_location.items = [('All locations', None)] + data['locations']
      self.dd_filter_category.items = [('All categories', None)] + data['categories']
      self.dd_filter_status.items = [('All statuses', None)] + [(s, s) for s in
        ('In Service', 'In Storage', 'Retired', 'Disposed')]
      self.options_loaded = True
    self.page = data['page']
    self.repeating_panel_assets.items = data['assets']
    first = self.page * data['page_size']
    last = first + len(data['assets'])
    total = data['total']
    self.result_count.text = f'{first + 1}–{last} of {total} assets' if total else 'No assets match these filters.'
    self.previous_button.visible = self.page > 0
    self.next_button.visible = last < total

  def apply_filters(self):
    self.page = 0
    self.search_term = (self.txt_search.text or '').strip()
    self.load_assets()

  @handle('search_button', 'click')
  def search_button_click(self, **event_args):
    self.apply_filters()

  @handle('txt_search', 'pressed_enter')
  def search_enter(self, **event_args):
    self.apply_filters()

  @handle("dd_filter_location", "change")
  def location_change(self, **event_args):
    self.apply_filters()

  @handle("dd_filter_category", "change")
  def category_change(self, **event_args):
    self.apply_filters()

  @handle("dd_filter_status", "change")
  def status_change(self, **event_args):
    self.apply_filters()

  @handle('previous_button', 'click')
  def previous_page(self, **event_args):
    self.page -= 1
    self.load_assets()

  @handle('next_button', 'click')
  def next_page(self, **event_args):
    self.page += 1
    self.load_assets()

  @handle('export_button', 'click')
  def export_click(self, **event_args):
    try:
      anvil.media.download(anvil.server.call('inventory_assets_csv', *self.filters()))
    except Exception as error:
      alert(str(error), title='Could not export assets')

  @handle('repeating_panel_assets', 'x-refresh-data')
  def refresh_data(self, **event_args):
    self.load_assets()

  @handle('repeating_panel_assets', 'x-edit-asset')
  def edit_asset(self, asset, **event_args):
    from ..AssetDetailForm import AssetDetailForm
    get_open_form().show_screen(AssetDetailForm, item=asset)
