from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from groundwork.upstream.workspace_sidebar import remove_duplicate_items


class TestWorkspaceSidebar(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def test_duplicate_items_are_removed(self):
		if not frappe.db.table_exists("Workspace Sidebar Item"):
			self.skipTest("Workspace Sidebar is not available")

		sidebar = frappe.get_all("Workspace Sidebar", pluck="name", limit=1)
		parent = sidebar[0] if sidebar else "_Test Groundwork Sidebar"

		for _ in range(2):
			frappe.get_doc(
				{
					"doctype": "Workspace Sidebar Item",
					"parent": parent,
					"parenttype": "Workspace Sidebar",
					"parentfield": "items",
					"type": "Link",
					"label": "_Test Duplicate",
					"link_type": "DocType",
					"link_to": "ToDo",
				}
			).db_insert()

		remove_duplicate_items()

		count = frappe.db.count(
			"Workspace Sidebar Item", {"parent": parent, "label": "_Test Duplicate", "link_to": "ToDo"}
		)
		self.assertEqual(count, 1)

	def test_layout_items_and_distinct_links_preserved_with_resequenced_idx(self):
		if not frappe.db.table_exists("Workspace Sidebar Item"):
			self.skipTest("Workspace Sidebar is not available")

		parent = "_Test Groundwork Sidebar"
		frappe.db.delete("Workspace Sidebar Item", {"parent": parent})
		rows = [
			{"type": "Section Break", "label": "Group"},
			{"type": "Section Break", "label": "Group"},
			{"type": "Spacer", "label": ""},
			{"type": "Spacer", "label": ""},
			{"type": "Link", "label": "Item", "link_type": "DocType", "link_to": "ToDo", "child": 0},
			{"type": "Link", "label": "Item", "link_type": "DocType", "link_to": "ToDo", "child": 0},
			{"type": "Link", "label": "Item", "link_type": "DocType", "link_to": "ToDo", "child": 1},
			{"type": "Link", "label": "Item", "link_type": "Report", "link_to": "ToDo", "child": 0},
			{"type": "Link", "label": "Docs", "link_type": "URL", "url": "https://a.example", "child": 0},
			{"type": "Link", "label": "Docs", "link_type": "URL", "url": "https://b.example", "child": 0},
		]
		for idx, row in enumerate(rows, start=1):
			frappe.get_doc(
				{
					"doctype": "Workspace Sidebar Item",
					"parent": parent,
					"parenttype": "Workspace Sidebar",
					"parentfield": "items",
					"idx": idx,
					**row,
				}
			).db_insert()

		remove_duplicate_items()

		kept = frappe.get_all(
			"Workspace Sidebar Item",
			filters={"parent": parent},
			fields=["idx", "type", "label", "link_type", "url", "child"],
			order_by="idx asc",
		)
		self.assertEqual(len(kept), 9)
		self.assertEqual([r.idx for r in kept], list(range(1, 10)))


class TestHrMasters(IntegrationTestCase):
	def test_make_hr_masters_skips_missing_doctypes(self):
		from groundwork.hr_masters import make_hr_masters

		with patch("frappe.db.exists", return_value=False), patch("frappe.get_doc") as get_doc:
			make_hr_masters()
		get_doc.assert_not_called()

	def test_install_seeds_nothing(self):
		self.assertNotIn("groundwork.hr_masters.make_hr_masters", frappe.get_hooks("after_install"))

	def test_grades_and_designations_are_created_once(self):
		from groundwork.hr_masters import DESIGNATIONS, EMPLOYEE_GRADES, make_hr_masters

		if not frappe.db.exists("DocType", "Employee Grade"):
			self.skipTest("HRMS is not installed")
		make_hr_masters()
		frappe.db.set_value("Designation", "HR Officer", "description", "Edited by HR")
		make_hr_masters()
		for grade in EMPLOYEE_GRADES:
			self.assertTrue(frappe.db.exists("Employee Grade", grade))
		for designation in DESIGNATIONS:
			self.assertTrue(frappe.db.exists("Designation", designation))
		self.assertEqual(frappe.db.get_value("Designation", "HR Officer", "description"), "Edited by HR")


class TestItemBarcode(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def _enable_item_naming_series(self):
		if not frappe.db.exists("DocType", "Stock Settings"):
			self.skipTest("ERPNext is not installed")
		stock_settings = frappe.get_single("Stock Settings")
		stock_settings.item_naming_by = "Naming Series"
		stock_settings.save(ignore_permissions=True)

	def _item_group(self):
		return frappe.get_all("Item Group", filters={"is_group": 0}, pluck="name", limit=1)[0]

	def _make_item(self, **fields):
		return frappe.get_doc(
			{
				"doctype": "Item",
				"item_name": fields.pop("item_name", "_Test Groundwork Barcode Item"),
				"item_group": fields.pop("item_group", self._item_group()),
				"stock_uom": fields.pop("stock_uom", "Nos"),
				"is_stock_item": 0,
				**fields,
			}
		).insert(ignore_permissions=True)

	def test_native_item_naming_series_prefix_increment_and_barcode_sync(self):
		from erpnext.stock.utils import scan_barcode

		self._enable_item_naming_series()
		dns = frappe.get_single("Document Naming Settings")
		original_options = frappe.get_meta("Item").get_options("naming_series") or "STO-ITEM-.YYYY.-"

		def restore_series():
			dns.transaction_type = "Item"
			dns.naming_series_options = original_options
			dns.update_series()

		self.addCleanup(restore_series)
		dns.transaction_type = "Item"
		dns.naming_series_options = "GWT-.YY.-.####\nSTO-ITEM-.YYYY.-"
		dns.update_series()

		first = self._make_item(naming_series="GWT-.YY.-.####", standard_rate=250)
		second = self._make_item(naming_series="GWT-.YY.-.####", standard_rate=500)

		self.assertRegex(first.item_code, r"^GWT-\d{2}-\d{4}$")
		self.assertEqual(int(second.item_code.rsplit("-", 1)[1]), int(first.item_code.rsplit("-", 1)[1]) + 1)
		self.assertEqual([b.barcode for b in first.barcodes], [first.item_code])

		# Existing explicit barcodes must never be overwritten.
		custom = self._make_item(
			naming_series="GWT-.YY.-.####",
			barcodes=[{"barcode": "CUSTOM-EAN-9988"}],
		)
		self.assertEqual([b.barcode for b in custom.barcodes], ["CUSTOM-EAN-9988"])

		# Generated item_code resolves deterministically via ERPNext's barcode scanner API.
		scanned = scan_barcode(first.item_code)
		self.assertEqual(scanned.get("item_code"), first.name)
		self.assertEqual(scanned.get("barcode"), first.item_code)

	def test_item_code_used_as_another_items_barcode_is_not_added(self):
		from groundwork.item_barcodes import sync_item_barcode

		self._enable_item_naming_series()
		self._make_item(barcodes=[{"barcode": "_TEST-GW-SHARED-1"}])
		item = frappe.new_doc("Item")
		item.item_code = "_TEST-GW-SHARED-1"
		sync_item_barcode(item)
		# ERPNext's duplicate check has already run, so adding it would fail on the unique key.
		self.assertEqual(item.barcodes, [])
