app_name = "groundwork"
app_title = "Groundwork"
app_publisher = "alphaseneca"
app_description = "HR master data (Employee Grades and Designations) for ERPNext"
app_email = "87013161+alphaseneca@users.noreply.github.com"
app_license = "gpl-3.0"

# Frappe installs these first and refuses to uninstall them while this app is installed.
required_apps = ["erpnext"]




before_tests = "groundwork.tests.utils.before_tests"
