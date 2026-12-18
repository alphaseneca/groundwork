import frappe
from frappe.utils import now_datetime


def before_tests():
	"""A fresh site with ERPNext has no Company, Item Group or Gender until its setup wizard runs."""
	frappe.clear_cache()
	frappe.set_user("Administrator")
	if not frappe.get_list("Company"):
		_complete_setup()
	frappe.db.commit()  # nosemgrep: frappe-manual-commit


def _complete_setup():
	from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

	year = now_datetime().year
	setup_complete(
		{
			"currency": "NPR",
			"full_name": "Test User",
			"company_name": "_Test Groundwork Company",
			"timezone": "Asia/Kathmandu",
			"company_abbr": "_TGC",
			"country": "Nepal",
			"fy_start_date": f"{year}-01-01",
			"fy_end_date": f"{year}-12-31",
			"language": "english",
			"email": "test@example.com",
			"password": "test",
			"chart_of_accounts": "Standard",
		}
	)
	frappe.db.commit()  # nosemgrep: frappe-manual-commit
