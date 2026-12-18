"""The 80 mm receipt of a POS or Sales Invoice: HTML for the browser, blocks for Printer Integration's
printer command format."""

import frappe
from frappe import _
from frappe.utils import escape_html, flt, fmt_money


def pos_receipt_blocks(doc) -> list[dict]:
	"""Receipt blocks for Printer Integration's `escpos_receipt`."""
	comp, phone = _company_header(getattr(doc, "company", None))
	curr = _currency(doc)
	title = _("Credit Note") if getattr(doc, "is_return", 0) else _("Sales Receipt")
	date_str = _format_field(doc, "posting_date")
	time_str = str(getattr(doc, "posting_time", "") or "")[:8]

	blocks = [
		{"type": "heading", "text": comp or title},
		{"type": "text", "text": phone, "align": "center"},
		{"type": "text", "text": title, "align": "center", "bold": True},
		{"type": "barcode", "value": doc.name},
		{"type": "rule"},
		{"type": "pair", "left": _("Receipt:"), "right": doc.name},
		{"type": "pair", "left": _("Date:"), "right": f"{date_str} {time_str}".strip()},
		{
			"type": "pair",
			"left": _("Customer:"),
			"right": getattr(doc, "customer_name", None) or doc.get("customer"),
		},
		{"type": "rule"},
		{"type": "pair", "left": _("Item (Qty x Rate)"), "right": _("Amount"), "bold": True},
		{"type": "rule"},
	]
	for item in _get_rows(doc, "items"):
		blocks.append({"type": "text", "text": item.item_name or item.item_code})
		qty_rate = f"  {flt(item.qty):g} x {fmt_money(item.rate)}"
		blocks.append({"type": "pair", "left": qty_rate, "right": fmt_money(item.amount)})
	blocks.append({"type": "rule"})

	blocks.append({"type": "pair", "left": _("Subtotal"), "right": _money(_subtotal(doc), curr)})
	if flt(getattr(doc, "discount_amount", 0)):
		blocks.append(
			{"type": "pair", "left": _("Discount"), "right": "-" + _money(doc.discount_amount, curr)}
		)
	if _printed_tax(doc):
		blocks.append({"type": "pair", "left": _("Tax"), "right": _money(_printed_tax(doc), curr)})
	grand = flt(getattr(doc, "rounded_total", 0)) or flt(getattr(doc, "grand_total", 0))
	blocks.append({"type": "pair", "left": _("Grand Total"), "right": _money(grand, curr), "bold": True})

	blocks.extend(_payment_blocks(doc, grand, curr))
	blocks += [
		{"type": "rule"},
		{"type": "text", "text": _("Thank you for your business!"), "align": "center"},
	]
	return blocks


def _subtotal(doc) -> float:
	# The items' total before the invoice discount, as ERPNext's POS Invoice print format
	# shows it; net_total already has the discount taken off.
	return flt(getattr(doc, "total", 0))


def _printed_tax(doc) -> float:
	# Taxes included in the item prices are already in the subtotal (ERPNext prints only the others).
	return sum(flt(row.tax_amount) for row in _get_rows(doc, "taxes") if not row.included_in_print_rate)


def _payment_blocks(doc, grand: float, curr: str) -> list[dict]:
	payments = [p for p in _get_rows(doc, "payments") if flt(p.amount)]
	due = _due_amount(doc, grand)
	if not payments and not due:
		return []
	blocks = [{"type": "rule"}]
	for p in payments:
		label = p.mode_of_payment or _("Payment")
		if getattr(p, "reference_no", None):
			label = f"{label} ({p.reference_no[:16]})"
		blocks.append({"type": "pair", "left": label, "right": _money(p.amount, curr)})
	blocks.append({"type": "pair", "left": _("Paid"), "right": _money(getattr(doc, "paid_amount", 0), curr)})
	if flt(getattr(doc, "change_amount", 0)):
		blocks.append({"type": "pair", "left": _("Change"), "right": _money(doc.change_amount, curr)})
	if due:
		blocks.append({"type": "pair", "left": _("Balance Due"), "right": _money(due, curr), "bold": True})
	return blocks


def _currency(doc) -> str:
	return getattr(doc, "currency", None) or frappe.db.get_default("currency") or ""


def _money(amount, currency: str) -> str:
	"""Amount with the Currency record's symbol and the system number format, as ERPNext prints it."""
	text = fmt_money(amount, currency=currency)
	# Receipt printers print single-byte text, so a symbol such as ₨ would come out as junk:
	# such a symbol is replaced by the currency code. Set an ASCII symbol (Rs.) on the Currency to print it.
	return text if text.isascii() else f"{currency} {fmt_money(amount)}".strip()


def _get_rows(doc, fieldname: str) -> list:
	rows = doc.get(fieldname) if hasattr(doc, "get") else getattr(doc, fieldname, None)
	return rows if isinstance(rows, list) else []


def _format_field(doc, fieldname: str) -> str:
	fmt = getattr(doc, "get_formatted", None)
	if callable(fmt):
		return str(fmt(fieldname) or "")
	return str(getattr(doc, fieldname, "") or "")


def _due_amount(doc, grand: float) -> float:
	if getattr(doc, "is_return", 0):
		return 0.0
	outstanding = flt(getattr(doc, "outstanding_amount", 0))
	if outstanding > 0.005:
		return outstanding
	paid = flt(getattr(doc, "paid_amount", 0))
	write_off = flt(getattr(doc, "write_off_amount", 0))
	diff = flt(grand - paid - write_off)
	return diff if diff > 0.005 else 0.0


def _company_header(company: str | None) -> tuple[str, str]:
	comp_name = company or frappe.db.get_single_value("Global Defaults", "default_company") or ""
	phone = frappe.db.get_value("Company", comp_name, "phone_no") if comp_name else ""
	return comp_name, phone or ""


def render_pos_receipt_html(doc) -> str:
	"""Render a single-source-of-truth 80 mm HTML receipt for POS/Sales Invoice."""
	comp, phone = _company_header(getattr(doc, "company", None))
	curr = _currency(doc)
	title = frappe._("Credit Note") if getattr(doc, "is_return", 0) else frappe._("Sales Receipt")
	grand = flt(getattr(doc, "rounded_total", 0)) or flt(getattr(doc, "grand_total", 0))
	date_str = _format_field(doc, "posting_date")
	time_str = str(getattr(doc, "posting_time", "") or "")[:8]
	cust = getattr(doc, "customer_name", None) or getattr(doc, "customer", "") or ""

	item_rows = []
	for item in _get_rows(doc, "items"):
		item_name = escape_html(item.item_name or item.item_code or "")
		qty_rate = escape_html(f"{flt(item.qty):g} x {flt(item.rate):,.2f}")
		amt = escape_html(frappe.utils.fmt_money(item.amount, currency=curr))
		item_rows.append(
			f'<tr><td colspan="2" class="item-name">{item_name}</td></tr>'
			f'<tr><td class="muted">{qty_rate}</td><td class="text-right">{amt}</td></tr>'
		)

	pay_rows = []
	for p in _get_rows(doc, "payments"):
		if not flt(p.amount):
			continue
		mode = escape_html(p.mode_of_payment or "")
		if getattr(p, "reference_no", None):
			mode += f' <span class="muted">({escape_html(p.reference_no)})</span>'
		amt = escape_html(frappe.utils.fmt_money(p.amount, currency=curr))
		pay_rows.append(f'<tr><td>{mode}</td><td class="text-right">{amt}</td></tr>')

	discount_row = ""
	if flt(getattr(doc, "discount_amount", 0)):
		disc = escape_html(frappe.utils.fmt_money(doc.discount_amount, currency=curr))
		discount_row = (
			f'<tr><td>{escape_html(frappe._("Discount"))}</td><td class="text-right">-{disc}</td></tr>'
		)

	tax_row = ""
	if _printed_tax(doc):
		tax = escape_html(frappe.utils.fmt_money(_printed_tax(doc), currency=curr))
		tax_row = f'<tr><td>{escape_html(frappe._("Tax"))}</td><td class="text-right">{tax}</td></tr>'

	change_row = ""
	if flt(getattr(doc, "change_amount", 0)):
		chg = escape_html(frappe.utils.fmt_money(doc.change_amount, currency=curr))
		change_row = f'<tr><td>{escape_html(frappe._("Change"))}</td><td class="text-right">{chg}</td></tr>'

	due = _due_amount(doc, grand)
	due_rows = ""
	if due:
		paid_str = escape_html(frappe.utils.fmt_money(getattr(doc, "paid_amount", 0), currency=curr))
		due_str = escape_html(frappe.utils.fmt_money(due, currency=curr))
		due_rows = (
			f'<tr><td>{escape_html(frappe._("Paid"))}</td><td class="text-right">{paid_str}</td></tr>'
			f'<tr class="grand"><td>{escape_html(frappe._("Balance Due"))}</td><td class="text-right">{due_str}</td></tr>'
		)

	phone_html = f"<div>{escape_html(phone)}</div>" if phone else ""
	barcode_html = (
		f'<svg data-barcode-value="{escape_html(doc.name or "")}" '
		'data-options=\'{"format": "CODE128", "height": 34, "width": 1.6, "fontSize": 10, "margin": 0}\'></svg>'
	)

	return f"""<div class="pos-receipt-80">
	<div class="text-center">
		<div class="company">{escape_html(comp)}</div>
		{phone_html}
		<div class="title">{escape_html(title)}</div>
		{barcode_html}
	</div>
	<table class="meta">
		<tr><td>{escape_html(frappe._("Receipt No"))}</td><td class="text-right">{escape_html(doc.name or "")}</td></tr>
		<tr><td>{escape_html(frappe._("Date"))}</td><td class="text-right">{escape_html(f"{date_str} {time_str}".strip())}</td></tr>
		<tr><td>{escape_html(frappe._("Customer"))}</td><td class="text-right">{escape_html(cust)}</td></tr>
	</table>
	<table class="items">
		<thead><tr><th>{escape_html(frappe._("Item"))}</th><th class="text-right">{escape_html(frappe._("Amount"))}</th></tr></thead>
		<tbody>{"".join(item_rows)}</tbody>
	</table>
	<table class="totals">
		<tr><td>{escape_html(frappe._("Subtotal"))}</td><td class="text-right">{escape_html(frappe.utils.fmt_money(_subtotal(doc), currency=curr))}</td></tr>
		{discount_row}
		{tax_row}
		<tr class="grand"><td>{escape_html(frappe._("Grand Total"))}</td><td class="text-right">{escape_html(frappe.utils.fmt_money(grand, currency=curr))}</td></tr>
		{"".join(pay_rows)}
		{change_row}
		{due_rows}
	</table>
	<p class="text-center note">{escape_html(frappe._("Thank you for your business!"))}</p>
</div>"""
