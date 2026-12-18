"""Mirror new Item codes into Item Barcode, and the 60x40 mm item sticker: values for the HTML format
and the label for Printer Integration's printer command format."""

import frappe
from frappe import _
from frappe.utils import flt

from groundwork.company_contact import get_company_contact, make_qr_svg, make_vcard

# 60 x 40 mm label at 203 dpi (8 dots per mm): 480 x 320 dots with 2 mm margins, split like the
# device sticker: a 290-dot lane for name, barcode, item code and price, a 2-dot rule with 10-dot
# gutters, and a 136-dot lane for the contact QR code (3-dot cells up to 45 modules).
LABEL_HEIGHT = 320
MARGIN = 16
LEFT_WIDTH = 290
DIVIDER_X = 316
RIGHT_X = 328
RIGHT_WIDTH = 136


def sync_item_barcode(doc, method=None) -> None:
	"""Attach the generated item_code as a barcode on insert when none is specified."""
	if not doc.is_new() or doc.get("has_variants") or doc.get("barcodes"):
		return
	code = (doc.get("item_code") or doc.get("name") or "").strip()
	# This hook runs after ERPNext's duplicate-barcode check, so a code that is already
	# another Item's barcode would fail on the unique key; the Item saves without one.
	if not code or frappe.db.exists("Item Barcode", {"barcode": code}):
		return
	doc.append("barcodes", {"barcode": code})


def resolve_item_sticker_price(doc) -> tuple[float, str]:
	"""Return (selling_rate, currency) from Item.standard_rate or its selling Item Price."""
	default_currency = frappe.db.get_default("currency") or "NPR"
	rate = flt(getattr(doc, "standard_rate", 0))
	if rate > 0:
		return rate, default_currency

	item_code = (getattr(doc, "item_code", None) or getattr(doc, "name", None) or "").strip()
	if not item_code or not frappe.db.exists("DocType", "Item Price"):
		return 0.0, default_currency

	default_pl = None
	if frappe.db.exists("DocType", "Selling Settings"):
		default_pl = frappe.db.get_single_value("Selling Settings", "selling_price_list")

	rows = frappe.get_all(
		"Item Price",
		filters={"item_code": item_code, "selling": 1},
		fields=["price_list", "price_list_rate", "currency"],
		order_by="modified desc",
		limit=10,
	)
	for row in rows:
		if default_pl and row.get("price_list") == default_pl and flt(row.get("price_list_rate")) > 0:
			return flt(row["price_list_rate"]), row.get("currency") or default_currency
	for row in rows:
		if flt(row.get("price_list_rate")) > 0:
			return flt(row["price_list_rate"]), row.get("currency") or default_currency
	return 0.0, default_currency


def item_sticker_context(doc) -> frappe._dict:
	"""Values for the Item Barcode Sticker HTML format: price and the company contact QR code."""
	rate, currency = resolve_item_sticker_price(doc)
	return frappe._dict(
		barcode=_sticker_barcode(doc),
		rate=rate,
		currency=currency,
		contact_qr_svg=make_qr_svg(make_vcard(get_company_contact())),
		contact_caption=_("Technical Support"),
	)


def item_sticker_label(doc) -> dict:
	"""The item sticker for Printer Integration's `tspl_label`: name, barcode, item code and price
	centred in the left lane, the company contact QR code in the right lane."""
	item_code = getattr(doc, "item_code", None) or doc.name
	rate, currency = resolve_item_sticker_price(doc)
	lane = {"x": MARGIN, "width": LEFT_WIDTH, "align": "center"}
	elements = [
		{"type": "bar", "x": DIVIDER_X, "y": MARGIN, "width": 2, "height": LABEL_HEIGHT - 2 * MARGIN},
		{
			"type": "stack",
			**lane,
			"y": MARGIN,
			"line_gap": 4,
			"blocks": [
				{
					"text": getattr(doc, "item_name", None) or item_code,
					"fonts": ["3", "2"],
					"fit_lines": 2,
					"max_lines": 2,
				}
			],
		},
		{"type": "code128", **lane, "y": 80, "height": 96, "value": _sticker_barcode(doc)},
		{"type": "text", **lane, "y": 184, "text": item_code, "options": [{"font": "2"}]},
		{
			"type": "qr",
			"x": RIGHT_X,
			"y": MARGIN,
			"width": RIGHT_WIDTH,
			"bottom": LABEL_HEIGHT - MARGIN,
			"data": make_vcard(get_company_contact()),
			"caption": _("Technical Support"),
			"caption_gap": 8,
			"caption_line_height": 24,
		},
	]
	if rate > 0:
		# Font 4 when the price fits, else font 3 at double height.
		options = [{"font": "4", "y": 256}, {"font": "3", "y": 248, "y_scale": 2}]
		elements.append({"type": "text", **lane, "text": f"{currency} {rate:,.2f}", "options": options})
	return {"width_mm": 60, "height_mm": 40, "elements": elements}


def _sticker_barcode(doc) -> str:
	barcodes = getattr(doc, "barcodes", None) or []
	return barcodes[0].barcode if barcodes else (getattr(doc, "item_code", None) or doc.name)
