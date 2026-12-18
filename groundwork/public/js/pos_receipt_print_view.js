// Ensure POS Sales Invoices whose POS Profile uses a POS Invoice print format (e.g. POS Receipt 80mm ESC POS)
// still work cleanly inside Frappe's Print View and Raw Printing Setting dialog.
(() => {
	const PrintView = frappe.ui.form.PrintView;
	if (!PrintView || PrintView.groundwork_pos_receipts) return;
	PrintView.groundwork_pos_receipts = true;

	const orig_show = PrintView.prototype.show;
	PrintView.prototype.show = function (frm) {
		if (
			frm?.doctype === "Sales Invoice" &&
			cint(frm?.doc?.is_pos) === 1 &&
			frm.doc.pos_profile &&
			// ERPNext lets only accounts roles read POS Profile; others get the plain print view.
			frappe.model.can_read("POS Profile")
		) {
			return frappe.db
				.get_value("POS Profile", frm.doc.pos_profile, "print_format")
				.then(({ message }) => {
					const pf = message?.print_format;
					if (pf && !locals[":Print Format"]?.[pf]) {
						return frappe.db
							.get_doc("Print Format", pf)
							.then((doc) => {
								if (doc) {
									locals[":Print Format"] = locals[":Print Format"] || {};
									locals[":Print Format"][pf] = {
										...doc,
										doctype: ":Print Format",
									};
								}
							})
							.catch(() => {});
					}
				})
				.catch(() => {})
				.then(() => orig_show.call(this, frm));
		}
		return orig_show.call(this, frm);
	};

	const orig_get_formats = frappe.meta.get_print_formats;
	frappe.meta.get_print_formats = function (doctype) {
		const formats = orig_get_formats.call(this, doctype) || [];
		if (doctype === "Sales Invoice") {
			for (const extra of ["POS Receipt 80mm ESC POS", "POS Receipt 80mm"]) {
				if (locals[":Print Format"]?.[extra] && !formats.includes(extra)) {
					formats.push(extra);
				}
			}
		}
		return formats;
	};
})();
