app_name = "frappe_uae_wps"
app_title = "Frappe UAE WPS"
app_publisher = "MohammedNumair"
app_description = "UAE Wages Protection System salary file export for Frappe HR"
app_email = "mohammednumair907@gmail.com"
app_license = "MIT"

required_apps = ["frappe/erpnext", "frappe/hrms"]

after_install = "frappe_uae_wps.setup.sync_fields"
after_migrate = "frappe_uae_wps.setup.sync_fields"

doctype_js = {"Payroll Entry": "public/js/payroll_entry.js"}

doc_events = {
    "Company": {"validate": "frappe_uae_wps.setup.validate_company"},
    "Employee": {"validate": "frappe_uae_wps.setup.validate_employee"},
}
