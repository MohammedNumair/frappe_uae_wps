import frappe
from frappe import _
from frappe.model.document import Document

from frappe_uae_wps.sif import ADCB, CATEGORIES, NET_PAY, ROUNDED_TOTAL, SifError, employer_reference


class UAEWPSSettings(Document):
    def validate(self):
        if self.payout_basis not in (NET_PAY, ROUNDED_TOTAL):
            frappe.throw(_("Select Net Pay or Rounded Total as the payout basis."))
        if self.enabled:
            try:
                employer_reference(self.scr_reference, self.sif_format)
            except SifError as error:
                frappe.throw(str(error))

        get_mappings(self)

    def emits_evp(self):
        return self.sif_format != ADCB or self.include_evp

    def employer_reference(self):
        return employer_reference(self.scr_reference, self.sif_format)


def get_mappings(settings):
    mappings = {}
    for row in settings.variable_pay_mappings:
        if row.salary_component in mappings:
            frappe.throw(_("Salary Component {0} is mapped more than once.").format(
                frappe.bold(frappe.utils.escape_html(row.salary_component))
            ))
        if frappe.get_cached_value("Salary Component", row.salary_component, "type") != "Earning":
            frappe.throw(_("Row {0} must link to an earning Salary Component.").format(row.idx))
        if row.evp_category not in CATEGORIES:
            frappe.throw(_("Choose a valid EVP category in row {0}.").format(row.idx))
        mappings[row.salary_component] = row
    return mappings
