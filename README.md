# Frappe UAE WPS

Export UAE Wages Protection System Salary Information Files (SIF) from submitted Frappe HR payroll.

## Install

Use `version-15` or `version-16` to match your Frappe, ERPNext, and HRMS versions. Run from your bench directory with GitHub access to this repository.

```sh
bench get-app --branch version-15 https://github.com/MohammedNumair/frappe_uae_wps.git
bench --site your-site install-app frappe_uae_wps
bench --site your-site migrate
bench restart
```

## Configure

1. **Company → UAE WPS** — Enter the MOHRE Establishment Number and the employer's 9-digit WPS routing code. The export pads the establishment number to 13 digits.
2. **Employee → UAE WPS** — Enter the 14-digit MOHRE Personal Number and the receiving agent's 9-digit WPS routing code. The export uses the payment account override, then Employee IBAN, then Bank Account No. Select **Exclude from UAE WPS Export** for employees paid outside the file.
3. **UAE WPS Settings** — As a System Manager, create one record per company. Select **UAE Standard** with an optional employer reference or **ADCB PROCash** with the company's ADCB funding IBAN. For ADCB, select **Include EVP Breakdown** if your upload workflow uses EVP rows. Choose **Net Pay** or **Rounded Total** to match your payment run.
4. **Variable Pay Mappings** — Map the earning components that count as variable pay. Use **One-off Additional Salary Only** when only a non-recurring addition should count. Unmapped pay is treated as fixed pay.
5. Select **Enable SIF Export** and save.

EVP columns D–J contain Housing Allowance, Conveyance Allowance, Medical Allowance, Annual Passage Allowance, Overtime Allowance, Other Allowances, and Leave Encashment, in that order. You can enter mapping rows in any order.

## Export

1. Submit the AED **Payroll Entry** and its **Salary Slips**.
2. Select **Download UAE WPS SIF** on the Payroll Entry. The export requires an HR Manager, Accounts Manager, or System Manager role and read access to the payroll records.
3. Reconcile the employee count and total payout before uploading the `.SIF` to your WPS agent's portal.

[UAE Standard format guide](https://www.emiratesislamic.ae/-/media/ei/pdfs/Business-Online/Salary-and-utility-payments/EI_businessONLINE_Salary_WPS_File_Creation_User_Guide.pdf) · [ADCB PROCash format guide](https://www.adcb.com/en/multimedia/pdfs/2026/september/wps-file-creation-guide-en.pdf) · [ADCB EVP guide](https://www.adcb.com/en/multimedia/pdfs/2026/september/wps-file-creation-with-evp-en.pdf)

## Contributing

1. Select **Fork** on GitHub and clone your fork locally.
2. Create a branch from `version-15` or `version-16`, depending on the Frappe version your change targets.
3. Make your changes and run `python -m unittest discover -s tests` from the repository root. For changes to payroll exports or configuration, also test on a development site using sample payroll data.
4. Commit your changes and push your branch to your fork.
5. Open a pull request on GitHub. Set the base to the matching branch in `MohammedNumair/frappe_uae_wps` and the compare branch to your fork's branch. Describe what changed, how you tested it, and link any related issue.

## License

Frappe UAE WPS is released under the [MIT License](LICENSE).
