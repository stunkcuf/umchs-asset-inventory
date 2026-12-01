from ._anvil_designer import RowTemplate1Template
from anvil import *
import anvil.server


class RowTemplate1(RowTemplate1Template):
  def __init__(self, **properties):
    self.init_components(**properties)
    if not self.item:
      return
    asset = self.item
    location, category = asset['location'], asset['category']
    self.asset_name.text = asset['asset_name'] or 'Unnamed asset'
    self.status.text = asset['status'] or 'No status'
    self.location_category.text = ' · '.join(filter(None, (
      location['location_name'] if location else 'No location',
      category['category_name'] if category else 'No category',
    )))
    self.identifiers.text = ' · '.join(filter(None, (
      asset['make_brand'], asset['model'],
      f"Serial {asset['serial_number']}" if asset['serial_number'] else '',
    )))
    self.identifiers.visible = bool(self.identifiers.text)

  @handle('btn_edit', 'click')
  def btn_edit_click(self, **event_args):
    self.parent.raise_event('x-edit-asset', asset=self.item)

  @handle('btn_delete', 'click')
  def btn_delete_click(self, **event_args):
    if confirm(f"Delete {self.asset_name.text} from Asset Inventory?"):
      try:
        anvil.server.call('delete_asset_without_repairs', self.item.get_id())
        self.parent.raise_event('x-refresh-data')
        Notification('Asset deleted.', style='success').show()
      except Exception as error:
        alert(str(error), title='Could not delete asset')
