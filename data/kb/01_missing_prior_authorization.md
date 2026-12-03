# Missing Prior Authorization

**Category:** Missing Authorization
**Common Denial Codes:** CARC 197, RARC N30, CO-197

## Root Cause
The payer requires prior authorization (precertification or pre-approval) before the scheduled service, procedure, or imaging study is performed. The claim was submitted without an approved authorization number on file, or the authorization number on the claim does not match the payer's records (e.g., expired date range or wrong CPT code).

## Generic Next-Step Guidance
1. Verify whether prior authorization was actually obtained before the date of service in the EHR or payer portal.
2. If an authorization exists, submit a corrected claim or reconsideration request with the valid authorization number in Box 23 (CMS-1500) or Loop 2300 REF*G1 (837P/837I).
3. If no authorization was obtained, check the payer's retro-authorization policy and submit clinical documentation supporting medical urgency within the retro-auth window.
4. If the service was emergent, appeal with emergency department records demonstrating that prior authorization could not be obtained.
