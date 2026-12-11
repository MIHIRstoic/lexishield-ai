# LexiShield AI Frozen Contracts

## 5.1 Database

```text
contracts(id, filename, contract_type?, domain?, domain_confidence?, page_count?,
          upload_date=utcnow(), status="uploaded", overall_score?, classifier_used?)
clauses(id, contract_id→contracts CASCADE, clause_number?, clause_type?, heading?,
        text, page_number?, confidence?, risk_score?, risk_level?)
risks(id, clause_id→clauses CASCADE, risk_type?, risk_level?, reason?, evidence?, recommendation?)
```
Cascade at both levels: `ondelete="CASCADE"` and `cascade="all, delete-orphan"`.

## 5.2 Signatures

```python
run_pipeline(pdf_bytes: bytes, filename: str) -> dict          # aiml.pipeline
screen_domain(text, threshold=0.35) -> dict                     # aiml.domain_screening
classify_contract_type(text, domain) -> dict
score_clause(text, label, confidence) -> ClauseScore            # risk.engine
score_document(clauses) -> DocumentScore
detect_risks(text, category, confidence) -> list[RiskItem]      # risk.rules
risk_level_for(score) -> str ; label_to_category(label) -> RiskCategory
CATEGORIES / BY_KEY / CANDIDATE_LABELS (14, no "other") / OTHER
```
`aiml` may import `risk`. `risk` imports nothing back. Exactly **one** `pipeline(` call site in the repo.

## 5.3 Payloads

**ACCEPTED**
```json
{"status":"Accepted",
 "document":{"filename","page_count","char_count","total_clauses"},
 "domain":{"domain","domain_confidence"},
 "contract_type":{"contract_type","contract_type_confidence"},
 "summary":{"overall_score","risk_level","tier_counts":{"critical","high","medium","low"},"top_risks":[]},
 "clauses":[{"clause_id","clause_number","heading","text","page_number",
             "category":{"key","label","level"},"confidence","risk_score","risk_level",
             "explanation","signals":[],"alternatives":[],"risks":[
               {"risk_type","risk_level","evidence","reason","recommendation"}]}],
 "meta":{"classifier_used","confidence_threshold","domain_threshold","duration_ms"}}
```
**REJECTED** — HTTP **200**, four keys only
```json
{"status":"Rejected","domain":"...","domain_confidence":0.21,"reason":"Document does not belong to a supported legal domain."}
```
**Non-PDF on `/analyze`** — HTTP 400, `detail` is a **dict**
```json
{"detail":{"error":"Invalid file type.","expected":"application/pdf","received":"text/plain"}}
```
**Report** = contract row + `clauses[]`, each with `risks[]`.

## 5.4 Exact strings and numbers

`classifier_used` = `keyword-fallback` | `zero-shot (facebook/bart-large-mnli)` · risk levels lowercase `low|medium|high|critical` · tiers `76/51/26/0` · weights `0.25/0.5/0.75/1.0` · score = `weight × confidence × 100` (1 dp) · document = severity-weighted mean **+4.0** if any CRITICAL · ids `clause_001`… dense, 3-padded · domain gate `0.35` · clause gate `0.25` · snippet **120** chars · 404s `Contract with id=<id> not found.` / `Clause with id=<id> not found.` / `Risk with id=<id> not found.` · footer `© 2026 LexiShield AI • Final Year Project Demo` · mock user `Alex Rivera` / `alex.rivera@legaltech.io` / `mock_token_2026`.

## 5.5 The 15 categories — verbatim, quirks included

| key | label | level | keywords | explanation |
|---|---|---|---|---|
| limitation_of_liability | Limitation of Liability | CRITICAL | liability cap, cap on liability, maximum liability, capped at, aggregate liability, total liability, shall not exceed, limitation of liability, limit liabilities, no liability, waive, waiver of liability, indirect damages, consequential, incidental damages, special damages | Caps or excludes damages; a low/zero cap exposes the customer to uncapped financial risk. |
| indemnification | Indemnification | HIGH | indemnify, indemnification, hold harmless, defend, indemnified, indemnifying party, third party, claim arising, losses, damages, liability arising out of | Obligates one party to cover the other's losses/claims; broad or one-sided clauses create material risk. |
| termination | Termination | MEDIUM | terminate, termination, terminate for cause, termination for, notice period, right to terminate, termination fee, without cause, material breach, cure period, 90 days, 30 days | Defines exit rights; for-cause-only or long notice periods can trap a customer in a bad contract. |
| confidentiality | Confidentiality | MEDIUM | confidential, confidentiality, non-disclosure, nda, trade secret, proprietary, disclosure, non-discloser, exclusions, publicly known, permitted disclosure | Restricts information use/share; overbroad or non-reciprocal terms may restrict the customer's own operations. |
| data_protection | Data Protection & Privacy | CRITICAL | gdpr, ccpa, data protection, personal data, privacy, data controller, data processor, data subject, breach, notification, subprocessor, sub-processing, data transfer, consent, retention, right to deletion, right to be forgotten | Regulates handling of personal data; non-compliant processor/controller terms carry large regulatory fines. |
| force_majeure | Force Majeure | MEDIUM | force majeure, act of god, events beyond, not liable, delay, failure to perform, government action, pandemic, unforeseeable, reasonable efforts | Suspends performance on unforeseeable events; overbroad carve-outs can excuse non-performance entirely. |
| governing_law_jurisdiction | Governing Law & Jurisdiction | HIGH | governing law, jurisdiction, venue, laws of, courts of, dispute, arbitration, arbitrate, arbitration, exclusive, applicable law, law governs, forum, choice of law | Picks the legal system; foreign/unfriendly jurisdictions raise cost and uncertainty for the customer. |
| payment_terms | Payment Terms | HIGH | payment, fee, fees, invoice, billing, due, payable, price, pricing, taxes, vat, sales tax, auto-renew, renewal, automatic, subscription, term, annual | Sets price and payment obligations; hidden fees, auto-renewal, or vendor-friendly terms increase cost risk. |
| intellectual_property | Intellectual Property | HIGH | intellectual property, ip, patent, trademark, copyright, licen, license, right to use, ownership, derivative, infringement, infringe, reserved, all rights reserved | Defines IP ownership/licensing; vendor retaining ownership of customer improvements is a risk. |
| non_compete | Non-Compete / Restrictive Use | CRITICAL | non-compete, noncompete, non-solicitation, nonsolicit, restricted, exclusivity, exclusive, compete, solicits, customers, prospects, employees | Restricts post-relationship activity; broad non-competes/non-solicits can paralyze a customer's business. |
| warranty | Warranty Disclaimer | HIGH | warranty, warranties, disclaim, as is, as-is, merchantability, fitness for, non-infringement, no warranty, expressly disclaimed, warranted | Disclaims promises about the product; disclaimed essential warranties leave the customer with little recourse. |
| assignment | Assignment | MEDIUM | assign, assignment, delegate, transfer, sublicense, subcontract, consents, prior written consent, change of control | Restricts transfer of rights; prohibitions on assignment limit flexibility in corporate transactions. |
| severability | Severability | LOW | severable, severability, invalid, unenforceable, remainder | Fallback that saves the rest of the agreement if one provision is struck down; low inherent risk. |
| entire_agreement | Entire Agreement | LOW | entire agreement, whole agreement, supersedes, merging, merger, in entire, this agreement constitutes | States the contract is the complete deal; usually benign, but can exclude reliance defenses. |
| other | Other / Unclassified | LOW | *(none)* | No specific risk signal matched; treated as low risk by default. |

Three quirks are load-bearing: `"licen"` is a prefix, `"arbitration"` is duplicated, `"in entire"` exists. They change scores. Do not tidy them.
