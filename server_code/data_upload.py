import anvil.users
import anvil.tables as tables
from anvil.tables import app_tables
import anvil.server


PINE_TREE_LOCATION = "Umatilla -Pine Tree"


def require_setup_admin():
  user = anvil.users.get_user()
  if not user or (user['role'] or '').strip().lower() != 'admin':
    raise ValueError('Only administrators can run initial inventory setup.')


def require_empty(table, name):
  if next(iter(table.search()), None) is not None:
    raise ValueError(f'Initial setup requires an empty {name} table. Existing records were preserved.')


@anvil.server.callable
@tables.in_transaction
def upload_locations():
  require_setup_admin()
  require_empty(app_tables.locations, 'locations')

  locations_data = [
    {"location_name": "Boardman - NELC", "location_code": "NELC", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": "Cathy Wamsley Early Learning Center", "location_code": "CWELC", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": "Hermiston - Airport Way", "location_code": "Airport Way", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": "Hermiston - CDC", "location_code": "HCDC", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": "Hermiston - HCSR", "location_code": "HCSR", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": "Hermiston - Victory Square", "location_code": "Victory Square", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": "Irrigon", "location_code": "Irrigon", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": "Milton-Freewater", "location_code": "MF", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": PINE_TREE_LOCATION, "location_code": "Pine Tree", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": "Pendleton - PEHS", "location_code": "PEHS", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": "Umatilla Main", "location_code": "Umatilla Main", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": "Umatilla Mod", "location_code": "Umatilla Mod", "location_type": "Childcare Center", "status": "Active"},
    {"location_name": "Main Office", "location_code": "Main Office", "location_type": "Administrative Office", "status": "Active"},
    {"location_name": "Annex", "location_code": "Annex", "location_type": "Administrative Office", "status": "Active"},
    {"location_name": "AOC/Bus Barn", "location_code": "AOC", "location_type": "Support Facility", "status": "Active"},
    {"location_name": "La Grande - Union County CCR&R", "location_code": "LaGrande", "location_type": "Administrative Office", "status": "Active"},
    {"location_name": "Hermiston - DCEL", "location_code": "DCEL", "location_type": "Administrative Office", "status": "Active"},
    {"location_name": "Enterprise", "location_code": "Enterprise", "location_type": "Childcare Center", "status": "Closed"},
    {"location_name": "John Day", "location_code": "John Day", "location_type": "Childcare Center", "status": "Closed"},
    {"location_name": "Highland", "location_code": "Highland", "location_type": "Childcare Center", "status": "Closed"},
    {"location_name": "Hawthorne", "location_code": "Hawthorne", "location_type": "Childcare Center", "status": "Closed"},
    {"location_name": "Punkin Center", "location_code": "Punkin Center", "location_type": "Childcare Center", "status": "Closed"},
    {"location_name": "Rocky Heights", "location_code": "Rocky Heights", "location_type": "Childcare Center", "status": "Closed"},
    {"location_name": "Stanfield - Patriot Heights", "location_code": "PH", "location_type": "Childcare Center", "status": "Closed"},
    {"location_name": "Wallowa", "location_code": "Wallowa", "location_type": "Childcare Center", "status": "Closed"},
    {"location_name": "Storage @ AOC Barn", "location_code": "Storage", "location_type": "Storage", "status": "Active"},
  ]

  count = 0
  for loc in locations_data:
    app_tables.locations.add_row(**loc)
    count += 1

  return f"Successfully uploaded {count} locations"

@anvil.server.callable
@tables.in_transaction
def upload_categories():
  require_setup_admin()
  require_empty(app_tables.asset_categories, 'categories')

  categories_data = [
    {"category_name": "Air Conditioners", "category_type": "HVAC", "requires_serial_number": True, "typical_lifespan_years": 15},
    {"category_name": "Heat Pumps", "category_type": "HVAC", "requires_serial_number": True, "typical_lifespan_years": 15},
    {"category_name": "Air Filters", "category_type": "HVAC", "requires_serial_number": False, "typical_lifespan_years": None},
    {"category_name": "Refrigerators", "category_type": "Kitchen Appliances", "requires_serial_number": True, "typical_lifespan_years": 12},
    {"category_name": "Freezers", "category_type": "Kitchen Appliances", "requires_serial_number": True, "typical_lifespan_years": 12},
    {"category_name": "Ranges", "category_type": "Kitchen Appliances", "requires_serial_number": True, "typical_lifespan_years": 15},
    {"category_name": "Dishwashers", "category_type": "Kitchen Appliances", "requires_serial_number": True, "typical_lifespan_years": 10},
    {"category_name": "Washers", "category_type": "Laundry Appliances", "requires_serial_number": True, "typical_lifespan_years": 10},
    {"category_name": "Dryers", "category_type": "Laundry Appliances", "requires_serial_number": True, "typical_lifespan_years": 10},
    {"category_name": "Hot Water Heaters", "category_type": "Water Systems", "requires_serial_number": True, "typical_lifespan_years": 10},
    {"category_name": "Carpet and Tile", "category_type": "Facility Improvements", "requires_serial_number": False, "typical_lifespan_years": 10},
    {"category_name": "Roofing", "category_type": "Facility Improvements", "requires_serial_number": False, "typical_lifespan_years": 20},
    {"category_name": "Parking Lots", "category_type": "Facility Improvements", "requires_serial_number": False, "typical_lifespan_years": 15},
    {"category_name": "Indoor/Outdoor Lighting", "category_type": "Facility Improvements", "requires_serial_number": False, "typical_lifespan_years": 10},
    {"category_name": "Plumbing Fixtures", "category_type": "Facility Improvements", "requires_serial_number": False, "typical_lifespan_years": 15},
    {"category_name": "Paint", "category_type": "Facility Improvements", "requires_serial_number": False, "typical_lifespan_years": 5},
    {"category_name": "Sanitizers", "category_type": "Sanitation", "requires_serial_number": False, "typical_lifespan_years": 3},
    {"category_name": "Hand Tool Sets", "category_type": "Tools", "requires_serial_number": False, "typical_lifespan_years": 10},
    {"category_name": "Individual Hand Tools", "category_type": "Tools", "requires_serial_number": False, "typical_lifespan_years": 10},
    {"category_name": "Drills", "category_type": "Power Tools", "requires_serial_number": True, "typical_lifespan_years": 7},
    {"category_name": "Saws", "category_type": "Power Tools", "requires_serial_number": True, "typical_lifespan_years": 7},
    {"category_name": "Sanders", "category_type": "Power Tools", "requires_serial_number": True, "typical_lifespan_years": 7},
    {"category_name": "Other Power Tools", "category_type": "Power Tools", "requires_serial_number": True, "typical_lifespan_years": 7},
    {"category_name": "Ladders", "category_type": "Access Equipment", "requires_serial_number": False, "typical_lifespan_years": 15},
    {"category_name": "Scaffolding", "category_type": "Access Equipment", "requires_serial_number": False, "typical_lifespan_years": 20},
    {"category_name": "Lawn Mowers", "category_type": "Grounds Equipment", "requires_serial_number": True, "typical_lifespan_years": 8},
    {"category_name": "Trimmers/Edgers", "category_type": "Grounds Equipment", "requires_serial_number": True, "typical_lifespan_years": 5},
    {"category_name": "Leaf Blowers", "category_type": "Grounds Equipment", "requires_serial_number": True, "typical_lifespan_years": 5},
    {"category_name": "Other Grounds Equipment", "category_type": "Grounds Equipment", "requires_serial_number": False, "typical_lifespan_years": 7},
    {"category_name": "Vacuums", "category_type": "Cleaning Equipment", "requires_serial_number": True, "typical_lifespan_years": 5},
    {"category_name": "Carpet Cleaners", "category_type": "Cleaning Equipment", "requires_serial_number": True, "typical_lifespan_years": 7},
    {"category_name": "Floor Machines", "category_type": "Cleaning Equipment", "requires_serial_number": True, "typical_lifespan_years": 10},
    {"category_name": "Pressure Washers", "category_type": "Cleaning Equipment", "requires_serial_number": True, "typical_lifespan_years": 7},
    {"category_name": "Fall Protection", "category_type": "Safety Equipment", "requires_serial_number": False, "typical_lifespan_years": 5},
    {"category_name": "PPE", "category_type": "Safety Equipment", "requires_serial_number": False, "typical_lifespan_years": 3},
    {"category_name": "Other Maintenance Equipment", "category_type": "Other", "requires_serial_number": False, "typical_lifespan_years": 10},
  ]

  count = 0
  for cat in categories_data:
    app_tables.asset_categories.add_row(**cat)
    count += 1

  return f"Successfully uploaded {count} categories"

@anvil.server.background_task
def upload_assets_background(excel_file):
  import openpyxl
  from datetime import datetime
  from io import BytesIO

  require_empty(app_tables.assets, 'assets')

  excel_bytes = excel_file.get_bytes()
  excel_stream = BytesIO(excel_bytes)
  wb = openpyxl.load_workbook(excel_stream)

  prepared_assets = []
  skipped_rows = 0

  location_cache = {}
  for loc in app_tables.locations.search():
    location_cache[loc['location_name']] = loc

  category_cache = {}
  for cat in app_tables.asset_categories.search():
    category_cache[cat['category_name']] = cat

  sheet_to_category = {
    "Air Conditioners": "Air Conditioners",
    "Heat Pumps": "Heat Pumps",
    "Air Filters": "Air Filters",
    "Freezers": "Freezers",
    "Refrigerators": "Refrigerators",
    "Range": "Ranges",
    "Washer-Dryer": "Washers",
    "Hot Water Heaters": "Hot Water Heaters",
    "Carpet and Tile": "Carpet and Tile",
    "Roof": "Roofing",
    "Parking Lots": "Parking Lots",
    "IndoorOutdoor lighting": "Indoor/Outdoor Lighting",
    "Plumbing": "Plumbing Fixtures",
    "Paint": "Paint",
    "Sanitizers": "Sanitizers",
  }

  location_mapping = {
    "Boardman": "Boardman - NELC",
    "Boardman CDC": "Boardman - NELC",
    "Boardman EHS": "Boardman - NELC",
    "Boardman HS/EHS": "Boardman - NELC",
    "Boardman - A": "Boardman - NELC",
    "Boardman CP": "Boardman - NELC",
    "NELC": "Boardman - NELC",
    "Hermiston CDC": "Hermiston - CDC",
    "HCDC": "Hermiston - CDC",
    "Hermison CDC": "Hermiston - CDC",
    "HCSR": "Hermiston - HCSR",
    "HCSR - Bldg B": "Hermiston - HCSR",
    "HCSR - Little Pups": "Hermiston - HCSR",
    "Little PUPS": "Hermiston - HCSR",
    "Victory Square": "Hermiston - Victory Square",
    "Irrigon": "Irrigon",
    "Milton-Freewater": "Milton-Freewater",
    "MF": "Milton-Freewater",
    "MF - Key Blvd": "Milton-Freewater",
    "Pine Tree": PINE_TREE_LOCATION,
    "Pendleton - Pine Tree": PINE_TREE_LOCATION,
    "Pine Tree EHS": PINE_TREE_LOCATION,
    "Pine Tree HS": PINE_TREE_LOCATION,
    "Pine Tree-downstairs": PINE_TREE_LOCATION,
    "Pine Tree-upstairs": PINE_TREE_LOCATION,
    PINE_TREE_LOCATION: PINE_TREE_LOCATION,
    "Umatilla - Pine Tree": PINE_TREE_LOCATION,
    "PEHS": "Pendleton - PEHS",
    "Umatilla": "Umatilla Main",
    "Umatilla Main": "Umatilla Main",
    "Umatilla Mod": "Umatilla Mod",
    "Main Office": "Main Office",
    "Main Office Boardroom": "Main Office",
    "Boardroom": "Main Office",
    "*Boardroom": "Main Office",
    "WIC": "Main Office",
    "*WIC": "Main Office",
    "Middle (kitchen)": "Main Office",
    "Exec Dir Office": "Main Office",
    "*Exec Dir Office": "Main Office",
    "Annex": "Annex",
    "Bus Barn": "AOC/Bus Barn",
    "Bus Barn #11183177 from Pine Tree": "AOC/Bus Barn",
    "Bus Barn Storage from Hermiston CDC": "AOC/Bus Barn",
    "LaGrande": "La Grande - Union County CCR&R",
    "DCEL": "Hermiston - DCEL",
    "Foyer/CCR&R": "Hermiston - DCEL",
    "*Foyer/CCR&R": "Hermiston - DCEL",
    "Enterprise": "Enterprise",
    "John Day": "John Day",
    "Highland": "Highland",
    "Hawthorne": "Hawthorne",
    "Punkin Center": "Punkin Center",
    "Rocky Heights": "Rocky Heights",
    "Wallowa": "Wallowa",
    "Storage": "Storage @ AOC Barn",
    "Storage BB": "Storage @ AOC Barn",
  }

  for sheet_name in wb.sheetnames:
    if sheet_name not in sheet_to_category:
      continue

    ws = wb[sheet_name]
    category = category_cache.get(sheet_to_category[sheet_name])
    if not category:
      continue

    header_row = None
    for row_idx in range(1, 6):
      row_values = [cell.value for cell in ws[row_idx]]
      if 'Center' in row_values:
        header_row = row_idx
        break

    if not header_row:
      continue

    headers = [cell.value for cell in ws[header_row]]
    col_indices = {}
    for idx, header in enumerate(headers):
      if header:
        col_indices[header] = idx

    for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
      if not row or not row[0]:
        continue

      try:
        center_name = str(row[col_indices.get('Center', 0)]).strip()
        if center_name.startswith('*'):
          center_name = center_name.lstrip('*').strip()

        if center_name in ['Center', 'DOORS', 'RECEPTICLES', 'TOILETS', 'SUMP PUMPS', 'PIGEON REMOVAL', 'Gas & Carbon Monoxide Alarms', 'Alarm']:
          continue

        mapped_location = location_mapping.get(center_name)
        if not mapped_location:
          skipped_rows += 1
          continue

        location = location_cache.get(mapped_location)
        if not location and mapped_location == PINE_TREE_LOCATION:
          location = (location_cache.get("Umatilla - Pine Tree")
                      or location_cache.get("Pine Tree")
                      or location_cache.get("Pendleton - Pine Tree"))
        if not location:
          skipped_rows += 1
          continue

        make = row[col_indices.get('Make', 1)] if col_indices.get('Make') else None
        style = row[col_indices.get('Style', 2)] if col_indices.get('Style') else None
        date_val = row[col_indices.get('Date ', 4)] if col_indices.get('Date ') else None

        purchase_date = None
        if date_val:
          if isinstance(date_val, datetime):
            purchase_date = date_val.date()
          elif isinstance(date_val, str):
            try:
              parts = date_val.split('/')
              if len(parts) == 2:
                month, year = parts
                year = int(year)
                if year < 100:
                  year = 2000 + year if year < 50 else 1900 + year
                purchase_date = datetime(year, int(month), 1).date()
            except:
              pass

        purchased_from = row[col_indices.get('Purchased', 3)] if col_indices.get('Purchased') else None
        cost = row[col_indices.get('Cost', 5)] if col_indices.get('Cost') else None
        replace_year = row[col_indices.get('Replace', 6)] if col_indices.get('Replace') else None
        notes = row[col_indices.get('Notes on Maintenance', 7)] if col_indices.get('Notes on Maintenance') else None

        if cost:
          try:
            cost = float(cost)
          except:
            cost = None

        if replace_year:
          try:
            replace_year = int(replace_year)
          except:
            replace_year = None

        asset_name = f"{sheet_to_category[sheet_name]}"
        if make:
          asset_name += f" - {make}"
        if style:
          asset_name += f" {style}"

        prepared_assets.append(dict(
          asset_name=asset_name,
          category=category,
          location=location,
          make_brand=str(make) if make else None,
          model=str(style) if style else None,
          purchase_date=purchase_date,
          purchased_from=str(purchased_from) if purchased_from else None,
          original_cost=cost,
          current_replacement_cost=cost,
          target_replacement_year=replace_year,
          status="In Service",
          quantity=1,
          notes=str(notes) if notes else None
        ))

      except (IndexError, TypeError, ValueError):
        skipped_rows += 1

  if not prepared_assets:
    raise ValueError('No usable asset records were found. No records were imported.')
  save_initial_assets(prepared_assets)
  return f'Imported {len(prepared_assets)} assets. Skipped {skipped_rows} unmapped or invalid rows.'


@tables.in_transaction
def save_initial_assets(assets):
  require_empty(app_tables.assets, 'assets')
  for asset in assets:
    app_tables.assets.add_row(**asset)


@anvil.server.callable
def start_asset_upload(excel_file):
  require_setup_admin()
  require_empty(app_tables.assets, 'assets')
  task = anvil.server.launch_background_task('upload_assets_background', excel_file)
  return task.get_id()

@anvil.server.callable
def check_upload_status(task_id):
  require_setup_admin()
  task = anvil.server.get_background_task(task_id)
  return {
    'done': task.is_completed(),
    'status': 'Running...',
    'result': task.get_return_value() if task.is_completed() else None
  }