from ._anvil_designer import MainFormTemplate
from anvil import *
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server
import time

class MainForm(MainFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)

    # ════════════════════════════════════════════════════════════
    # FORCE LOGIN CHECK - ADD THIS SECTION
    # ════════════════════════════════════════════════════════════
    user = anvil.users.get_user()

    if not user:
      # Show login dialog
      anvil.users.login_with_form()
      user = anvil.users.get_user()

      # If they cancelled login, show error and stop
      if not user:
        alert("You must log in to access Asset Inventory")
        return

    # User is logged in - show welcome message (optional)
    print(f"User logged in: {user['email']}")
    # ════════════════════════════════════════════════════════════
    # END LOGIN CHECK
    # ════════════════════════════════════════════════════════════

    self.upload_task_id = None

  @handle("btn_view_all", "click")
  def btn_view_all_click(self, **event_args):
    """This method is called when btn_view_all is clicked"""
    from AssetListForm import AssetListForm
    self.content_panel.clear()
    self.content_panel.add_component(AssetListForm())

  @handle("btn_add_new", "click")
  def btn_add_new_click(self, **event_args):
    """This method is called when btn_add_new is clicked"""
    from AssetDetailForm import AssetDetailForm
    self.content_panel.clear()
    self.content_panel.add_component(AssetDetailForm(item=None))

  @handle("btn_search", "click")
  def btn_search_click(self, **event_args):
    """This method is called when btn_search is clicked"""
    from SearchForm import SearchForm
    self.content_panel.clear()
    self.content_panel.add_component(SearchForm())

  @handle("btn_reports", "click")
  def btn_reports_click(self, **event_args):
    """This method is called when btn_reports is clicked"""
    from ReportsForm import ReportsForm
    self.content_panel.clear()
    self.content_panel.add_component(ReportsForm())

  @handle("btn_locations", "click")
  def btn_locations_click(self, **event_args):
    """This method is called when btn_locations is clicked"""
    from ManageLocationsForm import ManageLocationsForm
    self.content_panel.clear()
    self.content_panel.add_component(ManageLocationsForm())

  @handle("btn_categories", "click")
  def btn_categories_click(self, **event_args):
    """This method is called when btn_categories is clicked"""
    from ManageCategoriesForm import ManageCategoriesForm
    self.content_panel.clear()
    self.content_panel.add_component(ManageCategoriesForm())

  @handle("btn_upload_data", "click")
  def btn_upload_data_click(self, **event_args):
    """This method is called when btn_upload_data is clicked"""
    choice = alert(
      content="What would you like to upload?",
      buttons=[
        ("Locations (26 records)", "locations"),
        ("Categories (36+ records)", "categories"),
        ("Assets from Excel", "assets"),
        ("ALL (Locations + Categories + Assets)", "all"),
        ("Cancel", "cancel")
      ],
      title="Upload Initial Data"
    )

    if choice == "cancel" or not choice:
      return

    try:
      if choice == "locations" or choice == "all":
        alert("Uploading locations...", title="Working")
        result = anvil.server.call('upload_locations')
        alert(result, title="Success")

      if choice == "categories" or choice == "all":
        alert("Uploading categories...", title="Working")
        result = anvil.server.call('upload_categories')
        alert(result, title="Success")

      if choice == "assets" or choice == "all":
        alert("Please select your Excel file. This will run as a background task.", title="Upload Assets")
        self.file_excel_upload.visible = True
        self.file_excel_upload.clear()

    except Exception as e:
      alert(f"Error during upload: {str(e)}", title="Error")

  @handle("file_excel_upload", "change")
  def file_excel_upload_change(self, file, **event_args):
    """This method is called when a new file is loaded into this FileLoader"""
    if not file:
      return

    try:
      self.file_excel_upload.visible = False
      alert("Starting background upload task...", title="Working")

      self.upload_task_id = anvil.server.call('start_asset_upload', file)

      self.monitor_upload_task()

    except Exception as e:
      alert(f"Error starting upload: {str(e)}", title="Error")
      self.file_excel_upload.visible = False

  def monitor_upload_task(self):
    """Monitor the background task and show progress"""
    if not self.upload_task_id:
      return

    max_checks = 120
    check_count = 0

    while check_count < max_checks:
      try:
        status = anvil.server.call('check_upload_status', self.upload_task_id)

        if status['done']:
          alert(status['result'], title="Upload Complete", large=True)
          self.upload_task_id = None
          return

        if status['status']:
          print(f"Status: {status['status']}")

        time.sleep(1)
        check_count += 1

      except Exception as e:
        alert(f"Error checking status: {str(e)}", title="Error")
        self.upload_task_id = None
        return

    alert("Upload is still running. Refresh the page in a minute to see results.", title="Upload Upload Running")
    self.upload_task_id = None