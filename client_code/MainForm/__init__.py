from ._anvil_designer import MainFormTemplate
from anvil import *
import anvil.users
import anvil.server
from ..staff_enrollment_ui import enrollment_button
import time


class MainForm(MainFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.upload_task_id = None
    self.user = anvil.users.get_user() or anvil.users.login_with_form()
    access_button = enrollment_button(self.user)
    if access_button is not None:
      self.add_component(access_button)
    self.workspace.visible = bool(self.user)
    self.btn_sign_in.visible = not self.user
    if self.user:
      self.show_assets()

  def show_screen(self, screen, **properties):
    self.content_panel.clear()
    self.content_panel.add_component(screen(**properties))

  def show_assets(self, focus_search=False):
    from .AssetListForm import AssetListForm
    self.show_screen(AssetListForm, focus_search=focus_search)

  @handle('btn_view_all', 'click')
  def btn_view_all_click(self, **event_args):
    self.show_assets()

  @handle('btn_add_new', 'click')
  def btn_add_new_click(self, **event_args):
    from .AssetDetailForm import AssetDetailForm
    self.show_screen(AssetDetailForm)

  @handle('btn_search', 'click')
  def btn_search_click(self, **event_args):
    self.show_assets(focus_search=True)

  @handle('btn_reports', 'click')
  def btn_reports_click(self, **event_args):
    from .ReportsForm import ReportsForm
    self.show_screen(ReportsForm)

  @handle('btn_locations', 'click')
  def btn_locations_click(self, **event_args):
    from .ManageLocationsForm import ManageLocationsForm
    self.show_screen(ManageLocationsForm)

  @handle('btn_categories', 'click')
  def btn_categories_click(self, **event_args):
    from .ManageCategoriesForm import ManageCategoriesForm
    self.show_screen(ManageCategoriesForm)

  @handle('btn_sign_in', 'click')
  def sign_in_click(self, **event_args):
    open_form('MainForm')

  @handle('btn_sign_out', 'click')
  def sign_out_click(self, **event_args):
    self.content_panel.clear()
    self.workspace.visible = False
    anvil.users.logout()
    self.user = None
    open_form('MainForm')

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