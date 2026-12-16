app_name = "groundwork"
app_title = "Groundwork"
app_publisher = "alphaseneca"
app_description = "Upstream workarounds, print formats and HR master data for Frappe/ERPNext"
app_email = "87013161+alphaseneca@users.noreply.github.com"
app_license = "gpl-3.0"

# Frappe installs these first and refuses to uninstall them while this app is installed.
required_apps = ["erpnext"]

page_js = {
	"print": "public/js/print_raw_pos.js",
}

doctype_js = {
	"POS Profile": "public/js/pos_profile.js",
}

doc_events = {
	"Item": {
		"validate": "groundwork.item_barcodes.sync_item_barcode",
	}
}

jinja = {
	"methods": [
		"groundwork.item_barcodes.item_sticker_label",
		"groundwork.item_barcodes.item_sticker_context",
		"groundwork.receipts.pos_receipt_blocks",
		"groundwork.receipts.render_pos_receipt_html",
	]
}

# Raw formats render with Printer Integration's Jinja methods; it installs them while it is installed.
printer_integration_raw_print_formats = ["groundwork/raw_print_format"]

after_migrate = ["groundwork.upstream.workspace_sidebar.remove_duplicate_items"]
before_tests = "groundwork.tests.utils.before_tests"
