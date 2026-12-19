# Groundwork

HR master data for this organisation's Frappe/ERPNext v16 site (its Employee Grades and
Designations, seeded by one command), and Item Codes as barcodes. Groundwork has no DocTypes and
no dependency on any other custom app. It requires ERPNext (Frappe installs it first when it is
missing); HRMS is used when installed (Employee Grades).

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

## Item Code as a barcode

ERPNext's scan fields (on Sales Invoice, Stock Entry and the other forms with **Scan Barcode**) find
an Item only by its **Barcodes** rows, not by its Item Code. When a new Item is saved without a
barcode, Groundwork adds its Item Code as one, so the code printed on its sticker scans everywhere. An
Item with barcodes keeps them, and a code already used as another Item's barcode is not added.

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
