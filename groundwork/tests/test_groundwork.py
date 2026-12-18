from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase



class TestHrMasters(IntegrationTestCase):
	def test_make_hr_masters_skips_missing_doctypes(self):
		from groundwork.hr_masters import make_hr_masters

		with patch("frappe.db.exists", return_value=False), patch("frappe.get_doc") as get_doc:
			make_hr_masters()
		get_doc.assert_not_called()

	def test_install_seeds_nothing(self):
		self.assertNotIn("groundwork.hr_masters.make_hr_masters", frappe.get_hooks("after_install"))

	def test_grades_and_designations_are_created_once(self):
		from groundwork.hr_masters import DESIGNATIONS, EMPLOYEE_GRADES, make_hr_masters

		if not frappe.db.exists("DocType", "Employee Grade"):
			self.skipTest("HRMS is not installed")
		make_hr_masters()
		frappe.db.set_value("Designation", "HR Officer", "description", "Edited by HR")
		make_hr_masters()
		for grade in EMPLOYEE_GRADES:
			self.assertTrue(frappe.db.exists("Employee Grade", grade))
		for designation in DESIGNATIONS:
			self.assertTrue(frappe.db.exists("Designation", designation))
		self.assertEqual(frappe.db.get_value("Designation", "HR Officer", "description"), "Edited by HR")
