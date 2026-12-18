app_name = "groundwork"
app_title = "Groundwork"
app_publisher = "alphaseneca"
app_description = "Upstream workarounds and HR master data for Frappe/ERPNext"
app_email = "87013161+alphaseneca@users.noreply.github.com"
app_license = "gpl-3.0"

# Frappe installs these first and refuses to uninstall them while this app is installed.
required_apps = ["erpnext"]

page_js = {
	"print": "public/js/pos_receipt_print_view.js",
}

doctype_js = {
	"POS Profile": "public/js/pos_profile.js",
}

doc_events = {
	"Item": {
		"validate": "groundwork.item_barcodes.sync_item_barcode",
	}
}

after_migrate = ["groundwork.upstream.workspace_sidebar.remove_duplicate_items"]
before_tests = "groundwork.tests.utils.before_tests"
