frappe.ui.form.on("UAE WPS Settings", {
	setup(frm) {
		frm.set_query("salary_component", "variable_pay_mappings", () => ({
			filters: { type: "Earning" },
		}));
	},
});
