# Missing or Incomplete Claim Information

**Category:** Incomplete Claim
**Common Denial Codes:** CARC 16, RARC M124, RARC N290, CO-16

## Root Cause
The claim lacks required information or contains a billing/submission error that prevents adjudication. Common missing elements include referring provider NPI, onset date, NDC drug code/units, attachment/invoice, or CLIA number for in-office lab tests.

## Generic Next-Step Guidance
1. Read the accompanying Remittance Advice Remark Code (RARC) to identify the exact missing or invalid field.
2. Retrieve the missing data from the EHR, order form, or drug packaging (e.g., 11-digit NDC, referring NPI, or CLIA ID).
3. Update the claim fields and resubmit as a corrected claim or new submission per payer rules.
4. Add a pre-submission scrubber rule to catch the missing field before future claims leave the clearinghouse.
