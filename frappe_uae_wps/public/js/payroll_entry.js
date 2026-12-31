frappe.ui.form.on("Payroll Entry", {
	refresh(frm) {
		const roles = ["HR Manager", "Accounts Manager", "System Manager"];
		if (
			frm.doc.docstatus !== 1 ||
			!frm.doc.salary_slips_submitted ||
			frm.doc.currency !== "AED" ||
			!frappe.user_roles.some((role) => roles.includes(role))
		) {
			return;
		}

		frm.add_custom_button(__("Download UAE WPS SIF"), async () => {
			const { message } = await frappe.call({
				method: "frappe_uae_wps.api.export_sif",
				args: { payroll_entry: frm.doc.name },
				type: "POST",
				freeze: true,
				freeze_message: __("Validating UAE WPS payroll"),
			});
			if (!message) return;

			const url = URL.createObjectURL(new Blob([message.content], { type: "text/plain" }));
			const link = document.createElement("a");
			link.href = url;
			link.download = message.filename;
			document.body.appendChild(link);
			link.click();
			link.remove();
			setTimeout(() => URL.revokeObjectURL(url), 1000);
		});
	},
});
