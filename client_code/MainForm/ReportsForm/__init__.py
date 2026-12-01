from ._anvil_designer import ReportsFormTemplate
from anvil import *
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

def location_name(asset):
  return asset['location']['location_name'] if asset['location'] else 'No location'


def retired_or_disposed(asset):
  return (asset['status'] or '').strip().lower() in ('retired', 'disposed')


def needs_data_quality_review(asset):
  if retired_or_disposed(asset):
    return False
  location = asset['location']
  return not location or (location['status'] or '').strip().lower() != 'closed'


DATA_QUALITY_FIELDS = (
  ('Location', lambda asset: bool(asset['location'])),
  ('Category', lambda asset: bool(asset['category'])),
  ('Manufacturer', lambda asset: bool((asset['make_brand'] or '').strip())),
  ('Purchase date', lambda asset: asset['purchase_date'] is not None),
  ('Replacement cost', lambda asset: asset['current_replacement_cost'] is not None),
  ('Target replacement year', lambda asset: bool(asset['target_replacement_year'])),
)


def missing_quality_fields(asset):
  missing = [label for label, has_value in DATA_QUALITY_FIELDS if not has_value(asset)]
  category = asset['category']
  if category and category['requires_serial_number'] and not (asset['serial_number'] or '').strip():
    missing.append('Serial number')
  return missing


class ReportsForm(ReportsFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)

  @handle("btn_insurance_summary", "click")
  def btn_insurance_summary_click(self, **event_args):
    """Insurance summary - total replacement cost by location and category"""
    self.report_panel.clear()

    # Get all assets
    assets = app_tables.assets.search()

    # Calculate totals
    total_cost = 0
    missing_cost = 0
    included = 0
    location_totals = {}
    category_totals = {}

    for asset in assets:
      if retired_or_disposed(asset):
        continue
      included += 1
      stored_cost = asset['current_replacement_cost']
      missing_cost += stored_cost is None
      cost = stored_cost or 0
      total_cost += cost

      # By location
      loc_name = location_name(asset)
      location_totals[loc_name] = location_totals.get(loc_name, 0) + cost

      # By category
      cat_name = (asset['category']['category_name'] if asset['category'] else 'No category')
      category_totals[cat_name] = category_totals.get(cat_name, 0) + cost

    # Display report
    report_text = f"INSURANCE SUMMARY REPORT\n\n"
    report_text += f"Known replacement value for {included} asset records: ${total_cost:,.2f}\n"
    if missing_cost:
      report_text += f"Replacement cost missing for {missing_cost} asset records.\n"
    report_text += "\n"
    report_text += f"BY LOCATION:\n"
    for loc, cost in sorted(location_totals.items(), key=lambda x: x[1], reverse=True):
      report_text += f"  {loc}: ${cost:,.2f}\n"

    report_text += f"\nBY CATEGORY:\n"
    for cat, cost in sorted(category_totals.items(), key=lambda x: x[1], reverse=True):
      report_text += f"  {cat}: ${cost:,.2f}\n"

    lbl_report = Label(text=report_text, align="left", role="inventory-report")
    self.report_panel.add_component(lbl_report)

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

    rows = []
    groups = forecast['groups']
    for group in groups:
      line = f"{group['label']} · {group['count']} assets · ${group['known_cost']:,.2f} in known costs"
      if group['missing_cost']:
        line += f" · {group['missing_cost']} missing replacement cost"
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
      rows = anvil.server.call('inventory_repair_spending', selected_year)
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
    for location in app_tables.locations.search(status='Active'):
      assets = []
      for asset in app_tables.assets.search(location=location):
        cost = asset['original_cost']
        if cost is not None and cost >= minimum_cost and not retired_or_disposed(asset):
          assets.append((asset['asset_name'] or 'Unnamed asset', cost))
      if assets:
        found = True
        lines.extend(('', f"{location['location_name']} · {len(assets)} assets"))
        for name, cost in assets:
          lines.append(f'  • {name} · ${cost:,.2f}')

    if not found:
      lines.extend(('', 'No current assets at active locations meet the purchase-cost minimum.'))
    self.report_panel.add_component(Label(text='\n'.join(lines), align='left', role='inventory-report'))

  @handle("btn_back", "click")
  def btn_back_click(self, **event_args):
    """This method is called when btn_back is clicked"""
    get_open_form().show_assets()

  @handle("btn_data_quality", "click")
  def btn_data_quality_click(self, **event_args):
    """Show missing data for assets still in scope for follow-up."""
    self.report_panel.clear()

    complete = 0
    incomplete = []
    for asset in app_tables.assets.search():
      if not needs_data_quality_review(asset):
        continue
      missing = missing_quality_fields(asset)
      if missing:
        incomplete.append((asset, missing))
      else:
        complete += 1

    self.report_panel.add_component(Label(text='Data Quality Report', role='inventory-section'))
    self.report_panel.add_component(Label(
      text=f'{complete} complete · {len(incomplete)} need information', bold=True
    ))
    fields = ', '.join(label.lower() for label, _ in DATA_QUALITY_FIELDS)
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

    incomplete.sort(key=lambda entry: (location_name(entry[0]), entry[0]['asset_name'] or ''))
    results = ColumnPanel()
    self.report_panel.add_component(results)
    more = Button(text='Show more assets', role='inventory-secondary')
    self.report_panel.add_component(more)

    def show_next(**event_args):
      start = len(results.get_components())
      for asset, missing in incomplete[start:start + 25]:
        card = ColumnPanel(role='inventory-card')
        link = Link(text=f"{asset['asset_name'] or 'Unnamed asset'} · {location_name(asset)}", tag=asset)
        link.set_event_handler('click', self.edit_asset_from_report)
        card.add_component(link)
        card.add_component(Label(text='Missing: ' + ', '.join(missing), role='inventory-meta'))
        results.add_component(card)
      more.visible = len(results.get_components()) < len(incomplete)

    more.set_event_handler('click', show_next)
    show_next()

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

  def edit_asset_from_report(self, sender, **event_args):
    """Open edit form for the clicked asset"""
    asset = sender.tag
    from ..AssetDetailForm import AssetDetailForm
    get_open_form().show_screen(AssetDetailForm, item=asset)