"""This organisation's Employee Grades and Designations.

Grades are the company-wide seniority ladder (HRMS Employee Grade), shared by
every department. Designations are job titles (ERPNext Designation); each
designation's description names the grade it normally sits at.

Nothing is created on install. A site that wants this ladder seeds it once:

    bench --site <site> execute groundwork.hr_masters.make_hr_masters

Existing records are never changed, so HR's edits in the desk stay. Grades need
HRMS. The records then belong to the site: uninstalling Groundwork keeps them.
"""

import frappe
from frappe import _

EMPLOYEE_GRADES = (
	"G1 — Entry",  # beginning their professional role
	"G2 — Developing",  # building skills, working more independently
	"G3 — Experienced",  # handles regular responsibilities alone
	"G4 — Senior",  # substantial experience and responsibility
	"G5 — Lead / Senior Specialist",  # technical lead or senior specialist
	"G6 — Management",  # formal management responsibility
	"G7 — Senior Management",  # broader organisational responsibility
)

# Designation: usual grade. None means outside the grade ladder.
DESIGNATIONS = {
	# Executive leadership
	"Chief Executive Officer": None,
	"Chief Operating Officer": None,
	"Chief Technology Officer": None,
	"Chief Financial Officer": None,
	# Engineering management and product
	"Engineering Manager": "G6 — Management",
	"Product Manager": "G6 — Management",
	# Electronics engineering
	"Electronics Engineer I": "G1 — Entry",
	"Electronics Engineer II": "G2 — Developing",
	"Electronics Engineer III": "G3 — Experienced",
	"Senior Electronics Engineer": "G4 — Senior",
	"Lead Electronics Engineer": "G5 — Lead / Senior Specialist",
	# Mechanical engineering
	"Mechanical Engineer I": "G1 — Entry",
	"Mechanical Engineer II": "G2 — Developing",
	"Mechanical Engineer III": "G3 — Experienced",
	"Senior Mechanical Engineer": "G4 — Senior",
	"Lead Mechanical Engineer": "G5 — Lead / Senior Specialist",
	# Electronics technicians
	"Electronics Technician I": "G1 — Entry",
	"Electronics Technician II": "G2 — Developing",
	"Electronics Technician III": "G3 — Experienced",
	"Senior Electronics Technician": "G4 — Senior",
	"Lead Electronics Technician": "G5 — Lead / Senior Specialist",
	# Mechanical technicians
	"Mechanical Technician I": "G1 — Entry",
	"Mechanical Technician II": "G2 — Developing",
	"Mechanical Technician III": "G3 — Experienced",
	"Senior Mechanical Technician": "G4 — Senior",
	"Lead Mechanical Technician": "G5 — Lead / Senior Specialist",
	# Software engineering
	"Software Engineer I": "G1 — Entry",
	"Software Engineer II": "G2 — Developing",
	"Software Engineer III": "G3 — Experienced",
	"Senior Software Engineer": "G4 — Senior",
	"Lead Software Engineer": "G5 — Lead / Senior Specialist",
	"Software Architect": "G5 — Lead / Senior Specialist",
	# Embedded systems
	"Embedded Systems Engineer I": "G1 — Entry",
	"Embedded Systems Engineer II": "G2 — Developing",
	"Embedded Systems Engineer III": "G3 — Experienced",
	"Senior Embedded Systems Engineer": "G4 — Senior",
	"Lead Embedded Systems Engineer": "G5 — Lead / Senior Specialist",
	# Sales and business development
	"Sales Representative I": "G1 — Entry",
	"Sales Representative II": "G2 — Developing",
	"Sales Representative III": "G3 — Experienced",
	"Senior Sales Representative": "G4 — Senior",
	"Sales Coordinator": "G2 — Developing",
	"Business Development Executive": "G3 — Experienced",
	"Sales Manager": "G6 — Management",
	"Business Development Manager": "G6 — Management",
	# Human resources
	"HR Assistant": "G1 — Entry",
	"HR Officer": "G2 — Developing",
	"Senior HR Officer": "G4 — Senior",
	"HR Manager": "G6 — Management",
	# Interns and trainees
	"Engineering Intern": None,
	"Electronics Engineering Intern": None,
	"Mechanical Engineering Intern": None,
	"Software Engineering Intern": None,
	"Finance Intern": None,
	"HR Intern": None,
	"Sales Intern": None,
	"Technical Trainee": None,
	"Graduate Trainee": None,
	"Management Trainee": None,
}


def make_hr_masters():
	if frappe.db.exists("DocType", "Employee Grade"):
		for grade in EMPLOYEE_GRADES:
			if not frappe.db.exists("Employee Grade", grade):
				frappe.get_doc({"doctype": "Employee Grade", "__newname": grade}).insert(
					ignore_permissions=True
				)
	if frappe.db.exists("DocType", "Designation"):
		for designation, grade in DESIGNATIONS.items():
			if not frappe.db.exists("Designation", designation):
				frappe.get_doc(
					{
						"doctype": "Designation",
						"designation_name": designation,
						"description": _grade_note(grade),
					}
				).insert(ignore_permissions=True)


def _grade_note(grade):
	return _("Usual grade: {0}").format(grade) if grade else _("Outside the grade ladder")
