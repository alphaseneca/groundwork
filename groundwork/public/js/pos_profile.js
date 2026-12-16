// Allow selecting 80mm Print Formats for either POS Invoice or Sales Invoice on POS Profile.
frappe.ui.form.on("POS Profile", {
	setup(frm) {
		frm.set_query("print_format", () => ({
			filters: [["Print Format", "doc_type", "in", ["POS Invoice", "Sales Invoice"]]],
		}));
	},
});
