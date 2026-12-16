# Groundwork

The shared base of this organisation's Frappe/ERPNext v16 site: workarounds for
upstream defects, print formats (60×40 mm item barcode stickers, 80 mm receipts), and
a seed command for HR master data. Groundwork has no DocTypes and no dependency on any
other custom app. It requires ERPNext (Frappe installs it first when it is missing); HRMS is used
when installed (Employee Grades).

## Workarounds

Each workaround documents the defect it covers and when it can be deleted; none
of them patch core code.

| Workaround | What it does | Remove when |
|---|---|---|
| Workspace sidebar duplicates | Deletes duplicate Workspace Sidebar Item rows after every migrate | Frappe deduplicates sidebar items on sync |
| Item code barcode sync | Mirrors a newly inserted Item's `item_code` into `Item Barcode` when no barcode is set | Upstream adds `item_code` fallback to `scan_barcode()` |

## Item Naming Series & 60×40 mm Barcode Stickers

- Incremental Item IDs and prefixes use ERPNext's native settings without core overrides:
  1. Set **Stock Settings → Item Naming By** to `Naming Series`.
  2. Configure series prefixes (default `STO-ITEM-.YYYY.-` or custom e.g. `ITM-.YY.-.####`) under **Document Naming Settings** for DocType `Item`.
- On insert, `groundwork.item_barcodes.sync_item_barcode` automatically adds `item_code` as an `Item Barcode` row when empty so `scan_barcode()` and POS scanning work identically.
- Print labels with the **Item Barcode Sticker** (HTML) or **Item Barcode Sticker Raw** (TSPL label printer commands) Print Format, both `60 mm × 40 mm`: item name, barcode, item code and selling price on the left; on the right a **Technical Support** QR code.
- The selling price is the Item's Standard Selling Rate, else its selling Item Price (the Selling Settings price list first), in that price's currency.
- The QR code is a contact card (vCard) that a phone saves as a contact. It holds only the default company's name and phone numbers (the Company's **Phone No.** and the **Phone** of its primary company Address), so the code stays coarse enough to scan at a glance.
- **Item Barcode Sticker CPCL**, **Item Barcode Sticker ZPL** and **Item Barcode Sticker EPL** are the same sticker for printers of those languages. The EPL sticker has no QR code: Zebra's EPL guide offers QR only on Japanese printer models.
- The Raw (TSPL), CPCL, ZPL and EPL formats are installed only while Printer Integration is installed: it writes the printer commands and sends them to the label printer.

## 80 mm receipts

**POS Receipt 80mm** and **Sales Receipt 80mm** print POS and Sales Invoices on 80 mm
receipt rolls from the browser. A POS Profile can pick either, for POS Invoice or Sales
Invoice. Their Raw versions, **POS Receipt 80mm Raw** and **Sales Receipt 80mm Raw**, are
installed only while Printer Integration is installed: it writes the ESC/POS commands and
sends them to the receipt printer. Amounts use the Currency's symbol, or its code when the
symbol is not ASCII (a thermal printer cannot print it).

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
