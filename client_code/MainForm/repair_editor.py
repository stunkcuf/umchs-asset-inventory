from anvil import ColumnPanel, DatePicker, DropDown, Label, Notification, TextArea, TextBox, alert
import anvil.server


def edit_repair(asset, original=None):
  values = original or {}
  repair_date = DatePicker(date=values.get('repair_date'), placeholder='Leave blank if unknown')
  description = TextArea(text=values.get('description') or '', height=95)
  amount = values.get('cost')
  cost = TextBox(text='' if amount is None else str(amount), placeholder='Leave blank if unknown')
  work_order = TextBox(text=values.get('work_order') or '', placeholder='Optional work order or ticket number')
  site = asset['location']
  location = TextBox(text=(values.get('location') or '') if original else (site['location_name'] if site else ''))
  editor = ColumnPanel()
  editor.add_component(Label(text=asset['asset_name'] or 'Unnamed asset', bold=True))
  for label, component in (
    ('Date work was completed', repair_date), ('Repair details', description),
    ('Total paid for this repair', cost), ('Work order', work_order), ('Location at time of repair', location),
  ):
    editor.add_component(Label(text=label, role='inventory-meta'))
    editor.add_component(component)
  decision = DropDown(items=[('Keep review status', None), 'Separate expense', 'Confirmed duplicate'])
  if original and original['status'] == 'Possible duplicate':
    editor.add_component(Label(text='Compare matching repairs before choosing a duplicate status.', bold=True))
    for match in anvil.server.call('related_asset_repairs', original['id']):
      cost_label = 'Cost unknown' if match['cost'] is None else f"${match['cost']:,.2f}"
      details = [match['date'], match['description'], match['work_order'], cost_label, match['status']]
      editor.add_component(Label(text=' · '.join(value for value in details if value)))
    editor.add_component(Label(text='Duplicate check'))
    editor.add_component(decision)
  while alert(editor, title='Review repair' if original else 'Log repair',
              buttons=[('Cancel', False), ('Save repair', True)]):
    fields = (repair_date.date, description.text, cost.text, work_order.text, location.text)
    try:
      if original:
        result = anvil.server.call('review_asset_repair', original['id'], original, *fields, decision.selected_value)
      else:
        result = anvil.server.call('record_asset_repair', asset.get_id(), *fields)
    except Exception as error:
      alert(str(error), title='Could not save repair')
      continue
    pending = result['reasons'] and result['status'] != 'Confirmed duplicate'
    Notification('Repair saved for review.' if pending else 'Repair saved.', style='success').show()
    return True
  return False
