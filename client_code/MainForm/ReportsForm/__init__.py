from ._anvil_designer import ReportsFormTemplate
from anvil import *
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables

def location_name(asset):
  return asset['location']['location_name'] if asset['location'] else 'No location'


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
    location_totals = {}
    category_totals = {}

    for asset in assets:
      cost = asset['current_replacement_cost'] or 0
      total_cost += cost

      # By location
      loc_name = location_name(asset)
      location_totals[loc_name] = location_totals.get(loc_name, 0) + cost

      # By category
      cat_name = (asset['category']['category_name'] if asset['category'] else 'No category')
      category_totals[cat_name] = category_totals.get(cat_name, 0) + cost

    # Display report
    report_text = f"INSURANCE SUMMARY REPORT\n\n"
    report_text += f"Total Replacement Value: ${total_cost:,.2f}\n\n"
    report_text += f"BY LOCATION:\n"
    for loc, cost in sorted(location_totals.items(), key=lambda x: x[1], reverse=True):
      report_text += f"  {loc}: ${cost:,.2f}\n"

    report_text += f"\nBY CATEGORY:\n"
    for cat, cost in sorted(category_totals.items(), key=lambda x: x[1], reverse=True):
      report_text += f"  {cat}: ${cost:,.2f}\n"

    lbl_report = Label(text=report_text, align="left")
    self.report_panel.add_component(lbl_report)

  @handle("btn_budget_forecast", "click")
  def btn_budget_forecast_click(self, **event_args):
    """Assets due for replacement in next 1-3 years"""
    self.report_panel.clear()

    from datetime import datetime
    current_year = datetime.now().year

    assets = app_tables.assets.search()

    year1 = []
    year2 = []
    year3 = []

    for asset in assets:
      target_year = asset['target_replacement_year']
      if target_year:
        if target_year == current_year + 1:
          year1.append(asset)
        elif target_year == current_year + 2:
          year2.append(asset)
        elif target_year == current_year + 3:
          year3.append(asset)

    # Calculate costs
    year1_cost = sum([a['current_replacement_cost'] or 0 for a in year1])
    year2_cost = sum([a['current_replacement_cost'] or 0 for a in year2])
    year3_cost = sum([a['current_replacement_cost'] or 0 for a in year3])

    report_text = f"BUDGET FORECAST REPORT\n\n"
    report_text += f"{current_year + 1}: {len(year1)} assets, ${year1_cost:,.2f}\n"
    report_text += f"{current_year + 2}: {len(year2)} assets, ${year2_cost:,.2f}\n"
    report_text += f"{current_year + 3}: {len(year3)} assets, ${year3_cost:,.2f}\n"
    report_text += f"\nTotal 3-Year Budget: ${year1_cost + year2_cost + year3_cost:,.2f}\n"

    lbl_report = Label(text=report_text, align="left")
    self.report_panel.add_component(lbl_report)

  @handle("btn_aging_report", "click")
  def btn_aging_report_click(self, **event_args):
    """Show asset age and remaining lifespan"""
    self.report_panel.clear()

    from datetime import datetime
    current_year = datetime.now().year

    assets = app_tables.assets.search()

    aging_assets = []
    for asset in assets:
      if asset['purchase_date']:
        purchase_year = asset['purchase_date'].year
        age = current_year - purchase_year
        lifespan = asset['expected_lifespan_years'] or (asset['category']['typical_lifespan_years'] if asset['category'] else None)

        if lifespan:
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
    report_text += "Assets nearing end of life:\n\n"

    for a in aging_assets[:20]:  # Top 20
      report_text += f"{a['name']} ({a['location']})\n"
      report_text += f"  Age: {a['age']} years, Remaining: {a['remaining']} years\n\n"

    lbl_report = Label(text=report_text, align="left")
    self.report_panel.add_component(lbl_report)

  @handle("btn_location_inventory", "click")
  def btn_location_inventory_click(self, **event_args):
    """Complete asset list by location"""
    self.report_panel.clear()

    locations = app_tables.locations.search(status="Active")

    report_text = "LOCATION INVENTORY REPORT\n\n"

    for location in locations:
      assets = app_tables.assets.search(location=location)
      asset_count = len(list(assets))

      report_text += f"\n{location['location_name']}: {asset_count} assets\n"

      for asset in assets:
        report_text += f"  • {asset['asset_name']}\n"

    lbl_report = Label(text=report_text, align="left")
    self.report_panel.add_component(lbl_report)

  @handle("btn_back", "click")
  def btn_back_click(self, **event_args):
    """This method is called when btn_back is clicked"""
    get_open_form().show_assets()

  @handle("btn_data_quality", "click")
  def btn_data_quality_click(self, **event_args):
    """Show assets with missing data"""
    self.report_panel.clear()

    assets = app_tables.assets.search()

    missing_cost = []
    missing_purchase_date = []
    missing_replacement_year = []
    missing_make = []

    for asset in assets:
      if not asset['current_replacement_cost']:
        missing_cost.append(asset)
      if not asset['purchase_date']:
        missing_purchase_date.append(asset)
      if not asset['target_replacement_year']:
        missing_replacement_year.append(asset)
      if not asset['make_brand']:
        missing_make.append(asset)

    # Header
    title = Label(text="DATA QUALITY REPORT", font_size=20, bold=True)
    self.report_panel.add_component(title)

    # Missing Cost section
    if missing_cost:
      section_label = Label(text=f"\nMissing Replacement Cost ({len(missing_cost)} assets):", bold=True)
      self.report_panel.add_component(section_label)

      for asset in missing_cost[:20]:  # Show first 20
        link = Link(text=f"• {asset['asset_name']} at {location_name(asset)}",
                    tag=asset)
        link.set_event_handler('click', self.edit_asset_from_report)
        self.report_panel.add_component(link)

    # Missing Purchase Date section
    if missing_purchase_date:
      section_label = Label(text=f"\nMissing Purchase Date ({len(missing_purchase_date)} assets):", bold=True)
      self.report_panel.add_component(section_label)

      for asset in missing_purchase_date[:20]:
        link = Link(text=f"• {asset['asset_name']} at {location_name(asset)}",
                    tag=asset)
        link.set_event_handler('click', self.edit_asset_from_report)
        self.report_panel.add_component(link)

    # Missing Replacement Year section
    if missing_replacement_year:
      section_label = Label(text=f"\nMissing Replacement Year ({len(missing_replacement_year)} assets):", bold=True)
      self.report_panel.add_component(section_label)

      for asset in missing_replacement_year[:20]:
        link = Link(text=f"• {asset['asset_name']} at {location_name(asset)}",
                    tag=asset)
        link.set_event_handler('click', self.edit_asset_from_report)
        self.report_panel.add_component(link)

    # Missing Make/Brand section
    if missing_make:
      section_label = Label(text=f"\nMissing Make/Brand ({len(missing_make)} assets):", bold=True)
      self.report_panel.add_component(section_label)

      for asset in missing_make[:20]:
        link = Link(text=f"• {asset['asset_name']} at {location_name(asset)}",
                    tag=asset)
        link.set_event_handler('click', self.edit_asset_from_report)
        self.report_panel.add_component(link)

  def edit_asset_from_report(self, sender, **event_args):
    """Open edit form for the clicked asset"""
    asset = sender.tag
    from ..AssetDetailForm import AssetDetailForm
    get_open_form().show_screen(AssetDetailForm, item=asset)