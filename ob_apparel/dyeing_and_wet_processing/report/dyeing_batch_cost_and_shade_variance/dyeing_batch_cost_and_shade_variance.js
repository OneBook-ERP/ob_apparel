frappe.query_reports["Dyeing Batch Cost and Shade Variance"] = {
	filters: [
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: "\nPlanned\nScheduled\nIn Process\nCompleted\nOff-Shade\nCancelled"
		},
		{
			fieldname: "target_shade",
			label: __("Target Shade"),
			fieldtype: "Link",
			options: "Shade Master"
		}
	]
};

