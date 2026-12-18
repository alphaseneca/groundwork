# Groundwork

The shared base of this organisation's Frappe/ERPNext v16 site: workarounds for
upstream defects and a seed command for HR master data. Groundwork has no DocTypes
and no dependency on any other custom app. It requires ERPNext (Frappe installs it
first when it is missing); HRMS is used when installed (Employee Grades).

## Workarounds

Each workaround documents the defect it covers and when it can be deleted; none
of them patch core code.

| Workaround | What it does | Remove when |
|---|---|---|
| Workspace sidebar duplicates | Deletes duplicate Workspace Sidebar Item rows after every migrate | Frappe deduplicates sidebar items on sync |
| Item code barcode sync | Mirrors a newly inserted Item's `item_code` into `Item Barcode` when no barcode is set | Upstream adds `item_code` fallback to `scan_barcode()` |
| POS Profile print formats | Lets a POS Profile choose Sales Invoice formats and offers the POS receipt on a POS Sales Invoice | ERPNext offers Sales Invoice formats for POS Sales Invoices |

## Item barcodes

- Incremental Item IDs and prefixes use ERPNext's native settings without core overrides:
  1. Set **Stock Settings → Item Naming By** to `Naming Series`.
  2. Configure series prefixes (default `STO-ITEM-.YYYY.-` or custom e.g. `ITM-.YY.-.####`) under **Document Naming Settings** for DocType `Item`.
- On insert, `groundwork.item_barcodes.sync_item_barcode` adds the `item_code` as an `Item Barcode` row when the Item has none, so `scan_barcode()` and POS scanning find it.

## POS receipts in the print view

ERPNext lets a POS Profile choose only POS Invoice print formats, and its print view offers a Sales
Invoice only Sales Invoice formats. Groundwork lets a POS Profile choose Sales Invoice formats too, and
offers **POS Receipt 80mm ESC POS** on a POS Sales Invoice, so a receipt prints whichever invoice the
POS makes.

## HR master data

`groundwork/hr_masters.py` lists the organisation's Employee Grades (G1 to G7,
the seniority ladder shared by every department) and Designations (job titles,
each with its usual grade in the description). Installing Groundwork creates none of
them. To use this ladder, seed it once:

```bash
bench --site <site> execute groundwork.hr_masters.make_hr_masters
```

Records that already exist are left as they are, so HR's edits in the desk are kept.
The records then belong to the site: uninstalling Groundwork keeps them. Employee
Grade comes with HRMS.

## Install

```bash
bench get-app https://github.com/alphaseneca/groundwork.git --branch main
bench --site <site> install-app groundwork
```

## Development

```bash
pre-commit install
bench --site <site> run-tests --app groundwork
```

## License

GNU General Public License v3.0. See [license.txt](license.txt).
