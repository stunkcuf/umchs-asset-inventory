from ._anvil_designer import ReportsFormTemplate
from ..repair_editor import edit_repair
from anvil import *
import anvil.media
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

def location_name(asset):
  return asset['location']['location_name'] if asset['location'] else 'No location'


def retired_or_disposed(asset):
  return (asset['status'] or '').strip().lower() in ('retired', 'disposed')


class ReportsForm(ReportsFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)

  @handle("btn_insurance_summary", "click")
  def btn_insurance_summary_click(self, **event_args):
    self.report_panel.clear()
    output = Label(text='Loading insurance summary…', role='inventory-report')
    self.report_panel.add_component(output)
    try:
      report = anvil.server.call('inventory_insurance_summary')
    except Exception as error:
      output.text = f'Could not load insurance summary. {error}'
      return
    lines = [
      'Insurance Summary',
      f"${report['total']:,.2f} known replacement value across {report['records']} records",
      f"{report['units']} known units · {report['unknown_quantity']} records without a valid quantity",
      f"{report['missing_cost']} records without a valid replacement cost",
      'Costs are recorded for the whole asset record.',
    ]
    for label, key in (('By location', 'locations'), ('By category', 'categories')):
      lines.extend(('', label))
      for name, cost in sorted(report[key].items(), key=lambda item: item[1], reverse=True):
        lines.append(f'{name} · ${cost:,.2f}')
    output.text = '\n'.join(lines)

  @handle("btn_budget_forecast", "click")
  def btn_budget_forecast_click(self, **event_args):
    from datetime import date

    self.report_panel.clear()
    self.btn_budget_forecast.enabled = False
    output = Label(text='Loading budget forecast…', role='inventory-report')
    self.report_panel.add_component(output)
    try:
      forecast = anvil.server.call('inventory_budget_forecast', date.today().year)
    except Exception as error:
      output.text = f'Could not load the budget forecast. {error}'
      return
    finally:
      self.btn_budget_forecast.enabled = True

    rows = ['Costs are recorded for the whole asset record.', '']
    groups = forecast['groups']
    for group in groups:
      line = f"{group['label']} · {group['count']} records · {group['units']} known units · ${group['known_cost']:,.2f}"
      if group['missing_cost']:
        line += f" · {group['missing_cost']} without a valid replacement cost"
      if group['unknown_quantity']:
        line += f" · {group['unknown_quantity']} without a valid quantity"
      rows.append(line)

    forecast_cost = sum(group['known_cost'] for group in groups[2:])
    rows += ['', f'Next 3 years · ${forecast_cost:,.2f} in known costs']
    if forecast['unscheduled']:
      rows.append(f"{forecast['unscheduled']} unscheduled assets need a target replacement year "
                  'or a purchase date and expected lifespan.')
    if forecast['later']:
      rows.append(f"{forecast['later']} assets are due after the forecast period.")
    output.text = '\n'.join(rows)

  @handle('btn_repair_spending', 'click')
  def repair_spending_click(self, **event_args):
    from datetime import date

    year = TextBox(text=str(date.today().year), placeholder='Calendar year')
    if not alert(year, title='Repair spending by year', buttons=[('Cancel', False), ('Run report', True)]):
      return
    try:
      selected_year = int(year.text)
      spending = anvil.server.call('inventory_repair_spending', selected_year)
      rows = spending['locations']
    except Exception as error:
      alert(str(error), title='Could not load repair spending')
      return
    self.report_panel.clear()
    total = sum(row['total'] for row in rows)
    count = sum(row['count'] for row in rows)
    missing = sum(row['unknown'] for row in rows)
    self.report_panel.add_component(Label(text=f'Repair spending · {selected_year}', role='inventory-section'))
    self.report_panel.add_component(Label(
      text=f'${total:,.2f} in known costs · {count} repairs · {missing} without a cost', bold=True
    ))
    if not rows:
      self.report_panel.add_component(Label(text='No repairs recorded for this year.'))
    for row in rows:
      self.report_panel.add_component(Label(
        text=f"{row['location']} · ${row['total']:,.2f} · {row['count']} repairs · {row['unknown']} without a cost"
      ))

    held = spending['excluded_duplicates']
    if held:
      self.report_panel.add_component(Label(
        text=f'{held} possible or confirmed duplicate repairs are excluded from spending.',
        role='inventory-meta'
      ))
    undated = spending['undated']
    if undated['count']:
      self.report_panel.add_component(Label(
        text=f"Undated repairs · {undated['count']} records · ${undated['total']:,.2f} in known costs"
             f" · {undated['unknown']} without a cost. Outside annual totals.",
        role='inventory-meta'
      ))

  @handle("btn_aging_report", "click")
  def btn_aging_report_click(self, **event_args):
    """Show asset age and remaining lifespan"""
    self.report_panel.clear()

    from datetime import datetime
    current_year = datetime.now().year

    assets = app_tables.assets.search()

    aging_assets = []
    for asset in assets:
      if not retired_or_disposed(asset) and asset['purchase_date'] and asset['purchase_date'].year <= current_year:
        purchase_year = asset['purchase_date'].year
        age = current_year - purchase_year
        lifespan = asset['expected_lifespan_years'] or (asset['category']['typical_lifespan_years'] if asset['category'] else None)

        if lifespan and lifespan > 0:
          remaining = lifespan - age
          aging_assets.append({
            'name': asset['asset_name'],
            'age': age,
            'lifespan': lifespan,
            'remaining': remaining,
            'location': location_name(asset)
          })

    # Sort by remaining years (lowest first)
    aging_assets.sort(key=lambda x: x['remaining'])

    report_text = f"ASSET AGING REPORT\n\n"
    report_text += ("Assets nearing end of life:\n\n" if aging_assets else
                    "No assets have both a usable purchase date and expected lifespan.")

    for a in aging_assets[:20]:  # Top 20
      report_text += f"{a['name']} ({a['location']})\n"
      report_text += f"  Age: {a['age']} years, Remaining: {a['remaining']} years\n\n"

    lbl_report = Label(text=report_text, align="left", role="inventory-report")
    self.report_panel.add_component(lbl_report)

  @handle("btn_location_inventory", "click")
  def btn_location_inventory_click(self, **event_args):
    """List current assets that meet the minimum purchase cost."""
    self.report_panel.clear()

    minimum_cost = 5000
    lines = ['Location Inventory Report', f'Whole-asset purchase cost of ${minimum_cost:,.0f} or more']
    found = False
    unknown_costs = 0
    for location in app_tables.locations.search(status='Active'):
      assets = []
      for asset in app_tables.assets.search(location=location):
        cost = asset['original_cost']
        if retired_or_disposed(asset):
          continue
        if cost is None or not 0 <= cost < float('inf'):
          unknown_costs += 1
        elif cost >= minimum_cost:
          assets.append((asset['asset_name'] or 'Unnamed asset', cost))
      if assets:
        found = True
        lines.extend(('', f"{location['location_name']} · {len(assets)} assets"))
        for name, cost in assets:
          lines.append(f'  • {name} · ${cost:,.2f}')

    if not found:
      lines.extend(('', 'No current assets at active locations meet the purchase-cost minimum.'))
    if unknown_costs:
      lines.extend(('', f'{unknown_costs} otherwise eligible records lack a valid purchase cost.'))
    self.report_panel.add_component(Label(text='\n'.join(lines), align='left', role='inventory-report'))

  @handle("btn_back", "click")
  def btn_back_click(self, **event_args):
    """This method is called when btn_back is clicked"""
    get_open_form().show_assets()

  @handle("btn_data_quality", "click")
  def btn_data_quality_click(self, **event_args):
    """Show missing data for assets still in scope for follow-up."""
    self.report_panel.clear()

    try:
      report = anvil.server.call('inventory_data_quality')
    except Exception as error:
      self.report_panel.add_component(Label(text=f'Could not load Data Quality. {error}'))
      return
    complete, incomplete = report['complete'], report['rows']

    self.report_panel.add_component(Label(text='Data Quality Report', role='inventory-section'))
    self.show_attention()
    self.report_panel.add_component(Label(
      text=f'{complete} complete · {len(incomplete)} need information', bold=True
    ))
    fields = ', '.join(label.lower() for label in report['required'])
    self.report_panel.add_component(Label(
      text=f'A complete record has {fields}. A serial number is required only when the category requires one.',
      role='inventory-meta'
    ))
    self.report_panel.add_component(Label(
      text='Excludes retired and disposed assets and assets at closed locations.', role='inventory-meta'
    ))
    if not incomplete:
      message = 'All assets in scope are complete.' if complete else 'No assets are in scope.'
      self.report_panel.add_component(Label(text=message))
      return

    incomplete.sort(key=lambda entry: (location_name(entry['asset']), entry['asset']['asset_name'] or ''))
    results = ColumnPanel()
    self.report_panel.add_component(results)
    more = Button(text='Show more assets', role='inventory-secondary')
    self.report_panel.add_component(more)

    def show_next(**event_args):
      start = len(results.get_components())
      for entry in incomplete[start:start + 25]:
        asset = entry['asset']
        card = ColumnPanel(role='inventory-card')
        link = Link(text=f"{asset['asset_name'] or 'Unnamed asset'} · {location_name(asset)}", tag=asset)
        link.set_event_handler('click', self.edit_asset_from_report)
        card.add_component(link)
        for key, label in (('missing', 'Missing'), ('invalid', 'Needs correction')):
          if entry[key]:
            card.add_component(Label(text=f'{label} · ' + ', '.join(entry[key]), role='inventory-meta'))
        results.add_component(card)
      more.visible = len(results.get_components()) < len(incomplete)

    more.set_event_handler('click', show_next)
    show_next()

  def show_attention(self):
    section = ColumnPanel(role='inventory-card')
    self.report_panel.add_component(section)
    section.add_component(Label(text='Needs attention', role='inventory-section'))
    try:
      pending = anvil.server.call('inventory_attention')
    except Exception as error:
      section.add_component(Label(text=f'Could not load the review queue. {error}'))
      return
    if not any(pending.values()):
      section.add_component(Label(text='No saved changes, matching names, or repairs waiting for review.'))
      return
    for group in pending['duplicates']:
      kind = group['kind']
      names = ', '.join(repr(match['name']) for match in group['matches'])
      section.add_component(Label(text=f'Possible duplicate {kind} names · {names}'))
      button = Button(text=f"Manage {'locations' if kind == 'location' else 'categories'}",
                      role='inventory-secondary')
      button.set_event_handler('click', get_open_form().btn_locations_click if kind == 'location'
                               else get_open_form().btn_categories_click)
      section.add_component(button)
    for edit in pending['edits']:
      link = Link(text=f"Compare saved edit · {edit['name']} · {edit['author']}", tag=edit['id'])
      link.set_event_handler('click', self.compare_saved_edit)
      section.add_component(link)
    for entry in pending['repairs']:
      repair = entry['repair']
      name = entry['asset']['asset_name'] or 'Unnamed asset'
      link = Link(text=f"Review repair · {name} · {repair['description'] or 'Description missing'}", tag=entry)
      link.set_event_handler('click', self.review_repair)
      section.add_component(link)
      section.add_component(Label(text=' · '.join(repair['reasons']), role='inventory-meta'))

  def review_repair(self, sender, **event_args):
    entry = sender.tag
    try:
      if edit_repair(entry['asset'], entry['repair']):
        self.btn_data_quality_click()
    except Exception as error:
      alert(str(error), title='Could not load repair review')

  def compare_saved_edit(self, sender, **event_args):
    try:
      result = anvil.server.call('inventory_asset_edit_comparison', sender.tag)
      panel = ColumnPanel()
      if result['revision'] is None:
        panel.add_component(Label(text='The original asset is unavailable. The saved values are shown below.'))
      else:
        panel.add_component(Label(text='Choose the saved values you want to apply. Fields left unchecked keep their current values.'))
      controls = {}
      for field, current, proposed in result['fields']:
        name = field.replace('_', ' ').capitalize()
        choice = CheckBox(text=name, enabled=result['revision'] is not None)
        panel.add_component(choice)
        controls[field] = choice
        for label, value in (('Current', current), ('Saved', proposed)):
          if field == 'photo' and value:
            panel.add_component(Label(text=label))
            panel.add_component(Image(source=value, height=130, display_mode='shrink_to_fit'))
          else:
            panel.add_component(Label(text=f"{label} · {'(blank)' if value in (None, '') else value}"))
      buttons = [('Close', False)]
      if result['revision'] is not None:
        buttons.append(('Resolve review', True))
      if alert(panel, title='Compare asset changes', large=True, buttons=buttons):
        selected = [field for field, choice in controls.items() if choice.checked]
        anvil.server.call('resolve_inventory_asset_edit', sender.tag, result['revision'], selected)
        self.btn_data_quality_click()
    except Exception as error:
      alert(str(error), title='Could not review saved changes')

  @handle('btn_possible_repairs', 'click')
  def possible_repairs_click(self, **event_args):
    self.report_panel.clear()
    self.report_panel.add_component(Label(text='Possible repair entries', role='inventory-section'))
    status = Label(text='Checking asset names, notes, and costs…', role='inventory-meta')
    self.report_panel.add_component(status)
    try:
      matches = anvil.server.call('inventory_possible_repair_rows')
    except Exception as error:
      status.text = f'Could not run the review. {error}'
      return
    status.text = (
      f'{len(matches)} records to verify. Compare each record with its invoice or work order.'
      if matches else 'No records matched the repair review rules.'
    )
    results = ColumnPanel()
    self.report_panel.add_component(results)
    more = Button(text='Show more records', role='inventory-secondary')
    self.report_panel.add_component(more)

    def show_next(**event_args):
      start = len(results.get_components())
      for asset, reasons in matches[start:start + 25]:
        card = ColumnPanel(role='inventory-card')
        link = Link(text=f"{asset['asset_name'] or 'Unnamed asset'} · {location_name(asset)}", tag=asset)
        link.set_event_handler('click', self.edit_asset_from_report)
        card.add_component(link)
        card.add_component(Label(text=' · '.join(reasons), role='inventory-meta'))
        for field, label in (('original_cost', 'Recorded purchase cost'),
                             ('current_replacement_cost', 'Recorded replacement cost')):
          if asset[field] is not None:
            card.add_component(Label(text=f'{label}: ${asset[field]:,.2f}', role='inventory-meta'))
        if asset['notes']:
          card.add_component(Label(text=asset['notes'], role='inventory-report'))
        results.add_component(card)
      more.visible = len(results.get_components()) < len(matches)

    more.set_event_handler('click', show_next)
    show_next()

  @handle('btn_asset_audit_csv', 'click')
  def export_asset_audit(self, **event_args):
    self.download_audit('inventory_assets_audit_csv')

  @handle('btn_repair_audit_csv', 'click')
  def export_repair_audit(self, **event_args):
    self.download_audit('inventory_repairs_audit_csv')

  @handle('btn_transfer_audit_csv', 'click')
  def export_transfer_audit(self, **event_args):
    self.download_audit('inventory_transfers_audit_csv')

  def download_audit(self, function_name):
    try:
      anvil.media.download(anvil.server.call(function_name))
    except Exception as error:
      alert(str(error), title='Unable to export audit data')

  def edit_asset_from_report(self, sender, **event_args):
    """Open edit form for the clicked asset"""
    asset = sender.tag
    from ..AssetDetailForm import AssetDetailForm
    get_open_form().show_screen(AssetDetailForm, item=asset)