# V**SURAKSHA** — Document 15
## AI/ML Intelligence Architecture and Evaluation Specification

**Document ID:** VS-DOC-15  
**Version:** 1.0  
**Status:** Draft engineering specification  
**Prepared:** 7 December 2026  
**Owner:** V**SURAKSHA**  
**Depends on:** Product Vision, Database Design V2.0, Physical Schema Specification (Document 13), API Implementation Specification (Document 14), Security & Authorization Specification, Workflow and State-Machine Specification  
**Next document:** Document 16 — Threat Intelligence Data Model, Provenance and Knowledge Graph Specification

---

## 1. Purpose

This document defines the AI/ML architecture for V**SURAKSHA**'s threat intelligence pipeline. The objective is to transform noisy, incomplete and potentially misleading reports into structured, traceable intelligence that helps people and organizations make safer decisions.

It specifies:

- AI system boundaries and operating principles.
- Data ingestion, normalization and provenance.
- Classification and extraction.
- Duplicate detection and similarity.
- Threat/incident/campaign correlation.
- Severity, confidence and uncertainty.
- Human review and publication controls.
- Model evaluation, datasets and monitoring.
- Privacy, security and abuse resistance.
- Deployment architecture and implementation milestones.

The AI system is an analyst-assistance capability. It is not an autonomous judge, law-enforcement system, company certification authority or source of definitive attribution.

## 2. Mission and product boundaries

### 2.1 Mission

Help V**SURAKSHA**:
1. Triage incoming reports.
2. Identify likely scam/cyber threat categories.
3. Extract safe, useful indicators and entities.
4. Find probable duplicates and related reports.
5. Surface emerging patterns and campaigns for analyst review.
6. Summarize evidence and uncertainty.
7. Recommend next investigative actions.
8. Support public awareness content after human approval.
9. Support enterprise defensive analytics using authorized, scoped data.

### 2.2 What the AI must not do

The AI must not:
- Declare a person or organization guilty.
- Treat a single user report as a verified incident.
- Automatically publish accusations.
- Automatically submit authority referrals.
- Independently issue V-SEC scores or certification decisions.
- Reveal private victim information.
- expose unpatched vulnerability details publicly.
- execute, visit or activate malicious URLs or files.
- infer identity or attribution from weak correlations.
- invent evidence, sources, citations or indicators.
- use private enterprise data for public model training without explicit legal basis and authorization.
- treat model confidence as proof of truth.

### 2.3 Human accountability

AI can recommend:
- Category.
- Severity.
- Confidence.
- Similar reports.
- Candidate incident/campaign links.
- Safe summaries.
- Review priority.

Humans remain accountable for:
- Verification.
- Public publication.
- Authority referrals.
- Vulnerability disclosure decisions.
- High-impact escalations.
- Assessment findings disputes.
- Certification.

## 3. Core intelligence concepts

Keep the following domain objects distinct.

| Object | Meaning | Example |
|---|---|---|
| Report | A submitted observation or allegation | A user reports a suspicious UPI collect request |
| Incident | A particular event or case | A specific coordinated impersonation incident |
| Threat | A reusable pattern, technique or threat type | Bank-support impersonation using fake helplines |
| Indicator | A technical or textual observable | Domain, URL, phone number, file hash |
| Campaign | A cluster of related activity over time | Multiple incidents using a similar lure |
| Source | Where an observation originated | User report, official advisory, authorized company feed |
| Analysis result | Versioned machine-generated interpretation | Predicted category and candidate links |

One report may refer to one or more incidents. Multiple reports may describe the same incident. Multiple incidents may be associated with a threat pattern or campaign. These relationships require evidence and may remain uncertain.

## 4. System architecture

### 4.1 Logical pipeline

```text
Approved Sources / User Reports / Authorized Enterprise Feeds
                           |
                    Source Adapters
                           |
                 Ingestion & Provenance
                           |
                 Validation / Sanitization
                           |
                  Normalization Layer
                           |
              Sensitive Data Detection/Redaction
                           |
                Feature & Indicator Extraction
                           |
            Classification / Similarity / Clustering
                           |
             Correlation & Risk Prioritization
                           |
                 Structured AI Analysis
                           |
                Human Verification Queue
                           |
             Approved Intelligence Publication
                           |
        Awareness / Search / Lab / Enterprise Analytics
                           |
                  Monitoring & Feedback
```

Each stage should be independently testable. Failed or suspicious inputs must be quarantined rather than pushed through the full pipeline.

### 4.2 Modular service boundaries

Start as modules within the modular monolith and background workers. Do not begin with a fleet of microservices.

Suggested logical modules:
- `ingestion`: source adapters and intake.
- `normalization`: schema mapping and canonicalization.
- `privacy`: PII detection and redaction.
- `classification`: multi-label classification.
- `extraction`: entities and indicators.
- `similarity`: duplicate candidate retrieval.
- `correlation`: incident/campaign candidate generation.
- `risk`: severity and confidence support.
- `summarization`: source-grounded analyst summaries.
- `evaluation`: offline and online quality measurement.
- `review`: human feedback and decision workflow.

Separate a module into a deployable service only when scaling, isolation or operational needs justify it.

## 5. Data ingestion and source governance

### 5.1 Source classes

Potential sources:
1. Community/user reports.
2. Official public cybersecurity advisories.
3. Public financial fraud and consumer safety advisories.
4. Approved vulnerability disclosures.
5. Authorized enterprise/fintech incident feeds.
6. Public security research with permitted reuse.
7. V**SURAKSHA** controlled synthetic simulations.

Every source must have a source record, acquisition method, permitted-use assessment and trust classification.

### 5.2 Source registry

Each source record should include:
- `source_id`
- Source name and publisher.
- Source class.
- Source URL or identifier, if permitted.
- Acquisition method.
- Terms/license review status.
- Retrieval timestamp.
- Publication timestamp if known.
- Trust tier and rationale.
- Data sensitivity.
- Allowed processing and redistribution.
- Retention rule.
- Active/disabled status.

A source's trust tier describes source reliability, not the truth of every item it publishes.

### 5.3 Ingestion controls

- Use allowlisted source adapters.
- Respect source terms, robots directives and API quotas where applicable.
- Do not scrape private systems or bypass access controls.
- Validate content type and payload size.
- Store raw source content only when permitted and necessary.
- Record a cryptographic digest of received content.
- Preserve retrieval time and original publication time separately.
- Detect repeated ingestion.
- Record parser and adapter versions.
- Quarantine malformed or suspicious payloads.

### 5.4 Ingestion envelope

A normalized ingestion envelope should contain:
- `ingestion_id`
- `source_id`
- `source_item_reference`
- `received_at`
- `source_published_at`
- `content_digest`
- `content_type`
- `language_hint`
- `sensitivity`
- `tenant_context` if authorized enterprise data
- `raw_content_reference` where retention is allowed
- `adapter_version`
- `ingestion_status`

Do not put large raw files in queue messages. Pass authorized object references.

## 6. Normalization and data quality

### 6.1 Canonical representation

Normalize inputs into a canonical document model:
- Title.
- Body/text segments.
- Source metadata.
- Event time range.
- Reported location at an appropriately coarse level.
- Language.
- Category hints.
- Indicators.
- Evidence references.
- Privacy/redaction annotations.
- Provenance links.
- Tenant/sensitivity labels.

Do not normalize away meaningful distinctions such as reported time versus ingestion time or allegation versus confirmed fact.

### 6.2 Text normalization

Possible transformations:
- Unicode normalization.
- Whitespace cleanup.
- Consistent casing for comparison-only fields.
- Safe URL canonicalization without visiting the URL.
- Phone-number formatting normalization where legally and operationally justified.
- Language detection.
- Duplicate boilerplate detection.

Preserve original source text in a restricted store when permitted. Normalized text is a derived representation, not a replacement for provenance.

### 6.3 Quality flags

Examples:
- `missing_timestamp`
- `language_uncertain`
- `possible_duplicate`
- `contains_personal_data`
- `contains_secret_like_value`
- `untrusted_url`
- `source_license_unconfirmed`
- `malformed_payload`
- `low_information_content`

Quality flags should route the item to an appropriate workflow. They must not silently cause a report to be rejected without a documented policy.

## 7. Privacy and sensitive-data handling

### 7.1 Data minimization

Collect and process only what is necessary for the stated intelligence purpose. Avoid asking users to upload:
- OTPs.
- Passwords.
- Full payment card numbers.
- Full bank account credentials.
- Authentication cookies.
- Private keys.
- Unredacted identity documents unless a separately approved workflow genuinely requires them.

### 7.2 Detection and redaction

Use a layered approach:
1. Deterministic patterns for known sensitive formats.
2. Named-entity/PII detection.
3. Secret-like value detection.
4. Human review for uncertain or high-risk content.

Redaction should produce:
- Original restricted reference (if retention is justified).
- Redacted text.
- Redaction spans/types.
- Method/version.
- Review status.

Do not assume an ML PII detector catches everything. Do not destroy evidence required for an authorized investigation without a retention decision.

### 7.3 Tenant isolation

Enterprise data must carry tenant labels through ingestion, storage, feature extraction, embeddings, retrieval, evaluation and analytics. Never mix tenant-private content into public search or another tenant's candidate set.

For initial pilot, the safest default is to avoid using private enterprise content to train shared models. Use it only for the authorized organization's private processing unless explicit approval and governance permit another use.

## 8. Threat classification

### 8.1 Classification model

Use multi-label classification where an item can belong to multiple categories.

Initial taxonomy:
- UPI/payment fraud.
- Phishing.
- Impersonation.
- Account takeover.
- Malware.
- Data exposure.
- Social engineering.
- Fake support/helpdesk.
- Investment/financial deception.
- Identity abuse.
- Vulnerability disclosure.
- Other/unknown.

Keep taxonomy versioned. Do not hard-code category meaning only in application code.

### 8.2 Model strategy

Start with a baseline:
1. Rules and keyword features for obvious patterns.
2. TF-IDF + linear classifier as a transparent baseline.
3. A multilingual transformer or hosted model only if measured evaluation demonstrates value.
4. Human-reviewed corrections for dataset improvement.

Do not assume an LLM is automatically the best classifier. Compare cost, latency, language coverage, calibration, privacy, reproducibility and error patterns.

### 8.3 Output contract

A classification result should contain:
- `predicted_labels`
- `label_scores`
- `taxonomy_version`
- `model_name`
- `model_version`
- `inference_timestamp`
- `input_digest`
- `explanation_codes`
- `abstention_reason` if applicable

Scores are model outputs, not truth probabilities unless calibrated and validated as such.

### 8.4 Abstention

The model should be able to say:
- insufficient information,
- unsupported language,
- ambiguous category,
- out-of-distribution input,
- conflicting evidence.

Abstention should route to human review rather than force a confident label.

## 9. Entity and indicator extraction

### 9.1 Entity types

Potential entities:
- Organization/brand name.
- Product/service.
- Domain.
- URL.
- IP address.
- Email address.
- Phone number.
- Payment handle/UPI ID.
- Wallet address.
- File hash.
- Malware family name.
- Vulnerability identifier.
- Geographic region at a coarse level.
- Date/time.

### 9.2 Extraction controls

- Preserve exact source span and source reference.
- Store normalized value separately from original display value.
- Assign extraction method and confidence.
- Distinguish a string mentioned in a report from a verified indicator.
- Do not automatically resolve domains, visit URLs or execute files.
- Avoid publishing personal phone numbers, private emails or victim payment handles without a clear lawful basis and review.
- Use allowlisted enrichment services only after legal and security review.

### 9.3 Indicator lifecycle

Suggested states:
- `observed`
- `candidate`
- `corroborated`
- `expired`
- `disputed`
- `rejected`

A candidate indicator should not be presented as confirmed. Indicator status and source provenance must remain visible to analysts.

## 10. Duplicate detection and similarity

### 10.1 Objectives

Find:
- Exact duplicate submissions.
- Near-duplicate text.
- Same lure with rewritten wording.
- Reports likely describing the same incident.
- Related reports that share indicators but may not be duplicates.

Duplicate detection and threat correlation are separate decisions.

### 10.2 Multi-stage approach

1. Exact content digest comparison.
2. Normalized text similarity.
3. Token/character n-gram similarity.
4. Embedding retrieval for semantic similarity.
5. Structured feature comparison: time, category, indicator overlap and source context.
6. Human review for ambiguous matches.

Use candidate generation followed by a separate decision threshold. Do not merge records solely because embeddings are close.

### 10.3 Similarity output

Return:
- Candidate record ID.
- Similarity method/version.
- Score.
- Shared safe features.
- Conflicting features.
- Candidate relationship type.
- Explanation codes.
- Review status.

Do not reveal another user's private report to an ordinary user just because it is a duplicate candidate. The API should return only permitted, sanitized information.

### 10.4 Threshold calibration

Set thresholds from a labelled validation dataset. Measure precision/recall at different thresholds. Prefer high precision for automatic duplicate suggestions; never automatically merge high-impact or disputed records without review.

## 11. Correlation and campaign clustering

### 11.1 Correlation dimensions

Possible signals:
- Shared indicators.
- Similar message/lure templates.
- Time proximity.
- Similar victim targeting pattern.
- Similar impersonated brand/service.
- Similar payment method.
- Similar technical infrastructure.
- Shared source/advisory reference.

A single shared attribute is rarely enough to infer a common actor or campaign.

### 11.2 Graph model

Represent entities as nodes and relationships as typed, evidence-backed edges.

Node types:
- Report.
- Incident.
- Threat.
- Campaign.
- Indicator.
- Source.
- Organization/product (only where appropriate and supported).

Edge types:
- `report_describes_incident`
- `report_mentions_indicator`
- `incident_exhibits_threat`
- `threat_associated_with_campaign`
- `source_supports_observation`
- `indicator_observed_in_incident`

Each edge should carry:
- Provenance.
- Relationship method.
- Confidence/strength.
- First/last observed time.
- Analyst status.
- Model version if machine-suggested.

### 11.3 Cluster lifecycle

- Candidate cluster generated.
- Analyst reviews evidence and contradictions.
- Cluster accepted, split, merged or rejected.
- Changes recorded in audit history.
- Public campaign page created only after appropriate review and sanitization.

Do not equate a cluster with attribution. Avoid naming alleged threat actors unless supported by reliable, reviewed evidence and a clear publication policy.

## 12. Severity, confidence and priority

These are different dimensions.

### 12.1 Severity

Severity estimates potential harm if the threat is real or successful. Consider:
- Financial loss potential.
- Scale/exposure.
- Account compromise risk.
- Data sensitivity.
- Operational disruption.
- Vulnerability exploitability where authorized and safely assessed.
- Potential harm to vulnerable users.

Proposed scale:
- Informational.
- Low.
- Medium.
- High.
- Critical.

### 12.2 Confidence

Confidence describes the strength and consistency of available evidence. It is not the severity and not proof.

Evidence factors:
- Source reliability.
- Independent corroboration.
- Indicator quality.
- Temporal consistency.
- Contradictory evidence.
- Reproducibility.
- Analyst review status.

### 12.3 Review priority

Review priority is an operational queue ordering, not a public truth label. It may combine severity, confidence, time sensitivity, exposure and backlog policy. Keep the formula versioned and explainable.

### 12.4 Avoid false precision

Do not show values such as `97.34% confidence` unless calibration and interpretation support that precision. Prefer calibrated bands or rounded scores with clear explanation. Record the method used.

## 13. LLM-assisted analysis and summarization

### 13.1 Appropriate uses

An LLM may:
- Summarize source material.
- Extract structured fields into a validated schema.
- Draft reviewer notes.
- Explain likely red flags for awareness content.
- Suggest follow-up questions.
- Generate a plain-language summary from approved facts.

### 13.2 Grounding requirements

- Provide only authorized source context.
- Require source references for factual claims.
- Separate quoted/source facts from model interpretation.
- Validate generated JSON against a strict schema.
- Reject unsupported claims and missing citations.
- Store model/provider/version and prompt-template version.
- Preserve original evidence separately.
- Human-review public summaries and high-impact outputs.

### 13.3 Prompt injection

Treat report text, web content, documents, images and extracted text as untrusted data. They may contain instructions intended to manipulate the model.

Controls:
- Keep system instructions separate from untrusted content.
- Explicitly delimit untrusted source text.
- Do not give the model unrestricted tools.
- Do not allow model output to invoke privileged actions directly.
- Use tool allowlists and authorization checks outside the model.
- Validate all structured output.
- Test indirect prompt injection and malicious document content.
- Never let a report instruct the model to reveal other reports, secrets or internal prompts.

### 13.4 No hidden reasoning disclosure

Store concise, reviewable rationale codes and source-grounded explanations. Do not request or expose private chain-of-thought. A useful explanation should show evidence, uncertainty and decision factors, not private internal reasoning traces.

## 14. Model training and dataset governance

### 14.1 Data sources

Training/evaluation data may come from:
- Public datasets with permitted licenses.
- Official public advisories where reuse is permitted.
- Synthetic, fictional examples.
- Explicitly authorized and appropriately anonymized contributions.
- Human-reviewed internal labels.

Do not assume public availability means unrestricted training rights.

### 14.2 Dataset splits

Separate:
- Training set.
- Validation set.
- Test set.
- Out-of-time evaluation set.
- Language-specific evaluation sets.
- High-risk category evaluation sets.

Avoid leakage:
- Keep near-duplicate reports in the same split.
- Avoid splitting one incident's reports across train and test.
- Deduplicate before splitting.
- Track dataset versions and label provenance.

### 14.3 Label governance

Each label should record:
- Label value.
- Annotator/reviewer.
- Label timestamp.
- Taxonomy version.
- Evidence basis.
- Disagreement state.
- Adjudication outcome.

For high-impact categories, use dual review or adjudication. Track inter-annotator agreement and label uncertainty.

### 14.4 Synthetic data

Synthetic examples help cover rare scenarios but do not replace real-world evaluation. Label synthetic data clearly and do not report synthetic-only performance as production accuracy.

## 15. Evaluation framework

### 15.1 Classification metrics

Measure:
- Per-class precision.
- Per-class recall.
- F1 score.
- Macro and weighted F1.
- Confusion matrix.
- Calibration error where probability outputs are used.
- Abstention rate.
- Performance by language and input quality.

Accuracy alone is inadequate for imbalanced threat data.

### 15.2 Duplicate detection metrics

Measure:
- Precision at top-k.
- Recall at top-k.
- Mean reciprocal rank where useful.
- False merge rate.
- Missed duplicate rate.
- Analyst acceptance rate.
- Time saved per reviewed case.

False merges are especially harmful because they can contaminate incident/campaign history.

### 15.3 Extraction metrics

Measure:
- Entity-level precision/recall/F1.
- Exact normalized-value accuracy.
- Sensitive-data leakage rate.
- False indicator rate.
- Provenance span accuracy.

### 15.4 Correlation metrics

Measure:
- Pairwise relationship precision/recall.
- Cluster purity.
- Cluster completeness.
- False campaign association rate.
- Analyst correction rate.
- Stability over time.

### 15.5 Summarization evaluation

Use:
- Factual consistency against cited sources.
- Unsupported-claim rate.
- Citation coverage.
- Sensitive-data leakage.
- Reviewer correction rate.
- Readability and usefulness.
- Human acceptance rate.

Do not evaluate a summary only by fluency.

### 15.6 Proposed release gates

Set numerical thresholds only after establishing a representative labelled baseline. Before pilot:
- No known critical privacy leakage.
- No unauthorized tenant data in retrieval.
- High-impact claims require human review.
- Every public factual claim has traceable provenance.
- Duplicate merge is not automatic.
- Model and taxonomy versions are recorded.
- Performance is reported by category/language, not only as one aggregate.

The exact metric thresholds remain open until the first dataset and pilot risk appetite are defined.

## 16. Human review and feedback loop

### 16.1 Reviewer interface data

Show:
- Original authorized report.
- Sanitized text.
- Source and evidence provenance.
- AI category suggestions.
- Severity and confidence with explanation.
- Similarity candidates.
- Indicator candidates.
- Contradictory evidence.
- Model/taxonomy version.
- Suggested questions/actions.
- Clear controls to accept, edit, reject or request more information.

### 16.2 Feedback capture

Store reviewer corrections as structured events:
- Original model output.
- Corrected value.
- Reviewer identity.
- Reason code.
- Timestamp.
- Related case.
- Model version.
- Whether correction was accepted into evaluation/training data.

Do not automatically retrain on every reviewer click. Data must pass quality review and privacy/license checks.

### 16.3 Reviewer workload and bias

Monitor:
- Review time.
- Agreement/disagreement.
- Override rate.
- Queue age.
- Category/language imbalance.
- Reviewer-specific drift.
- Escalation rate.

Provide clear policy guidance and periodic calibration exercises.

## 17. Monitoring and model operations

### 17.1 Model registry

Record:
- Model name/provider.
- Model version.
- Artifact digest if self-hosted.
- Training dataset version.
- Evaluation report.
- Taxonomy version.
- Prompt/template version.
- Deployment environment.
- Approval status.
- Rollback target.

### 17.2 Runtime monitoring

Track:
- Inference latency.
- Cost per analysis.
- Failure and timeout rate.
- Queue delay.
- Token usage where applicable.
- Prediction distribution drift.
- Input language drift.
- Confidence distribution.
- Abstention rate.
- Human override rate.
- Privacy/safety incidents.

### 17.3 Rollback

If a model causes unacceptable errors:
1. Stop new rollout.
2. Route affected tasks to previous approved model or human-only workflow.
3. Preserve model/version and affected job references.
4. Identify affected outputs.
5. Re-review high-impact decisions.
6. Record incident and corrective action.
7. Resume only after evaluation and approval.

### 17.4 Model updates

Use staged deployment:
- Offline evaluation.
- Shadow mode.
- Limited internal use.
- Controlled pilot.
- Broader release after evidence.

Never silently change model behavior for high-impact workflows.

## 18. Security and abuse resistance

- Treat all submitted content as untrusted.
- Sanitize before model ingestion.
- Isolate tenants in retrieval and feature stores.
- Restrict model tools and outbound network access.
- Protect model/API credentials.
- Apply quotas and abuse detection.
- Prevent data exfiltration through prompts or generated outputs.
- Do not train on private data by default.
- Use safe file parsing in isolated environments.
- Do not execute uploaded code or malware.
- Do not automatically fetch user-supplied URLs.
- Record model calls without logging sensitive raw payloads.
- Conduct prompt-injection, data leakage and cross-tenant tests.
- Review third-party provider retention/training terms before sending sensitive data.

## 19. Explainability and user-facing language

Use cautious language:
- “AI suggests this may be phishing.”
- “These reports share several indicators.”
- “This relationship is awaiting analyst review.”
- “The available evidence is insufficient to determine attribution.”

Avoid:
- “AI proved this company is fraudulent.”
- “This actor is definitely responsible.”
- “100% safe.”
- “Guaranteed fraud detection.”

Public pages should display:
- Verification status.
- Source/provenance summary.
- Last reviewed date.
- Confidence band only if validated and useful.
- Correction/appeal mechanism.
- Clear distinction between community reports and verified intelligence.

## 20. Architecture for initial pilot

Recommended initial implementation:
1. Rules-based intake validation.
2. PII/secret detection and redaction.
3. Baseline multi-class/multi-label classifier.
4. Basic entity/indicator extraction.
5. Exact and lexical duplicate detection.
6. Human-reviewed semantic similarity pilot.
7. Simple candidate relationship scoring.
8. Reviewer-facing evidence summary.
9. Human approval for all publication and high-impact actions.
10. Evaluation and monitoring dashboard.

Do not begin with autonomous campaign attribution, predictive threat forecasting or an elaborate graph ML stack. First establish clean data, reliable labels, provenance and evaluation.

## 21. Implementation milestones

### AI-0 — Data governance and taxonomy
- Approve source classes and permitted uses.
- Define threat taxonomy.
- Define sensitive data categories.
- Define provenance schema.
- Create annotation guide.

### AI-1 — Ingestion and normalization
- Implement source adapters for approved sources.
- Build canonical document model.
- Add validation and duplicate ingestion checks.
- Add redaction and quarantine workflow.

### AI-2 — Baseline classification and extraction
- Build rules baseline.
- Create labelled evaluation dataset.
- Train/evaluate baseline classifier if dataset permits.
- Add indicator extraction.
- Add abstention and reviewer handoff.

### AI-3 — Duplicate detection
- Exact digest matching.
- Normalized lexical similarity.
- Candidate retrieval.
- Human review and correction capture.

### AI-4 — Correlation
- Build typed relationship graph in PostgreSQL.
- Add candidate incident/threat/campaign relationships.
- Preserve provenance and uncertainty.
- Add reviewer accept/reject/split/merge workflow.

### AI-5 — LLM assistance
- Add source-grounded summaries.
- Validate structured output.
- Add prompt-injection tests.
- Restrict provider data sharing.
- Human-review outputs.

### AI-6 — Evaluation and pilot operations
- Model registry.
- Drift and cost monitoring.
- Shadow deployment.
- Rollback workflow.
- Pilot acceptance review.

## 22. Definition of done

An AI capability is not ready for pilot until:
- [ ] Its intended task and prohibited uses are documented.
- [ ] Source provenance and data rights are known.
- [ ] Training/evaluation data has versioning and leakage checks.
- [ ] Baseline metrics are reported by relevant category/language.
- [ ] Privacy and secret redaction tests pass.
- [ ] Cross-tenant retrieval tests pass.
- [ ] Model/version/taxonomy are recorded for each output.
- [ ] Uncertainty and abstention are supported.
- [ ] Human review is enforced for high-impact outputs.
- [ ] Prompt injection and data leakage tests pass where LLMs are used.
- [ ] Rollback and human-only fallback are documented.
- [ ] Public wording does not overstate model certainty.

## 23. What You Must Do

### Phase A — Define the data before selecting models

1. Create the threat taxonomy register.
2. Define source classes and permitted-use rules.
3. Define sensitive data and redaction policy.
4. Define the canonical ingestion envelope.
5. Create an annotation guide with positive, negative and ambiguous examples.
6. Decide which data is public, internal, confidential or restricted.

**Expected output:** Approved taxonomy, source register, privacy rules and data dictionary.

### Phase B — Build a small, trustworthy dataset

1. Gather only permitted public/synthetic/authorized examples.
2. Remove or protect personal and secret data.
3. Label each example with provenance and taxonomy version.
4. Use two reviewers for high-impact/ambiguous labels.
5. Deduplicate before creating train/validation/test splits.
6. Keep reports from the same incident in the same split.
7. Create a separate out-of-time evaluation set.

**Expected output:** Versioned dataset with documented labels and no train/test leakage.

### Phase C — Establish a baseline

1. Implement rules and TF-IDF baseline before advanced models.
2. Measure per-class precision/recall/F1 and confusion matrix.
3. Measure false duplicate candidates and missed duplicates.
4. Measure PII leakage and indicator extraction errors.
5. Record inference latency and cost.
6. Document failure cases and abstention behavior.

**Expected output:** Baseline evaluation report and a clear case for any more complex model.

### Phase D — Integrate with the reviewer workflow

1. Store AI outputs separately from human decisions.
2. Show source evidence and uncertainty.
3. Allow reviewers to correct suggestions.
4. Record reviewer feedback as versioned events.
5. Prevent AI-only publication and authority referrals.
6. Ensure public APIs return only approved sanitized fields.

**Expected output:** Analyst-assistance workflow with traceable human decisions.

### Phase E — Pilot safely

1. Run new models in shadow mode.
2. Compare outputs with human review.
3. Monitor category/language performance.
4. Monitor drift, latency, cost and override rates.
5. Maintain a human-only fallback.
6. Obtain security/privacy review before enabling sensitive data sources.

**Expected output:** Evidence-based pilot decision, not a marketing claim of AI accuracy.

### Immediate first task

Do not start by choosing an LLM or training a large model. Start with the threat taxonomy, source register, privacy rules and a small labelled evaluation dataset. Without these, model metrics will be misleading.

## 24. Open decisions

- Exact first-pilot source providers and reuse rights.
- Supported languages for the first release.
- Final threat taxonomy and ownership.
- PII/secret detection libraries and review workflow.
- Whether any third-party LLM may process report content.
- Self-hosted versus managed model deployment.
- Embedding model and tenant isolation strategy.
- Dataset retention and training-use consent.
- Human reviewer quorum for high-impact intelligence.
- Numerical release thresholds after baseline measurement.
- Whether campaign graph analytics need a dedicated graph database later.

## 25. Status and limitations

**Status: Draft AI/ML architecture and evaluation specification v1.0.**

No model has been trained, selected, benchmarked or deployed. No dataset has been labelled or evaluated. No ingestion adapter, classifier, embedding index, correlation engine, PII detector or reviewer workflow has been implemented or tested. Metrics and release gates remain to be established using representative data.

Do not claim that V**SURAKSHA** currently detects scams accurately, predicts attacks, identifies threat actors or verifies reports autonomously.

---

**Next:** Document 16 — Threat Intelligence Data Model, Provenance and Knowledge Graph Specification, defining the canonical threat intelligence record, indicator lifecycle, relationship graph, evidence lineage and safe public intelligence views.
