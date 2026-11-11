frappe.query_reports["Blend Yield and Mass Balance Report"] = {
    filters: [
        {
            fieldname: "blend_order",
            label: __("Blend Order"),
            fieldtype: "Link",
            options: "Blend Order"
        },
        {
            fieldname: "mass_balance_status",
            label: __("Mass Balance Status"),
            fieldtype: "Select",
            options: "\nWithin Limit\nLeakage Alert"
        },
        {
            fieldname: "from_date",
            label: __("From Date"),
            fieldtype: "Date"
        },
        {
            fieldname: "to_date",
            label: __("To Date"),
            fieldtype: "Date"
        }
    ],
    formatter: function(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (column.fieldname === "mass_balance_status") {
            if (data && data.mass_balance_status === "Leakage Alert") {
                value = `<span style="color:red; font-weight:bold;">${value}</span>`;
            } else if (data && data.mass_balance_status === "Within Limit") {
                value = `<span style="color:green; font-weight:bold;">${value}</span>`;
            }
        }
        return value;
    }
};
