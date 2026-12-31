# Frappe UAE WPS

Frappe UAE WPS exports UAE Wages Protection System Salary Information Files (SIF) from submitted Frappe HR Payroll Entries. Set up each company's funding details and salary component mappings in Desk. The ERPNext company, routing codes, employee accounts, and salary components come from the site.

## Installation

Use the branch that matches the major version of **Frappe Framework, ERPNext, and Frappe HR (HRMS)** on your bench.

| Stack | App branch |
| --- | --- |
| Frappe, ERPNext and HRMS v15 | `version-15` |
| Frappe, ERPNext and HRMS v16 | `version-16` |

Run from the bench directory. Replace `your-site` with your site name and use a GitHub login with access to the repository.

```sh
bench get-app --branch version-15 https://github.com/MohammedNumair/frappe_uae_wps.git
bench --site your-site install-app frappe_uae_wps
bench --site your-site migrate
bench restart
```

For v16, use `--branch version-16` in the first command. For an existing install, switch the app to the matching branch as part of your bench upgrade and migrate the site.

## Configure in Desk

1. In **Company → UAE WPS**, enter the **MOHRE Establishment Number** and **Employer WPS Routing Code** assigned to your company. The 1–13 digit establishment number is padded to 13 digits in the export. Use the 9-digit CBUAE routing code supplied by the employer's funding bank or agent.
2. In **Employee → UAE WPS**, enter the **MOHRE Personal Number** from the labour card (14 digits) and the 9-digit **Employee WPS Routing Code** supplied by the receiving bank or payroll card provider. The export uses **WPS Payment Account Override** first, then **IBAN**, then **Bank Account No**. The override supports UAE IBANs and agent-issued alphanumeric account or payroll card numbers. The ADCB format left-pads numeric account identifiers to 23 digits. Employee WPS fields can be edited by users with Employee write access and the System Manager, HR Manager, HR User, or Accounts Manager role. Use **Exclude from UAE WPS Export** for employees paid outside this company's WPS file. This option affects only the SIF.
3. As a **System Manager**, search for **UAE WPS Settings** in Desk, create one record for the company, and select the bank format.

   | Format | SCR final field | Variable pay |
   | --- | --- | --- |
   | UAE Standard | Optional employer reference, up to 35 characters | An EVP row follows each EDR with positive variable pay |
   | ADCB PROCash | Required ADCB funding IBAN | EDR includes the variable total. Enable **Include EVP Breakdown** when your ADCB upload workflow accepts detailed EVP rows. |

4. Choose the **Payout Basis** that matches your payment run. **Net Pay** is the default. **Rounded Total** uses the saved rounded amount on each Salary Slip and requires rounded totals to be enabled in Payroll Settings.
5. Under **Variable Pay Mappings**, map the Salary Components that your payroll treats as variable to the bank's EVP categories. For example, map your overtime earning to **Overtime Allowance** and your bonus earning to **Other Allowances**. Use **One-off Additional Salary Only** when the variable portion is the increase from a non-recurring Additional Salary on an otherwise fixed component. Unmapped eligible pay falls into fixed pay. Deductions reduce fixed pay first. If they exceed fixed pay, the remaining payout is allocated across the positive variable amounts proportionally, to the cent.
   When the SIF includes an EVP row, columns D–J contain Housing Allowance, Conveyance Allowance, Medical Allowance, Annual Passage Allowance, Overtime Allowance, Other Allowances, and Leave Encashment, in that order. Enter the mapping rows in any order.

6. Select **Enable SIF Export** and save. Create a separate settings record for each WPS company.

### Existing Craft HR sites

Copy the Company **Employer MOL ID** (`unique_id`) and **Employer Bank Routing Code** (`bank_code`) into the new Company fields. Copy the Employee **Employee Unique ID** (`unique_id`) and **Employee Bank Routing Code** (`agent_id`) into the new Employee fields. Use **Data Import** for bulk updates and preserve identifier columns as text so leading zeros survive. Check the destination fallback if your Employee has both an IBAN and a Bank Account No. Recreate the WPS variable-pay mappings from Craft HR Settings for each company.

The standalone app uses its own fields and export action. On a site that still runs Craft HR, use **Download UAE WPS SIF** for the standalone export.

## Export payroll

1. Submit the **Payroll Entry** in AED. Create and submit its **Salary Slips**.
2. Open the Payroll Entry and select **Download UAE WPS SIF**. HR Managers, Accounts Managers, and System Managers need read access to the Payroll Entry, Company, UAE WPS Settings, and the underlying payroll records.
3. Reconcile the record count and SCR amount against the eligible payroll payout, then upload the file through the WPS agent's portal. The app produces a file for manual submission. It leaves the payroll documents and accounting entries untouched.

The file contains comma-delimited EDR records, optional EVP breakdowns according to the selected format, and one final SCR with the employee count and the sum of the exported payouts. The filename uses the establishment ID followed by the creation date and time in UAE local time (`YYMMDDHHMMSS`) and the uppercase `.SIF` extension. The SCR salary month comes from the Payroll Entry end date. EDR periods and unpaid leave come from each Salary Slip. Explicitly excluded employees, withheld salaries, cancelled slips, and zero payouts are outside the export. Missing or draft slips for payable employees, duplicate IDs, and invalid WPS details block partial exports.

Validate a sample in your bank's test or verification workflow before your first live upload. Agent portals may apply rules for payroll-card identifiers, leave precision, EVP submission, file signing, or encryption.

## Development

```sh
python -m unittest discover -s tests -v
```

## Format references

- [MOHRE Wages Protection System guidance](https://www.mohre.gov.ae/en/guidance-and-awareness-portal-new/wages-protection-system.aspx)
- [Emirates Islamic Salary WPS File Creation Guide](https://www.emiratesislamic.ae/-/media/ei/pdfs/Business-Online/Salary-and-utility-payments/EI_businessONLINE_Salary_WPS_File_Creation_User_Guide.pdf)
- [ADCB PROCash WPS File Creation Guide](https://www.adcb.com/en/multimedia/pdfs/2026/september/wps-file-creation-guide-en.pdf)
- [ADCB PROCash WPS File Creation Guide with EVP Details](https://www.adcb.com/en/multimedia/pdfs/2026/september/wps-file-creation-with-evp-en.pdf)
