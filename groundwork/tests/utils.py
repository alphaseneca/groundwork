import frappe
from frappe.utils import now_datetime


def before_tests():
	"""A fresh site with ERPNext has no Company, Item Group or Gender until its setup wizard runs."""
	frappe.clear_cache()
	frappe.set_user("Administrator")
	if not frappe.get_list("Company"):
		_complete_setup()
	_make_receipt_records()
	frappe.db.commit()  # nosemgrep: frappe-manual-commit


def _make_receipt_records():
	"""The receipt tests print a real invoice, so they need a Customer and an Item."""
	if not frappe.db.exists("Customer", "_Test Receipt Customer"):
		frappe.get_doc(
			{"doctype": "Customer", "customer_name": "_Test Receipt Customer", "customer_type": "Individual"}
		).insert(ignore_permissions=True)
	if not frappe.db.exists("Item", "_Test Receipt Item"):
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "_Test Receipt Item",
				"item_group": frappe.get_all("Item Group", filters={"is_group": 0}, pluck="name", limit=1)[0],
				"stock_uom": "Nos",
				"is_stock_item": 0,
				"is_sales_item": 1,
			}
		).insert(ignore_permissions=True)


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
