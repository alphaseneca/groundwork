"""Remove duplicate Workspace Sidebar Item rows.

Frappe v16 can append the same sidebar item more than once when several apps
sync their workspaces during install or migrate. Delete this module once
upstream deduplicates items on sync.
"""

import frappe


def remove_duplicate_items():
	if not frappe.db.table_exists("Workspace Sidebar Item"):
		return

	item = frappe.qb.DocType("Workspace Sidebar Item")
	rows = (
		frappe.qb.from_(item)
		.select(
			item.name,
			item.parent,
			item.idx,
			item.type,
			item.label,
			item.link_type,
			item.link_to,
			item.url,
			item.child,
		)
		.orderby(item.parent)
		.orderby(item.idx)
		.orderby(item.creation)
		.run(as_dict=True)
	)

	seen = set()
	duplicates = []
	affected_parents = set()
	kept_by_parent = {}
	for row in rows:
		if row.type in ("Spacer", "Section Break"):
			kept_by_parent.setdefault(row.parent, []).append(row)
			continue
		key = (
			row.parent,
			row.type or "",
			row.label or "",
			row.link_type or "",
			row.link_to or "",
			row.url or "",
			int(row.child or 0),
		)
		if key in seen:
			duplicates.append(row.name)
			affected_parents.add(row.parent)
		else:
			seen.add(key)
			kept_by_parent.setdefault(row.parent, []).append(row)

	if not duplicates:
		return

	frappe.db.delete("Workspace Sidebar Item", {"name": ("in", duplicates)})
	for parent in affected_parents:
		for new_idx, row in enumerate(kept_by_parent[parent], start=1):
			if row.idx != new_idx:
				frappe.db.set_value("Workspace Sidebar Item", row.name, "idx", new_idx, update_modified=False)
	frappe.clear_cache(doctype="Workspace Sidebar")
