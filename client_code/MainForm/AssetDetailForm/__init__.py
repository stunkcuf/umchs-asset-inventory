from ._anvil_designer import AssetDetailFormTemplate
from anvil import *
import anvil.server
from math import isfinite


def optional_number(value, label, integer=False):
  text = str(value).strip() if value is not None else ''
  if not text:
    return None
  try:
    number = float(text)
    if not isfinite(number) or (integer and not number.is_integer()):
      raise ValueError
  except ValueError:
    expected = 'a whole number' if integer else 'a number'
    raise ValueError(f'{label} must be {expected}.')
  return int(number) if integer else number


class AssetDetailForm(AssetDetailFormTemplate):
  def __init__(self, item=None, **properties):
    self.init_components(item=item, **properties)
    self.loaded = False
    self.repair_history_button.visible = bool(item)
    self.log_repair_button.visible = bool(item)
    self.find_asset_for_repair.visible = not item
    if not item:
      self.repair_help.text = 'Use Add asset for a separate piece of equipment. To record a repair or replacement part, find the existing asset.'
    self.lbl_title.text = 'Edit asset' if item else 'Add asset'

  def form_show(self, **event_args):
    if self.loaded:
      return
    try:
      options = anvil.server.call('inventory_asset_options')
      self.dd_category.items = [('Select a category', None)] + options['categories']
      self.dd_location.items = [('Select a location', None)] + options['locations']
      if self.item:
        snapshot = anvil.server.call('inventory_asset_snapshot', self.item.get_id())
        self.item = snapshot['asset']
        self.revision = snapshot['revision']
        self.storage_card.visible = snapshot['mobility']['available']
        self.mobility_dropdown.selected_value = snapshot['mobility']['value']
        self.populate_form()
      else:
        self.dd_status.selected_value = 'In Service'
        self.txt_quantity.text = '1'
      self.loaded = True
      self.btn_save.enabled = True
      self.load_status.text = ''
    except Exception as error:
      self.load_status.text = f'Could not load the asset form. {error}'

  def populate_form(self):
    item = self.item
    for component, field in (
      (self.txt_asset_name, 'asset_name'), (self.txt_make_brand, 'make_brand'),
      (self.txt_model, 'model'), (self.txt_serial_number, 'serial_number'),
      (self.txt_purchased_from, 'purchased_from'), (self.txt_original_cost, 'original_cost'),
      (self.txt_replacement_cost, 'current_replacement_cost'), (self.txt_lifespan, 'expected_lifespan_years'),
      (self.txt_replacement_year, 'target_replacement_year'), (self.txt_quantity, 'quantity'),
      (self.txt_notes, 'notes'),
    ):
      component.text = '' if item[field] is None else str(item[field])
    self.dd_category.selected_value = item['category']
    self.dd_location.selected_value = item['location']
    self.dd_condition.selected_value = item['condition']
    self.dd_status.selected_value = item['status']
    self.date_purchase_date.date = item['purchase_date']
    self.view_photo.visible = bool(item['photo'])
    self.file_photo.text = 'Replace photo' if item['photo'] else 'Attach photo'

  @handle('view_photo', 'click')
  def view_photo_click(self, **event_args):
    photo = self.file_photo.file or (self.item['photo'] if self.item else None)
    if photo:
      alert(Image(source=photo, height=430, display_mode='shrink_to_fit'),
            title='Asset photo', large=True, buttons=[('Close', None)])

  @handle('file_photo', 'change')
  def photo_changed(self, file, **event_args):
    self.view_photo.visible = bool(file or (self.item and self.item['photo']))

  @handle('btn_save', 'click')
  def btn_save_click(self, **event_args):
    name = (self.txt_asset_name.text or '').strip()
    if not all((name, self.dd_category.selected_value, self.dd_location.selected_value)):
      alert('Enter an asset name and choose a category and location.')
      return
    self.btn_save.enabled = False
    try:
      quantity = optional_number(self.txt_quantity.text, 'Quantity', integer=True)
      data = {
        'asset_name': name, 'category': self.dd_category.selected_value,
        'location': self.dd_location.selected_value, 'make_brand': self.txt_make_brand.text,
        'model': self.txt_model.text, 'serial_number': self.txt_serial_number.text,
        'purchase_date': self.date_purchase_date.date, 'purchased_from': self.txt_purchased_from.text,
        'original_cost': optional_number(self.txt_original_cost.text, 'Original cost'),
        'current_replacement_cost': optional_number(self.txt_replacement_cost.text, 'Replacement cost'),
        'expected_lifespan_years': optional_number(self.txt_lifespan.text, 'Expected lifespan'),
        'target_replacement_year': optional_number(self.txt_replacement_year.text, 'Replacement year', integer=True),
        'condition': self.dd_condition.selected_value, 'status': self.dd_status.selected_value,
        'quantity': quantity if quantity is not None else (self.item['quantity'] if self.item else 1),
        'notes': self.txt_notes.text,
      }
      if self.file_photo.file:
        data['photo'] = self.file_photo.file
      anvil.server.call('save_inventory_asset', data,
                        self.item.get_id() if self.item else None,
                        self.revision if self.item else None,
                        self.mobility_dropdown.selected_value if self.storage_card.visible else None)
    except Exception as error:
      alert(str(error), title='Could not save asset')
      return
    finally:
      self.btn_save.enabled = True
    Notification('Asset saved.', style='success').show()
    get_open_form().show_assets()

  @handle('find_asset_for_repair', 'click')
  def find_asset_for_repair_click(self, **event_args):
    get_open_form().show_assets(focus_search=True)

  def load_repair_history(self):
    try:
      return anvil.server.call('asset_repair_history', self.item.get_id())
    except Exception as error:
      alert(str(error), title='Repair history unavailable')
      return None

  @handle('log_repair_button', 'click')
  def log_repair_click(self, **event_args):
    if self.load_repair_history() is not None:
      self.log_repair(self.item)

  @handle('repair_history_button', 'click')
  def repair_history_click(self, **event_args):
    asset = self.item
    rows = self.load_repair_history()
    if rows is None:
      return
    history = ColumnPanel()
    if not rows:
      history.add_component(Label(text='No repairs recorded.'))
    known_cost = sum(row['cost'] for row in rows if row['cost'] is not None)
    unknown = sum(row['cost'] is None for row in rows)
    history.add_component(Label(text=f'Known repair spending: ${known_cost:,.2f} · {unknown} without a cost',
                                role='inventory-item-title'))
    for row in rows:
      cost = 'Cost not recorded' if row['cost'] is None else f"${row['cost']:,.2f}"
      details = ' · '.join(value for value in (row['date'], row['location'], row['work_order'], cost) if value)
      history.add_component(Label(text=row['description'], bold=True))
      history.add_component(Label(text=details, role='inventory-meta'))
    if alert(history, title='Repair history', large=True, buttons=[('Close', False), ('Log repair', True)]):
      self.log_repair(asset)

  def log_repair(self, asset):
    repair_date = DatePicker(placeholder='Leave blank if the date is unknown')
    description = TextArea(placeholder='Example: Replaced the blower motor and tested the unit', height=95)
    cost = TextBox(placeholder='Leave blank if cost is unknown')
    work_order = TextBox(placeholder='Optional work order or ticket number')
    location = TextBox(text=asset['location']['location_name'] if asset['location'] else '')
    editor = ColumnPanel()
    editor.add_component(Label(text=asset['asset_name'] or 'Unnamed asset', bold=True))
    for label, component in (
      ('Date work was completed (if known)', repair_date), ('Repair details', description), ('Total paid for this repair', cost),
      ('Work order', work_order), ('Location at time of repair', location),
    ):
      editor.add_component(Label(text=label, role='inventory-meta'))
      editor.add_component(component)
    while alert(editor, title='Log repair', buttons=[('Cancel', False), ('Save repair', True)]):
      try:
        created = anvil.server.call('record_asset_repair', asset.get_id(), repair_date.date,
                                    description.text, cost.text, work_order.text, location.text)
        if created == 'same_work_order':
          if not confirm('This asset already has a repair with that work order. Save this as a separate charge?'):
            continue
          created = anvil.server.call('record_asset_repair', asset.get_id(), repair_date.date,
                                      description.text, cost.text, work_order.text, location.text,
                                      allow_same_work_order=True)
      except Exception as error:
        alert(str(error), title='Could not save repair')
        continue
      message = 'Repair saved.' if created else 'This repair is already recorded.'
      Notification(message, style='success').show()
      break

  @handle('btn_cancel', 'click')
  def btn_cancel_click(self, **event_args):
    get_open_form().show_assets()
