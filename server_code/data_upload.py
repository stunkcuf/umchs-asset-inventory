import anvil.users
import anvil.tables as tables
from anvil.tables import app_tables
import anvil.server
from datetime import date, datetime
import re

from .asset_values import valid_number, valid_year
from .repair_review import repair_review_reasons


PINE_TREE_LOCATION = "Umatilla -Pine Tree"


def require_setup_admin():
  user = anvil.users.get_user()
  if not user or (user['role'] or '').strip().lower() != 'admin':
    raise ValueError('Only administrators can run initial inventory setup.')


def require_empty(table, name):
  if next(iter(table.search()), None) is not None:
    raise ValueError(f'Initial setup requires an empty {name} table. Existing records were preserved.')


LOCATION_SEEDS = [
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


@anvil.server.callable
@tables.in_transaction
def upload_locations():
  require_setup_admin()
  require_empty(app_tables.locations, 'locations')



  count = 0
  for loc in LOCATION_SEEDS:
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

def import_key(value):
  return ' '.join(str(value or '').strip().casefold().split())


def import_headers(cells):
  columns = {}
  for index, value in enumerate(cells):
    key = import_key(value)
    if key:
      if key in columns:
        raise ValueError(f'Duplicate column header: {value}')
      columns[key] = index
  return columns


def import_date(value):
  if value is None or not str(value).strip():
    return None
  if isinstance(value, datetime):
    parsed = value.date()
  elif isinstance(value, date):
    parsed = value
  else:
    text = str(value).strip()
    for pattern in ('%Y-%m-%d', '%m/%d/%Y', '%m/%d/%y', '%m/%Y', '%m/%y'):
      try:
        parsed = datetime.strptime(text, pattern).date()
        break
      except ValueError:
        continue
    else:
      raise ValueError(f'Invalid purchase date {value!r}')
  if parsed > date.today():
    raise ValueError(f'Purchase date is in the future: {value!r}')
  return parsed


def import_cost(value, label):
  if value is None or not str(value).strip():
    return None
  if isinstance(value, str):
    text = value.strip().removeprefix('$').strip()
    if not re.fullmatch(r'(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?', text):
      raise ValueError(f'Invalid {label}: {value!r}')
    number = float(text.replace(',', ''))
  else:
    number = value
  if not valid_number(number):
    raise ValueError(f'Invalid {label}: {value!r}')
  return number


@anvil.server.background_task
def upload_assets_background(excel_file):
  import openpyxl
  from io import BytesIO

  require_empty(app_tables.assets, 'assets')

  excel_bytes = excel_file.get_bytes()
  excel_stream = BytesIO(excel_bytes)
  wb = openpyxl.load_workbook(excel_stream)

  prepared_assets = []
  issues = []

  locations = list(app_tables.locations.search())
  seed_codes = {import_key(row['location_name']): import_key(row['location_code']) for row in LOCATION_SEEDS}

  def find_location(name):
    code = seed_codes.get(import_key(name))
    by_code = [row for row in locations if import_key(row['location_code']) == code] if code else []
    matches = by_code or [row for row in locations if import_key(row['location_name']) == import_key(name)]
    if len(matches) != 1:
      raise ValueError(f'Location could not be matched uniquely: {name!r}')
    return matches[0]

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
      issues.append(f'{sheet_name}: No matching category is configured.')
      continue

    header_row = None
    for row_idx in range(1, 6):
      row_values = [cell.value for cell in ws[row_idx]]
      if 'center' in {import_key(value) for value in row_values}:
        header_row = row_idx
        break
    if not header_row:
      issues.append(f'{sheet_name}: Center header not found.')
      continue

    try:
      col_indices = import_headers(cell.value for cell in ws[header_row])
    except ValueError as error:
      issues.append(f'{sheet_name}, row {header_row}: {error}')
      continue

    alias = {import_key(key): value for key, value in location_mapping.items()}
    section_headers = {'center', 'doors', 'recepticles', 'toilets', 'sump pumps',
                       'pigeon removal', 'gas & carbon monoxide alarms', 'alarm'}
    for source_row, row in enumerate(ws.iter_rows(min_row=header_row + 1, values_only=True), header_row + 1):
      if not any(value is not None and str(value).strip() for value in row):
        continue

      def field(*keys):
        for key in keys:
          index = col_indices.get(key)
          if index is not None:
            value = row[index]
            if value is not None and str(value).strip():
              return value
        return None

      try:
        center = str(field('center') or '').lstrip('*').strip()
        if import_key(center) in section_headers:
          continue
        location = find_location(alias.get(import_key(center), center))
        make, style = field('make', 'manufacturer'), field('style', 'model')
        purchased_from = field('purchased', 'supplier')
        notes = field('notes on maintenance', 'notes')
        purchase_date = import_date(field('purchase date', 'date'))
        original_cost = import_cost(field('original cost', 'purchase cost', 'cost'), 'purchase cost')
        replacement_cost = import_cost(field('replacement cost', 'current replacement cost'), 'replacement cost')
        replace_year = field('target replacement year', 'replace')
        if replace_year is not None:
          replace_year = float(replace_year)
          if not valid_year(replace_year):
            raise ValueError(f'Invalid target replacement year: {replace_year!r}')
          replace_year = int(replace_year)

        asset_name = ' '.join(str(value) for value in (sheet_to_category[sheet_name], make, style) if value)
        serial = field('serial number', 'serial')
        quantity = field('quantity')
        if quantity is not None:
          quantity = float(quantity)
          if not valid_number(quantity, whole=True):
            raise ValueError(f'Invalid quantity: {quantity!r}')
        record_type = import_key(field('record type'))
        if record_type and record_type != 'asset':
          raise ValueError('This row is a repair or needs classification. Log it against the existing asset.')
        values = dict(
          asset_name=asset_name, category=category, location=location,
          make_brand=str(make) if make else None, model=str(style) if style else None,
          purchase_date=purchase_date, purchased_from=str(purchased_from) if purchased_from else None,
          original_cost=original_cost, current_replacement_cost=replacement_cost,
          target_replacement_year=replace_year, status='In Service',
          serial_number=str(serial) if serial is not None else None,
          quantity=int(quantity) if quantity is not None else 1,
          notes=str(notes) if notes else None,
        )
        if not record_type and repair_review_reasons(values):
          raise ValueError("Possible repair. Verify the invoice or work order and set Record Type to Asset only for a whole asset.")
        prepared_assets.append(values)
      except (IndexError, TypeError, ValueError) as error:
        issues.append(f'{sheet_name}, row {source_row}: {error}')

  if issues:
    summary = '\n'.join(issues[:20])
    remaining = f'\n{len(issues) - 20} more issues.' if len(issues) > 20 else ''
    raise ValueError(f'No records were imported. Resolve these workbook issues first:\n{summary}{remaining}')
  if not prepared_assets:
    raise ValueError('No usable asset records were found. No records were imported.')
  save_initial_assets(prepared_assets)
  return f'Imported {len(prepared_assets)} assets.'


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