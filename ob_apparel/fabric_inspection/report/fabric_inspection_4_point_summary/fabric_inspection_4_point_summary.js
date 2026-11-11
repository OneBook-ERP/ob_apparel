frappe.query_reports["Fabric Inspection 4-Point Summary"] = {
	filters: [
		{
			fieldname: "calculated_grade",
			label: __("Calculated Grade"),
			fieldtype: "Select",
			options: "\nGrade A\nGrade B\nGrade C / Reject"
		},
		{
			fieldname: "overall_status",
			label: __("Overall Status"),
			fieldtype: "Select",
			options: "\nPassed\nConditionally Passed\nRejected"
		}
	]
};

