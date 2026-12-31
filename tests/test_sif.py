from collections import UserDict
from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest import TestCase

from frappe_uae_wps.sif import (
    ADCB,
    CATEGORIES,
    STANDARD,
    SifError,
    account,
    digits,
    employee_rows,
    employer_reference,
    leave_days,
    money,
    render,
    variable_amounts,
)


class Detail(UserDict):
    def __getattr__(self, name):
        return self.get(name)


class TestSif(TestCase):
    def test_ids_and_payment_destination(self):
        self.assertEqual(digits("123", 13, "Establishment", pad=True), "0000000000123")
        self.assertEqual(digits("012345678", 9, "Agent"), "012345678")
        with self.assertRaises(SifError):
            digits("٠١٢٣٤٥٦٧٨", 9, "Agent")
        self.assertEqual(account("ae07 0331 2345 6789 0123 456", "IBAN"), "AE070331234567890123456")
        self.assertEqual(account("000123456", "Card"), "000123456")
        self.assertEqual(account("000123456", "Card", profile=ADCB), "00000000000000000123456")
        with self.assertRaises(SifError):
            account("AE080331234567890123456", "IBAN")

    def test_evp_allocation_and_export(self):
        mappings = {
            "Overtime": SimpleNamespace(evp_category=CATEGORIES[4], additional_salary_only=False),
            "Bonus": SimpleNamespace(evp_category=CATEGORIES[5], additional_salary_only=True),
        }
        earnings = [
            Detail(salary_component="Overtime", amount=200),
            Detail(salary_component="Bonus", amount=850, additional_amount=100, additional_salary="AS-1"),
            Detail(salary_component="Bonus", amount=200, additional_salary="AS-2", is_recurring_additional_salary=1),
            Detail(salary_component="Overtime", amount=999, statistical_component=1),
        ]
        amounts = variable_amounts(earnings, money("110.00"), mappings)
        self.assertEqual(amounts[4:6], [Decimal("73.33"), Decimal("36.67")])
        start, end = date(2026, 12, 1), date(2026, 12, 31)
        rows = list(employee_rows(
            "01234567890123", "012345678", "000123456", start, end, money("110"), amounts, 0.5, True
        ))
        file = render(
            rows, employer="0000000000123", routing="876543210", created=datetime(2026, 12, 31, 11, 5, 59),
            period_end=end, count=1, total=Decimal("110.00"), reference="Payroll Dec",
        )
        self.assertEqual(file["filename"], "0000000000123261231110559.SIF")
        self.assertEqual(
            file["content"],
            "EDR,01234567890123,012345678,000123456,2026-12-01,2026-12-31,31,0.00,110.00,0.5\r\n"
            "EVP,01234567890123,012345678,0.00,0.00,0.00,0.00,73.33,36.67,0.00\r\n"
            "SCR,0000000000123,876543210,2026-12-31,1105,122026,1,110.00,AED,Payroll Dec\r\n",
        )
        self.assertEqual(len(list(employee_rows(
            "01234567890123", "012345678", "000123456", start, end, money("110"), amounts, 0.5, False
        ))), 1)

    def test_format_specific_reference(self):
        self.assertEqual(employer_reference("Payroll 12", STANDARD), "Payroll 12")
        self.assertEqual(employer_reference("AE070331234567890123456", ADCB), "AE070331234567890123456")
        for value, profile in [("", ADCB), ("January, payroll", STANDARD), ("foo\nSCR", STANDARD)]:
            with self.subTest(value=value, profile=profile), self.assertRaises(SifError):
                employer_reference(value, profile)

    def test_invalid_leave_and_pay(self):
        self.assertEqual(leave_days(10.5, 30), "10.5")
        for leave in (-1, 31, 0.333, 10.25):
            with self.subTest(leave=leave), self.assertRaises(SifError):
                leave_days(leave, 30)
        for payout in ("NaN", "-1", "999999999999.999"):
            with self.subTest(payout=payout), self.assertRaises(SifError):
                money(payout)
