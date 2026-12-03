# RAG Evaluation Results

- **Evaluation Mode:** Offline Context-Grounded Mock (no LLM_API_KEY)
- **Test Cases:** 40
- **KB Chunks Indexed:** 40
- **Category Accuracy:** 95.00% (38/40)
- **Retrieval Hit@4:** 97.50% (39/40)
- **Average Latency:** 172.18 ms

## Per-Case Breakdown

| ID | Code | Expected Category | Predicted Category | Cat Match | Hit@4 | Latency |
|---|---|---|---|---|---|---|
| E01 | `CARC 197` | Missing Authorization | Missing Authorization | PASS | PASS | 5797.1 ms |
| E02 | `CO-197` | Missing Authorization | Coding Error | FAIL | PASS | 24.9 ms |
| E03 | `CARC 27` | Eligibility | Eligibility | PASS | PASS | 29.2 ms |
| E04 | `PR-27` | Eligibility | Eligibility | PASS | PASS | 27.0 ms |
| E05 | `CARC 31` | Eligibility | Eligibility | PASS | PASS | 25.8 ms |
| E06 | `CO-31` | Eligibility | Eligibility | PASS | PASS | 28.3 ms |
| E07 | `CARC 18` | Duplicate Claim | Duplicate Claim | PASS | PASS | 27.6 ms |
| E08 | `OA-18` | Duplicate Claim | Duplicate Claim | PASS | PASS | 27.4 ms |
| E09 | `CARC 29` | Timely Filing | Timely Filing | PASS | PASS | 29.4 ms |
| E10 | `CO-29` | Timely Filing | Timely Filing | PASS | PASS | 22.0 ms |
| E11 | `CARC 50` | Medical Necessity | Medical Necessity | PASS | PASS | 28.2 ms |
| E12 | `CO-50` | Medical Necessity | Medical Necessity | PASS | PASS | 32.1 ms |
| E13 | `CARC 4` | Coding Error | Coding Error | PASS | PASS | 32.4 ms |
| E14 | `CO-4` | Coding Error | Coding Error | PASS | PASS | 29.8 ms |
| E15 | `CARC 97` | Coding Error | Coding Error | PASS | PASS | 27.4 ms |
| E16 | `RARC M15` | Coding Error | Coding Error | PASS | PASS | 27.3 ms |
| E17 | `CARC 16` | Incomplete Claim | Incomplete Claim | PASS | PASS | 22.2 ms |
| E18 | `CO-16` | Incomplete Claim | Incomplete Claim | PASS | PASS | 23.4 ms |
| E19 | `CARC 96` | Non-Covered Service | Non-Covered Service | PASS | PASS | 20.8 ms |
| E20 | `PR-96` | Non-Covered Service | Non-Covered Service | PASS | PASS | 26.6 ms |
| E21 | `CARC 22` | Coordination of Benefits | Frequency / Benefit Limit | FAIL | FAIL | 24.1 ms |
| E22 | `CO-22` | Coordination of Benefits | Coordination of Benefits | PASS | PASS | 30.3 ms |
| E23 | `CARC 11` | Coding Error | Coding Error | PASS | PASS | 33.2 ms |
| E24 | `CO-11` | Coding Error | Coding Error | PASS | PASS | 31.8 ms |
| E25 | `CARC 242` | Network / Referral | Network / Referral | PASS | PASS | 21.8 ms |
| E26 | `CARC 288` | Network / Referral | Network / Referral | PASS | PASS | 22.3 ms |
| E27 | `CARC 119` | Frequency / Benefit Limit | Frequency / Benefit Limit | PASS | PASS | 28.1 ms |
| E28 | `PR-119` | Frequency / Benefit Limit | Frequency / Benefit Limit | PASS | PASS | 37.0 ms |
| E29 | `CARC 5` | Coding Error | Coding Error | PASS | PASS | 37.6 ms |
| E30 | `CO-5` | Coding Error | Coding Error | PASS | PASS | 38.1 ms |
| E31 | `CARC 55` | Medical Necessity | Medical Necessity | PASS | PASS | 35.9 ms |
| E32 | `CO-55` | Medical Necessity | Medical Necessity | PASS | PASS | 29.4 ms |
| E33 | `CARC 149` | Eligibility | Eligibility | PASS | PASS | 24.9 ms |
| E34 | `PR-149` | Eligibility | Eligibility | PASS | PASS | 29.4 ms |
| E35 | `CARC 185` | Credentialing / Provider | Credentialing / Provider | PASS | PASS | 30.9 ms |
| E36 | `CO-185` | Credentialing / Provider | Credentialing / Provider | PASS | PASS | 28.1 ms |
| E37 | `CARC 151` | Coding Error | Coding Error | PASS | PASS | 28.6 ms |
| E38 | `CO-151` | Coding Error | Coding Error | PASS | PASS | 24.9 ms |
| E39 | `CARC 97` | Coding Error | Coding Error | PASS | PASS | 21.3 ms |
| E40 | `Global Period` | Coding Error | Coding Error | PASS | PASS | 20.5 ms |
