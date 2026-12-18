import frappe
from frappe.tests import IntegrationTestCase
from frappe.www.printview import get_rendered_raw_commands

from groundwork.receipts import (
	pos_receipt_blocks,
	render_pos_receipt_html,
)


def _sample_invoice(doctype: str = "Sales Invoice", is_pos: int = 1, item_name: str | None = None):
	return frappe._dict(
		{
			"doctype": doctype,
			"name": "ACC-SINV-TEST-0001",
			"company": frappe.db.get_single_value("Global Defaults", "default_company") or "Test Company",
			"currency": "NPR",
			"is_pos": is_pos,
			"is_return": 0,
			"posting_date": "2026-12-06",
			"posting_time": "14:25:00",
			"customer": "Walk-In Customer",
			"customer_name": "Walk-In <script>alert(1)</script> Customer\x1b@",
			"total": 200.0,
			"net_total": 200.0,
			"discount_amount": 0.0,
			"total_taxes_and_charges": 0.0,
			"grand_total": 200.0,
			"rounded_total": 200.0,
			"paid_amount": 200.0,
			"change_amount": 0.0,
			"items": [
				frappe._dict(
					{
						"item_code": "ITEM-1",
						"item_name": item_name
						or "Long Replacement HDMI Flex Cable Adapter With Extra Length For Testing Wrapping",
						"qty": 2,
						"rate": 100.0,
						"amount": 200.0,
					}
				)
			],
			"payments": [
				frappe._dict({"mode_of_payment": "Fonepay", "amount": 120.0, "reference_no": "PTX-TEST-1"}),
				frappe._dict({"mode_of_payment": "Cash", "amount": 80.0, "reference_no": ""}),
			],
		}
	)


def _block_text(blocks: list[dict]) -> str:
	return "\n".join(
		" ".join(str(block.get(key) or "") for key in ("text", "left", "right", "value")) for block in blocks
	)


def _printer_integration_installed() -> bool:
	return "printer_integration" in frappe.get_installed_apps()


class TestPosReceipts(IntegrationTestCase):
	def test_80mm_print_formats_exist(self):
		expected = {
			"POS Receipt 80mm": ("POS Invoice", 0, "Receipt 80 mm"),
			"Sales Receipt 80mm": ("Sales Invoice", 0, "Receipt 80 mm"),
		}
		raw = {
			"POS Receipt 80mm ESC POS": ("POS Invoice", 1, "Receipt 80 mm"),
			"Sales Receipt 80mm ESC POS": ("Sales Invoice", 1, "Receipt 80 mm"),
		}
		if _printer_integration_installed():
			expected.update(raw)
		else:
			for name in raw:
				self.assertFalse(frappe.db.exists("Print Format", name), name)
		for name, (doc_type, raw_printing, paper_size) in expected.items():
			pf = frappe.get_doc("Print Format", name)
			self.assertEqual(pf.doc_type, doc_type, name)
			self.assertEqual(pf.raw_printing, raw_printing, name)
			self.assertEqual(pf.paper_size, paper_size, name)
			self.assertEqual(pf.disabled, 0, name)
		css = frappe.db.get_value("Print Format", "Sales Receipt 80mm", "css")
		self.assertIn("width: 80mm; max-width: 80mm;", css)

	def test_html_receipt_escapes_xss_and_renders_split_payments(self):
		inv = _sample_invoice(item_name='<img src=x onerror="alert(2)">HDMI Cable')
		html = render_pos_receipt_html(inv)
		self.assertIn("pos-receipt-80", html)
		self.assertIn('data-barcode-value="ACC-SINV-TEST-0001"', html)
		self.assertNotIn("<script>alert(1)</script>", html)
		self.assertNotIn('<img src=x onerror="alert(2)">', html)
		self.assertIn("&lt;script&gt;", html)
		self.assertIn("Fonepay", html)
		self.assertIn("PTX-TEST-1", html)
		self.assertIn("Cash", html)

	def test_receipt_blocks_list_payments_and_barcode(self):
		blocks = pos_receipt_blocks(_sample_invoice())
		self.assertIn({"type": "barcode", "value": "ACC-SINV-TEST-0001"}, blocks)
		text = _block_text(blocks)
		self.assertIn("Fonepay (PTX-TEST-1) NPR 120.00", text)
		self.assertIn("Grand Total NPR 200.00", text)
		self.assertIn("Cash", text)

	def test_get_rendered_raw_commands_endpoint_renders_for_sales_and_pos_raw_formats(self):
		if not _printer_integration_installed():
			self.skipTest("Printer Integration is not installed")
		comp = (
			frappe.db.get_single_value("Global Defaults", "default_company")
			or frappe.get_all("Company", pluck="name", limit=1)[0]
		)
		wh = frappe.get_all("Warehouse", filters={"company": comp, "is_group": 0}, pluck="name", limit=1)[0]
		cust = frappe.get_all("Customer", pluck="name", limit=1)[0]
		item = frappe.get_all("Item", filters={"disabled": 0, "is_sales_item": 1}, pluck="name", limit=1)[0]
		doc = frappe.get_doc(
			{
				"doctype": "Sales Invoice",
				"company": comp,
				"customer": cust,
				"is_pos": 0,
				"items": [{"item_code": item, "qty": 1, "rate": 150, "warehouse": wh}],
			}
		)
		doc.name = "SINV-MOCK-0001"
		doc_dict = doc.as_dict()
		for fmt in ("Sales Receipt 80mm ESC POS", "POS Receipt 80mm ESC POS"):
			res = get_rendered_raw_commands(doc=doc_dict, print_format=fmt)
			self.assertTrue(res["raw_commands"].startswith("\x1b@"), fmt)
			self.assertIn("SINV-MOCK-0001", res["raw_commands"], fmt)

	def test_partial_payment_prints_balance_due_in_html_and_raw_blocks(self):
		partial = _sample_invoice()
		partial.paid_amount = 80.0
		partial.outstanding_amount = 120.0
		partial.payments = [frappe._dict({"mode_of_payment": "Cash", "amount": 80.0, "reference_no": ""})]

		text = _block_text(pos_receipt_blocks(partial))
		self.assertIn("Paid NPR 80.00", text)
		self.assertIn("Balance Due NPR 120.00", text)

		html = render_pos_receipt_html(partial)
		self.assertIn("Balance Due", html)
		self.assertIn("120.00", html)

		# Fully paid invoice should not print Balance Due.
		full = _sample_invoice()
		self.assertNotIn("Balance Due", _block_text(pos_receipt_blocks(full)))
		self.assertNotIn("Balance Due", render_pos_receipt_html(full))

	def test_discount_is_taken_off_once_and_included_tax_is_not_added(self):
		# 200 of items, 20 off, 13% VAT on the rest: 180 + 23.40 = 203.40.
		taxed = _sample_invoice()
		taxed.update(
			{
				"net_total": 180.0,
				"discount_amount": 20.0,
				"total_taxes_and_charges": 23.4,
				"grand_total": 203.4,
				"rounded_total": 203.4,
				"taxes": [frappe._dict({"tax_amount": 23.4, "included_in_print_rate": 0})],
			}
		)
		for text in (_block_text(pos_receipt_blocks(taxed)), render_pos_receipt_html(taxed)):
			for expected in (" 200.00", "20.00", " 23.40", " 203.40"):
				self.assertIn(expected, text)
			self.assertNotIn("180.00", text)

		# VAT included in the price is already in the subtotal: no Tax line.
		inclusive = _sample_invoice()
		inclusive.update(
			{
				"net_total": 176.99,
				"total_taxes_and_charges": 23.01,
				"taxes": [frappe._dict({"tax_amount": 23.01, "included_in_print_rate": 1})],
			}
		)
		text = _block_text(pos_receipt_blocks(inclusive))
		self.assertIn("Subtotal NPR 200.00", text)
		self.assertNotIn("Tax", text)
		self.assertNotIn("23.01", render_pos_receipt_html(inclusive))

	def test_raw_receipt_uses_the_currency_symbol_when_the_printer_can_print_it(self):
		symbol = frappe.db.get_value("Currency", "NPR", "symbol")
		self.addCleanup(frappe.db.set_value, "Currency", "NPR", "symbol", symbol)

		frappe.db.set_value("Currency", "NPR", "symbol", "Rs.")
		frappe.clear_cache()
		text = _block_text(pos_receipt_blocks(_sample_invoice()))
		self.assertIn("Grand Total Rs. 200.00", text)
		self.assertNotIn("NPR", text)

		# A symbol outside single-byte text would print as junk: the currency code is used.
		frappe.db.set_value("Currency", "NPR", "symbol", "\u20a8")
		frappe.clear_cache()
		text = _block_text(pos_receipt_blocks(_sample_invoice()))
		self.assertIn("Grand Total NPR 200.00", text)
		self.assertNotIn("\u20a8", text)
