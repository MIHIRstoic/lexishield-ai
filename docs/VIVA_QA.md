# LexiShield AI — Viva Questions and Answers

1. **Why 10 categories instead of 15?**
   The project report's Table 4.3 defines 10 practical contract categories, excluding broad overlap and preserving explainable, report-aligned classification.

2. **Why `S = 1 - ∏(1 - wᵢ)` instead of a weighted sum?**
   It combines rule weights without simple double counting, gives diminishing returns, and remains bounded between 0 and 1.

3. **Why three bands at 0.30 and 0.60?**
   The report uses Low, Medium, and High bands. They are separated at `0.30` and `0.60` to provide a simple, consistent interpretation of clause and document scores.

4. **How is the document score computed?**
   It is the severity-weighted mean of clause scores. Liability, indemnity, and termination clauses receive 2.0 importance, with the result kept on the 0–1 scale.

5. **Why TF-IDF + Logistic Regression instead of an LLM?**
   It is explainable, lightweight, offline, low-cost, fast, and keeps contract text in the local or deployed application environment.

6. **What is the classifier accuracy?**
   The honest measured result is 0.53 macro F1 and 0.53 accuracy with cross-validation on 120 labelled clauses. It is a focused baseline, not a production-grade legal model.

7. **How many labelled clauses were used?**
   Approximately 150 for development, with 120 examples committed in `training_data.py` and used for the measured cross-validation result.

8. **What happens with a scanned PDF?**
   If no extractable text is present, the API explicitly reports that the PDF contains no extractable text. OCR is future work.

9. **What happens when clause confidence is below 0.25?**
   The clause is classified as `Other / Needs review`; the domain gate remains separate at `0.35`.

10. **Why store rules in JSON rather than code?**
    A domain expert can edit weights and findings without retraining or deploying source-code changes. Acceptance test TC-11 verifies live rule-weight changes.

11. **What are the current limits?**
    The system is English-only, analyzes clauses independently, does not perform cross-clause reasoning, has limited OCR support, and is not legal advice.

12. **Why SQLite locally and PostgreSQL in production?**
    SQLite requires no extra service and is ideal for local development and tests. PostgreSQL provides the managed production database and concurrent persistence on Neon.

13. **Why is rate limiting used?**
    It protects the demo API from excessive uploads and resource use. It remains active with 100 uploads per IP per hour.

14. **Why is login mocked?**
    The project is a presentation demo and mock login provides a stable, no-credential UX. Authentication is not intended to demonstrate enterprise identity security.

15. **How do you know the app matches the report?**
    TC-1 through TC-11 and `docs/TRACEABILITY.md` map report requirements to implementation modules and passing tests.

16. **What does the `high` confidence threshold mean?**
    It does not mean legal certainty. It is the model confidence or risk-band input used by the classifier and rules; low-confidence clauses go to review.

17. **Can the system identify missing protections?**
    Yes. The pipeline derives missing protections for liability, indemnity, confidentiality, termination, payment, and other report categories where applicable.

18. **What happens to temporary uploaded files?**
    Temporary files are deleted after successful analysis; the database retains report metadata and clause text, not the original upload file.

19. **What would you add with another month?**
    OCR for scanned PDFs, LEGAL-BERT fine-tuning, party-aware scoring, and cross-clause conflict detection.

20. **What is the system not claiming?**
    It is a decision-support prototype. It does not replace a lawyer, guarantee legal correctness, or provide jurisdiction-specific legal advice.
