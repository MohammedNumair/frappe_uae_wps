from datetime import datetime
from decimal import InvalidOperation
from zoneinfo import ZoneInfo

import frappe
from frappe import _
from frappe.utils import escape_html, getdate

from frappe_uae_wps.sif import (
    ROUNDED_TOTAL,
    SifError,
    account,
    digits,
    employee_rows,
    money,
    render,
    variable_amounts,
)
from frappe_uae_wps.uae_wps.doctype.uae_wps_settings.uae_wps_settings import get_mappings

EXPORT_ROLES = ("HR Manager", "Accounts Manager", "System Manager")


@frappe.whitelist(methods=["POST"])
def export_sif(payroll_entry: str):
    frappe.only_for(EXPORT_ROLES)
    payroll = frappe.get_doc("Payroll Entry", payroll_entry)
    payroll.check_permission("read")

    if payroll.docstatus != 1 or not payroll.salary_slips_submitted:
        frappe.throw(_("Submit the Payroll Entry and its Salary Slips before exporting a SIF."))
    if payroll.currency != "AED":
        frappe.throw(_("UAE WPS export requires payroll in AED."))

    company = frappe.get_doc("Company", payroll.company)
    company.check_permission("read")
    if not frappe.db.exists("UAE WPS Settings", company.name):
        frappe.throw(_("Create UAE WPS Settings for {0} to enable export.").format(escape_html(company.name)))
    settings = frappe.get_doc("UAE WPS Settings", company.name)
    settings.check_permission("read")
    if settings.company != company.name or not settings.enabled:
        frappe.throw(_("UAE WPS export is disabled for this company."))

    try:
        return build_sif(payroll, company, settings)
    except SifError as error:
        frappe.throw(escape_html(str(error)))


def build_sif(payroll, company, settings):
    employer = digits(
        company.get("custom_uae_wps_establishment_number"), 13, _("Company MOHRE Establishment Number"), pad=True
    )
    routing = digits(company.get("custom_uae_wps_employer_routing_code"), 9, _("Employer WPS Routing Code"))
    reference = settings.employer_reference()
    mappings = get_mappings(settings)
    rounded = settings.payout_basis == ROUNDED_TOTAL
    if rounded and frappe.db.get_single_value("Payroll Settings", "disable_rounded_total"):
        raise SifError(_("Rounded Total is disabled in Payroll Settings. Choose Net Pay in UAE WPS Settings."))

    payroll_start, payroll_end = getdate(payroll.start_date), getdate(payroll.end_date)
    expected = {row.employee: row for row in payroll.employees}
    # Use the complete set for reconciliation. Check read access on each document used below.
    links = frappe.get_all(
        "Salary Slip",
        filters={"payroll_entry": payroll.name, "docstatus": ("!=", 2)},
        fields=["name", "employee"],
        order_by="employee asc, name asc",
    )
    slips_by_employee = {}
    for link in links:
        if link.employee not in expected or link.employee in slips_by_employee:
            raise SifError(_("Payroll Entry has duplicate or unexpected Salary Slips. Reconcile the employee list before exporting."))
        slips_by_employee[link.employee] = link.name

    rows, errors, exported_ids = [], [], set()
    total = money(0)
    for employee_id in sorted(expected):
        employee = frappe.get_doc("Employee", employee_id)
        employee.check_permission("read")
        if employee.get("custom_uae_wps_exclude_employee"):
            continue

        try:
            slip_name = slips_by_employee.get(employee_id)
            if not slip_name:
                if expected[employee_id].get("is_salary_withheld"):
                    continue
                raise SifError(_("A submitted Salary Slip is missing."))
            slip = frappe.get_doc("Salary Slip", slip_name)
            slip.check_permission("read")
            if slip.status == "Withheld":
                continue
            if slip.docstatus != 1:
                raise SifError(_("Salary Slip {0} is still unsubmitted.").format(slip.name))
            if slip.company != company.name or slip.currency != "AED":
                raise SifError(_("Salary Slip {0} must belong to this company and use AED.").format(slip.name))
            start, end = getdate(slip.start_date), getdate(slip.end_date)
            if not payroll_start <= start <= end <= payroll_end:
                raise SifError(_("Salary Slip {0} has dates outside this Payroll Entry.").format(slip.name))

            payout = money(slip.rounded_total if rounded else slip.net_pay)
            if not payout:
                continue

            person = digits(employee.get("custom_uae_wps_personal_number"), 14, _("MOHRE Personal Number"))
            if person in exported_ids:
                raise SifError(_("This MOHRE Personal Number is already used by another employee in the export."))
            agent = digits(employee.get("custom_uae_wps_agent_routing_code"), 9, _("Employee WPS Routing Code"))
            destination = account(
                employee.get("custom_uae_wps_payment_account") or employee.get("iban") or employee.get("bank_ac_no"),
                _("WPS Payment Account"),
                profile=settings.sif_format,
            )
            amounts = variable_amounts(slip.earnings, payout, mappings)
            rows.extend(list(employee_rows(
                person, agent, destination, start, end, payout, amounts, slip.leave_without_pay, settings.emits_evp()
            )))
        except (SifError, InvalidOperation) as error:
            errors.append(f"{escape_html(employee_id)}: {escape_html(str(error))}")
        else:
            exported_ids.add(person)
            total += payout

    if errors:
        frappe.throw("<br>".join(errors), title=_("Resolve UAE WPS Export Errors"))
    if not exported_ids:
        raise SifError(_("This Payroll Entry has no eligible submitted Salary Slips with a positive payout."))

    return render(
        rows,
        employer=employer,
        routing=routing,
        created=datetime.now(ZoneInfo("Asia/Dubai")),
        period_end=payroll_end,
        count=len(exported_ids),
        total=total,
        reference=reference,
    )
