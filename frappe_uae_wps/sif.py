"""Validation and rendering for UAE salary information files."""

import re
from decimal import ROUND_HALF_UP, Decimal

CATEGORIES = (
    "Housing Allowance",
    "Conveyance Allowance",
    "Medical Allowance",
    "Annual Passage Allowance",
    "Overtime Allowance",
    "Other Allowances",
    "Leave Encashment",
)
STANDARD = "UAE Standard"
ADCB = "ADCB PROCash"
NET_PAY = "Net Pay"
ROUNDED_TOTAL = "Rounded Total"
CENT = Decimal("0.01")
ZERO = Decimal("0.00")


class SifError(ValueError):
    """A value cannot be represented safely in the SIF."""


def digits(value, length, label, *, pad=False):
    value = (value or "").strip()
    size = "{1," + str(length) + "}" if pad else "{" + str(length) + "}"
    if not re.fullmatch("[0-9]" + size, value):
        expected = f"1 to {length}" if pad else str(length)
        raise SifError(f"{label} must contain {expected} digits.")
    return value.zfill(length)


def account(value, label, *, iban_only=False, profile=STANDARD):
    value = re.sub(r"\s+", "", value or "").upper()
    if iban_only or value.startswith("AE"):
        if not re.fullmatch(r"AE[0-9]{21}", value):
            raise SifError(f"{label} must be a 23-character UAE IBAN.")
        check_digits = int(value[4:] + "1014" + value[2:4])
        if check_digits % 97 != 1:
            raise SifError(f"{label} has invalid UAE IBAN check digits.")
    elif not re.fullmatch(r"[A-Z0-9]{1,23}", value):
        raise SifError(f"{label} must be an alphanumeric WPS account or payroll card number of up to 23 characters.")
    if profile == ADCB and value.isdigit():
        return value.zfill(23)
    return value


def employer_reference(value, profile):
    if profile == ADCB:
        return account(value, "Employer Funding IBAN", iban_only=True)
    if profile != STANDARD:
        raise SifError("Choose a supported SIF format in UAE WPS Settings.")
    value = (value or "").strip()
    if not re.fullmatch(r"[a-zA-Z0-9 _-]{0,35}", value):
        raise SifError("Employer Reference allows up to 35 letters, digits, spaces, hyphens, or underscores.")
    return value


def money(value):
    amount = Decimal(str(value if value is not None else 0))
    if not amount.is_finite() or amount < 0 or amount >= Decimal("1000000000000"):
        raise SifError("Salary amounts must be non-negative and fit in 15 characters including decimals.")
    rounded = amount.quantize(CENT, rounding=ROUND_HALF_UP)
    if len(f"{rounded:.2f}") > 15:
        raise SifError("Rounded salary amount exceeds the SIF field length.")
    return rounded or ZERO


def leave_days(value, period_days):
    amount = Decimal(str(value or 0))
    if not amount.is_finite() or not 0 <= amount <= period_days:
        raise SifError("Unpaid leave must be between zero and the number of days in the pay period.")
    if amount != amount.quantize(CENT):
        raise SifError("Unpaid leave must be recorded with no more than two decimal places.")
    text = format(amount.normalize(), "f") if amount else "0"
    if len(text) > 4:
        raise SifError("Unpaid leave does not fit in the four-character SIF field.")
    return text


def variable_amounts(earnings, payout, mappings):
    amounts = dict.fromkeys(CATEGORIES, ZERO)
    for earning in earnings:
        mapping = mappings.get(earning.salary_component)
        if not mapping or earning.statistical_component or earning.do_not_include_in_total:
            continue
        amount = Decimal(str(earning.amount or 0))
        if mapping.additional_salary_only:
            if not earning.additional_salary or earning.is_recurring_additional_salary:
                continue
            additional = earning.get("additional_amount")
            if additional is None:
                additional = amount - Decimal(str(earning.default_amount or 0))
            amount = min(amount, max(ZERO, Decimal(str(additional))))
        amounts[mapping.evp_category] += amount

    amounts = [money(max(ZERO, amount)) for amount in amounts.values()]
    total = sum(amounts)
    if total <= payout:
        return amounts

    # Allocate the remaining net payout proportionally when deductions consume fixed pay.
    allocated = []
    cumulative = previous = ZERO
    for amount in amounts:
        cumulative += amount
        paid = money(payout * cumulative / total)
        allocated.append(paid - previous)
        previous = paid
    return allocated


def employee_rows(person, agent, payment_account, start, end, payout, amounts, unpaid_leave, emit_evp):
    days = (end - start).days + 1
    if not 1 <= days <= 9999:
        raise SifError("Salary Slip dates must define a valid calendar pay period.")
    variable = sum(amounts)
    yield [
        "EDR", person, agent, payment_account, start.isoformat(), end.isoformat(), str(days),
        f"{payout - variable:.2f}", f"{variable:.2f}", leave_days(unpaid_leave, days),
    ]
    if variable and emit_evp:
        yield ["EVP", person, agent, *(f"{amount:.2f}" for amount in amounts)]


def render(rows, *, employer, routing, created, period_end, count, total, reference):
    summary = [
        "SCR", employer, routing, created.strftime("%Y-%m-%d"), created.strftime("%H%M"),
        period_end.strftime("%m%Y"), str(count), f"{money(total):.2f}", "AED", reference,
    ]
    return {
        "filename": f"{employer}{created:%y%m%d%H%M%S}.SIF",
        "content": "\r\n".join(",".join(row) for row in [*rows, summary]) + "\r\n",
    }
