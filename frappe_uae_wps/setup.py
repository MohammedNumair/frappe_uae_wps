import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from frappe_uae_wps.sif import SifError, account, digits


FIELDS = {
    "Company": [
        dict(
            fieldname="custom_uae_wps_tab",
            label="UAE WPS",
            fieldtype="Tab Break",
            insert_after="dashboard_tab",
        ),
        dict(
            fieldname="custom_uae_wps_establishment_number",
            label="MOHRE Establishment Number",
            insert_after="custom_uae_wps_tab",
            length=13,
            description="Enter the 1–13 digit employer number registered for WPS. The export pads it to 13 digits.",
        ),
        dict(
            fieldname="custom_uae_wps_employer_routing_code",
            label="Employer WPS Routing Code",
            insert_after="custom_uae_wps_establishment_number",
            length=9,
            description="Enter the 9-digit CBUAE routing code of the bank or agent that funds this payroll.",
        ),
    ],
    "Employee": [
        dict(
            fieldname="custom_uae_wps_tab",
            label="UAE WPS",
            fieldtype="Tab Break",
            insert_after="connections_tab",
        ),
        dict(
            fieldname="custom_uae_wps_personal_number",
            label="MOHRE Personal Number",
            insert_after="custom_uae_wps_tab",
            length=14,
            description="Enter the 14-digit Personal Number on the employee's MOHRE labour card. Keep leading zeros.",
        ),
        dict(
            fieldname="custom_uae_wps_agent_routing_code",
            label="Employee WPS Routing Code",
            insert_after="custom_uae_wps_personal_number",
            length=9,
            description="Enter the 9-digit CBUAE routing code for the bank or payroll card agent receiving the salary.",
        ),
        dict(
            fieldname="custom_uae_wps_payment_account",
            label="WPS Payment Account Override",
            insert_after="custom_uae_wps_agent_routing_code",
            length=32,
            description="Optional. Enter the UAE IBAN or agent-issued account/card number for WPS. If blank, the export uses Employee IBAN, then Bank Account No.",
        ),
        dict(
            fieldname="custom_uae_wps_exclude_employee",
            label="Exclude from UAE WPS Export",
            fieldtype="Check",
            insert_after="custom_uae_wps_payment_account",
            description="Check only when this employee's salary is paid outside this company's WPS file. Their slip still follows the normal payroll workflow.",
        ),
    ],
}


def sync_fields():
    defaults = dict(fieldtype="Data", module="UAE WPS", translatable=0, no_copy=1)
    create_custom_fields(
        {doctype: [defaults | field for field in fields] for doctype, fields in FIELDS.items()},
        update=False,
    )


def validate_company(doc, method=None):
    try:
        if value := doc.get("custom_uae_wps_establishment_number"):
            doc.custom_uae_wps_establishment_number = digits(
                value, 13, _("MOHRE Establishment Number"), pad=True
            )
        if value := doc.get("custom_uae_wps_employer_routing_code"):
            doc.custom_uae_wps_employer_routing_code = digits(
                value, 9, _("Employer WPS Routing Code")
            )
    except SifError as error:
        frappe.throw(str(error))


def validate_employee(doc, method=None):
    previous = doc.get_doc_before_save()
    for field in FIELDS["Employee"][1:]:
        name = field["fieldname"]
        old_value = previous.get(name) if previous else None
        if (doc.get(name) or None) != (old_value or None):
            frappe.only_for(("System Manager", "HR Manager", "HR User", "Accounts Manager"))
            break

    try:
        if value := doc.get("custom_uae_wps_personal_number"):
            doc.custom_uae_wps_personal_number = digits(value, 14, _("MOHRE Personal Number"))
        if value := doc.get("custom_uae_wps_agent_routing_code"):
            doc.custom_uae_wps_agent_routing_code = digits(value, 9, _("Employee WPS Routing Code"))
        if value := doc.get("custom_uae_wps_payment_account"):
            doc.custom_uae_wps_payment_account = account(value, _("WPS Payment Account Override"))
    except SifError as error:
        frappe.throw(str(error))
