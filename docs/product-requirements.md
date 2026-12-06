# V**SURAKSHA** — Product Requirements Document (PRD)

**Document ID:** VS-PRD-001  
**Version:** 1.0  
**Status:** Product baseline — draft  
**Product:** V**SURAKSHA**  
**Tagline:** Intelligence. Collaboration. Protection.  
**Initial launch:** Controlled pilot  
**Initial audience:** Public users and enterprise/fintech organizations  
**Development team:** Solo developer initially  
**Visual identity:** Light theme  
**Evidence storage:** Supabase Storage  
**Frontend:** JavaScript only — no TypeScript

---

# 1. Executive Summary

V**SURAKSHA** is an AI-powered collaborative cybersecurity and financial threat intelligence ecosystem designed to improve digital safety and trust.

The platform connects public threat reporting, community collaboration, AI-assisted threat intelligence, cybersecurity awareness, educational simulations, enterprise security testing and independent security assessment.

It is designed to create a continuous security improvement cycle:

1. People report suspicious activities and cyber incidents.
2. AI assists with classification, correlation and prioritization.
3. Human reviewers assess evidence and decide whether information can be verified.
4. Approved intelligence is published in an appropriately sanitized form.
5. The community learns from real-world threat patterns.
6. Organizations use controlled defensive simulations to evaluate their security systems.
7. Independent reviewers assess organizations against defined security criteria.
8. Findings help improve future detection and prevention.

V**SURAKSHA** is not simply a scam-reporting website. It is a connected intelligence, education, collaboration and assurance ecosystem.

# 2. Problem Statement

Digital financial services and online platforms face continuously evolving threats.

Users encounter:
- UPI and payment fraud.
- Phishing messages and websites.
- Impersonation and fake customer support.
- Account takeover attempts.
- Malicious applications and links.
- Social engineering.
- Fake investment opportunities.
- Identity misuse.
- Data exposure and other cyber incidents.

Organizations face additional challenges:
- Fragmented threat information.
- Difficulty identifying repeated or coordinated campaigns.
- False positives in detection systems.
- Limited opportunities for controlled defensive testing.
- Inconsistent assessment methodologies.
- Difficulty communicating security effectiveness transparently.

Existing reporting, awareness and enterprise security systems are often disconnected.

V**SURAKSHA** aims to connect these activities through a shared threat intelligence model while preserving privacy, authorization and independent review.

# 3. Product Vision

Build a trusted cybersecurity ecosystem where:

- Individuals can report and learn about digital threats.
- Researchers can contribute useful intelligence.
- AI can identify patterns and assist investigations.
- Human reviewers remain accountable for verification.
- Organizations can privately improve their security capabilities.
- Public users can practise identifying scams safely.
- Qualified organizations can obtain independent, evidence-based certification.

# 4. Product Objectives

## 4.1 Primary objectives

1. Create a structured public cyber intelligence network.
2. Make reporting suspicious activity straightforward.
3. Improve threat classification and correlation using AI.
4. Establish an accountable human verification process.
5. Improve cybersecurity awareness through measurable learning.
6. Provide safe educational simulations.
7. Enable authorized enterprise defensive testing.
8. Create a reproducible security assessment methodology.
9. Establish an independent certification process.
10. Protect sensitive information and maintain tenant isolation.

## 4.2 Success indicators

Pilot success will be evaluated using measurable indicators, including:

- Number of legitimate reports submitted.
- Percentage of reports containing usable evidence.
- Median moderation and review time.
- Duplicate detection quality.
- Human reviewer agreement.
- Percentage of published reports with traceable provenance.
- Quiz completion and pass rates.
- Repeat learning participation.
- Simulation completion and learning improvement.
- Enterprise pilot participation.
- Assessment reproducibility.
- Security incidents and privacy violations.
- User-reported usefulness and trust.

Targets will be set after establishing a pilot baseline. Do not invent performance claims before collecting evidence.

# 5. Target Users

## 5.1 Public users

People who want to:
- Understand current scams.
- Report suspicious messages or incidents.
- Search for known threat patterns.
- Learn how to protect themselves.
- Participate in educational simulations.
- Follow threat categories.

## 5.2 Contributors

Users who provide:
- Useful incident reports.
- Supporting evidence.
- Corroborating information.
- Security improvement suggestions.
- High-quality comments and analysis.

## 5.3 Security researchers

Users who contribute deeper technical analysis, vulnerability disclosures and threat research.

Researcher permissions must be explicitly granted and scoped.

## 5.4 Moderators and security analysts

Responsible for:
- Reviewing reports.
- Checking evidence.
- Managing disputes and corrections.
- Reviewing AI-generated suggestions.
- Approving publication.
- Managing trusted intelligence sources.

## 5.5 Fintech and enterprise organizations

Organizations that need:
- Private threat intelligence.
- Internal incident management.
- Threat analytics.
- Defensive simulations.
- Detection performance evaluation.
- Confidential assessment reports.
- Independent certification.

## 5.6 Assessment reviewers and independent experts

Responsible for:
- Reviewing assessment methodology.
- Evaluating evidence.
- Checking reproducibility.
- Resolving disputed findings.
- Approving or rejecting certification.

# 6. Product Modules

## Module 1 — Suraksha Network

A public cybersecurity intelligence and collaboration network.

### Features

1. Public threat feed.
2. Verified incident alerts.
3. Community incident reports.
4. Threat search and filtering.
5. Report details and evidence summaries.
6. Comments and corroboration.
7. Security improvement suggestions.
8. Follow threat categories.
9. Follow approved organizations.
10. Share awareness content.

### Threat categories

- Financial fraud.
- UPI and payment fraud.
- Phishing.
- Impersonation.
- Account takeover.
- Malware.
- Data exposure.
- Social engineering.
- Vulnerabilities.
- Emerging cyber threats.

### Public status labels

- Community Report.
- Under Investigation.
- Verified Report.
- Official Alert.
- Resolved.
- Rejected.

A community report must never automatically become a verified incident.

Sensitive evidence and victim information must not appear in public feeds.

## Module 2 — Suraksha Intelligence

The AI-assisted threat intelligence engine.

### Input sources

- Public advisories.
- Community reports.
- Authorized enterprise incident contributions.
- Approved vulnerability disclosures.
- Public security discussions.
- Simulation findings.

### Processing pipeline

1. Ingestion.
2. Normalization.
3. Text and metadata extraction.
4. Threat classification.
5. Indicator extraction.
6. Duplicate detection.
7. Semantic similarity analysis.
8. Threat correlation.
9. Campaign clustering.
10. Confidence and severity assessment.
11. Human review.
12. Approved publication or private distribution.

### AI capabilities

- Scam classification.
- Incident summarization.
- Phishing pattern identification.
- Duplicate report detection.
- Similarity matching.
- Threat campaign analysis.
- Indicator extraction.
- Trend analysis.
- Alert prioritization.
- Security recommendations.

### Important rules

- AI assists; it does not independently verify accusations.
- Confidence and severity are separate measurements.
- Multiple reports may relate to one incident.
- Multiple incidents may belong to one campaign.
- A vulnerability disclosure is not automatically a public incident.
- Every important AI conclusion must retain traceable provenance.

## Module 3 — Suraksha Awareness

A cybersecurity learning and rewards system.

### User journey

1. User opens the awareness section.
2. User completes a daily check-in.
3. User reads an educational article.
4. User proceeds to a comprehension quiz.
5. User answers the quiz.
6. The system evaluates the answers.
7. Explanations are displayed.
8. Successful completion earns awareness tokens.
9. Tokens contribute toward badges and achievements.
10. Eligible activity contributes to the weekly awareness leaderboard.

### Initial quiz rules

- Standard article: 5 questions.
- Passing requirement: at least 4 correct answers.
- Pass percentage: 80%.
- Randomized question order and, where appropriate, question selection.
- Explanations shown after submission.
- Duplicate submissions must be prevented.
- Token awards must be idempotent and protected against abuse.

### Separate reputation systems

**Awareness tokens:** Earned through demonstrated learning.

**Research reputation:** Earned through useful, quality-reviewed contributions.

**Certification:** Earned only through formal assessment and independent approval.

These systems must not be interchangeable.

### Badges

Examples:
- First successful quiz.
- Five successful quizzes.
- Twenty successful quizzes.
- Seven-day learning streak.
- Thirty-day learning streak.

Badge thresholds and rewards are provisional until pilot testing.

### Leaderboards

Two distinct leaderboards:

1. Awareness leaderboard.
2. Security contributor leaderboard.

The contributor leaderboard must measure contribution quality, not just activity volume.

### Rewards

Potential rewards:
- Gift vouchers.
- Learning subscriptions.
- Cybersecurity courses.
- Books and accessories.

Rewards require anti-abuse controls, budget limits and transparent eligibility rules.

## Module 4 — Suraksha Verification

The human review and trust management system.

### Features

- Moderator review queue.
- Evidence inspection.
- AI analysis review.
- Approve, reject or request clarification.
- Correction requests.
- Appeals.
- Trusted-source management.
- Authority referral tracking.
- Audit history.
- Private vulnerability disclosure handling.

### Verification lifecycle

Submitted → AI Analyzed → Under Review → More Information Required → Verified or Rejected → Published if approved.

Resolved and Archived are additional lifecycle states.

### Authority referrals

Referrals must use approved channels and require human authorization.

The platform must not automatically send unreviewed accusations to authorities.

### Vulnerability disclosure

The disclosure process must remain separate from public incident reporting.

Lifecycle:

1. Private submission.
2. Triage.
3. Authorization and scope checks.
4. Affected organization notification through an approved channel.
5. Coordinated remediation.
6. Retesting.
7. Publication approval, if appropriate.
8. Safe disclosure.

Unpatched vulnerabilities must not be exposed publicly.

## Module 5 — Suraksha Lab

Two separate simulation environments.

### A. Public educational simulations

Purpose: Teach users to recognize suspicious behavior.

Examples:
- Fake customer-support conversations.
- Suspicious payment requests.
- Fictional phishing messages.
- Impersonation attempts.
- Fake investment advertisements.
- Suspicious links represented safely.

The user identifies warning signs and chooses a safe response.

The platform provides explanations and learning feedback.

Public simulations must use fictional or safely sanitized material. They must not expose real victim data, OTPs, credentials, active malicious links or account details.

### B. Enterprise defensive simulations

Purpose: Evaluate authorized defensive systems.

Workflow:

1. Organization selects an approved scenario.
2. Synthetic data is generated or selected.
3. Authorized detection components process the data.
4. Results are measured.
5. Performance metrics are generated.
6. Weaknesses are reviewed.
7. Improvements are implemented.
8. Retesting measures progress.

Metrics include:

- Precision.
- Recall.
- Detection rate.
- False positives.
- False negatives.
- Response latency.
- Robustness.

No uncontrolled replay of real scams as executable attacks.

## Module 6 — Suraksha Enterprise

Private workspaces for fintech and other organizations.

### Features

- Organization registration.
- Organization verification.
- Membership and invitations.
- Role-based access.
- Private dashboards.
- Authorized intelligence access.
- Internal incident contributions.
- Threat analytics.
- Simulation history.
- Detection performance.
- Recommendations.
- Confidential assessment reports.

### Isolation requirements

- Organization A must never access Organization B's private data.
- Public users must not access enterprise dashboards.
- Organization representatives must not approve or suppress allegations about their own organization.
- Private assessment findings must remain private unless publication is explicitly authorized.

## Module 7 — Suraksha Assurance

An independent security assessment and certification system.

### Eligible organization types

- Banks.
- Fintech companies.
- Payment applications.
- E-commerce platforms.
- SaaS platforms.
- Other eligible digital services.

Assessment criteria must be adapted to the organization and product type.

### Company-hosted assessment agent

The selected initial architecture uses a company-hosted agent.

Key requirements:

- Agent runs within the organization's controlled environment.
- Agent initiates authenticated outbound connections.
- Mutual TLS (mTLS) is the selected transport direction.
- Offline signed assessment packages are the fallback.
- Company source code remains local.
- Production databases are not transferred.
- Standard assessments use synthetic test scenarios.
- Only approved assessment outputs are transmitted.
- Agent permissions are narrowly scoped.
- Agent execution, filesystem access and network destinations are restricted.
- Assessment packages must be authenticated and integrity-checked.
- Results must be protected against tampering and replay.

An outbound connection alone does not make an agent secure. Isolation, authorization, data minimization and update integrity require independent testing.

### V-SEC Score

V**SURAKSHA** Security Effectiveness Score, measured out of 10.

Provisional dimensions:

| Dimension | Weight |
|---|---:|
| Scam and fraud detection | 25% |
| Phishing and impersonation detection | 20% |
| Account security and takeover detection | 15% |
| Transaction risk detection | 15% |
| Response and alert effectiveness | 15% |
| Reliability and false-positive control | 10% |
| **Total** | **100%** |

Provisional performance bands:

| Score | Interpretation |
|---|---|
| 9.0–10.0 | Excellent test performance |
| 8.0–8.9 | Strong |
| 7.0–7.9 | Good |
| 5.0–6.9 | Improvement required |
| Below 5.0 | Significant weaknesses |

These weights and bands are proposed starting points, not independently validated industry standards. They require expert calibration and versioned methodology.

A score represents performance only within the defined assessment scope. It is not proof that an entire organization is secure.

### Certification rules

Only organizations that pass published certification criteria receive the V**SURAKSHA** Certified Badge.

Assessment completion alone does not grant certification.

Requirements include:
- Verified organization and product authorization.
- Defined assessment scope.
- Required scenario suite completed.
- Minimum performance thresholds met.
- Mandatory security requirements satisfied.
- Certification-blocking findings resolved.
- Required retesting completed.
- Formal approval by authorized reviewers.

Certification is bound to the assessed product, scope and version.

### Certification oversight

Certification decisions are made by the V**SURAKSHA** Assessment Team with independent cybersecurity experts.

AI can calculate metrics and recommend decisions. It cannot independently issue certification.

### Confidentiality and publication

- Scores remain private by default.
- No public score without explicit organization consent.
- Reports are accessible only to authorized personnel.
- No exploitable technical details are published.
- Organizations can request factual corrections or reassessment.
- Non-participation means Not Assessed, not zero.
- Certification status and scope must be independently verifiable.

# 7. Central Threat Intelligence Model

The platform uses a central concept called the **Threat Intelligence Record (TIR)**.

Each threat pattern receives a unique identifier, for example:

`VS-000001`

The TIR connects relevant information across modules:

- User reports.
- AI assessments.
- Human review.
- Threat indicators.
- Related incidents.
- Campaigns.
- Authority referrals.
- Awareness articles.
- Quiz content.
- Educational simulations.
- Enterprise scenarios.
- Assessment findings.
- Contributor achievements.

Each module maintains its own data and access controls. The TIR is a linking concept, not permission to expose every connected record to every user.

# 8. User Roles and Permissions

Potential roles:

- Visitor.
- Registered User.
- Contributor.
- Security Researcher.
- Moderator.
- Security Analyst.
- Fintech Analyst.
- Fintech Administrator.
- Sponsor.
- Platform Administrator.
- Assessment Reviewer.
- Independent Certification Expert.

A user may have multiple roles. Permissions must be explicit, scoped and enforced server-side.

# 9. Product Experience and Design Direction

## Visual identity

- Light theme as the initial design direction.
- Professional cybersecurity-focused identity.
- Clear typography.
- High-contrast status labels.
- Accessible forms and navigation.
- Responsive layouts for desktop and mobile.

## Core navigation

1. Home.
2. Threat Network.
3. Report a Threat.
4. Intelligence.
5. Awareness.
6. Suraksha Lab.
7. Enterprise.
8. Assurance.
9. Profile.
10. Administration, where authorized.

Navigation items must be role-aware. Private enterprise and administrative areas must not be exposed as accessible data simply because a user can see a link.

# 10. MVP Scope

The initial controlled pilot should include:

## Public platform

- Registration and authentication.
- User profiles.
- Public threat feed.
- Report submission.
- Evidence metadata and secure uploads.
- Threat detail pages.
- Search and filtering.
- Moderation queue.
- Human verification.
- AI classification and summarization.
- Basic duplicate detection.
- Contributor profiles.

## Awareness

- Educational articles.
- Comprehension quizzes.
- Token ledger.
- Basic badges.
- Weekly awareness leaderboard.

## Lab

- Fictional educational simulations.
- A limited synthetic enterprise scenario library.
- A baseline defensive detection engine.
- Controlled simulation result reporting.

## Enterprise

- Organization registration.
- Membership and roles.
- Tenant-isolated dashboards.
- Private internal incident contributions.

## Assurance

- Assessment registration.
- Defined assessment scope.
- Initial synthetic assessment scenarios.
- Company-hosted agent prototype.
- V-SEC score calculation.
- Confidential assessment report.
- Human-reviewed certification workflow.

## Platform foundations

- Audit logging.
- Authorization and tenant isolation.
- Supabase Storage with private evidence access.
- Monitoring and error reporting.
- Backup and recovery plan.
- Automated tests.
- Privacy and consent controls.

The controlled pilot must not claim production-grade certification until the methodology, agent security and governance have been independently validated.

# 11. Out of Scope for Initial MVP

The following should be deferred:

- Fully autonomous AI verification.
- Automatic authority referrals.
- Public exposure of confidential company scores.
- Unrestricted public vulnerability disclosure.
- Real-world offensive attack execution.
- Large-scale microservices architecture.
- Unbounded reward distribution.
- Unverified predictive threat claims.
- Global-scale intelligence integrations.
- Fully automated certification.

# 12. Technology Direction

| Layer | Proposed technology |
|---|---|
| Frontend | Next.js + React |
| Frontend language | JavaScript ES6+ |
| Styling | Tailwind CSS |
| Backend | Python + FastAPI |
| Database | PostgreSQL |
| Authentication | Supabase Auth |
| Evidence storage | Supabase Storage |
| AI/ML | Python, scikit-learn, PyTorch and approved LLM services |
| Background processing | Worker system; Redis where justified |
| Charts | Recharts |
| Source control | Git + GitHub |
| Development environment | Windows + WSL 2 |
| Containers | Podman Desktop |
| Testing | Jest or Vitest, Playwright, Pytest |
| Monitoring | Sentry and OpenTelemetry |

Architecture should begin as a modular monolith. Microservices can be considered later when measurable operational needs justify them.

**Frontend restriction:** Do not use TypeScript. Use `.js` and `.jsx` files.

# 13. Security, Privacy and Trust Requirements

1. Enforce least privilege.
2. Verify identity and permissions server-side.
3. Enforce tenant isolation.
4. Store evidence in private storage buckets.
5. Use authorized evidence access and short-lived signed downloads where appropriate.
6. Encrypt sensitive data in transit and at rest.
7. Avoid collecting unnecessary personal information.
8. Protect victim identities.
9. Maintain auditable review decisions.
10. Separate public reports from private disclosures.
11. Protect enterprise assessment results.
12. Require consent before public score publication.
13. Prevent sponsors from influencing verification.
14. Do not allow organizations to suppress legitimate reports about themselves.
15. Protect against prompt injection and malicious uploaded content.
16. Establish retention and deletion policies.
17. Conduct security testing before pilot launch.

# 14. Governance Principles

- Evidence matters more than popularity.
- AI assists; humans remain accountable.
- Public awareness must not expose victims.
- Enterprise information remains private.
- Sponsors cannot buy favorable assessments.
- Certification follows published criteria.
- Scores must be reproducible and scoped.
- No badge without passing defined requirements.
- Corrections and appeals must be supported.
- Methodology must improve through documented review.

# 15. Pilot Launch Strategy

Use a controlled pilot rather than a broad public launch.

### Pilot stages

**Stage 1 — Internal testing**
- Validate core workflows.
- Test permissions.
- Test evidence upload and access.
- Test moderation.
- Test tenant isolation.

**Stage 2 — Limited public-user pilot**
- Invite a small user group.
- Collect feedback.
- Monitor reporting quality.
- Measure learning engagement.
- Fix usability and abuse issues.

**Stage 3 — Enterprise pilot**
- Invite authorized participating organizations.
- Use synthetic scenarios.
- Validate the company-hosted agent in a controlled environment.
- Keep results private.
- Review assessment methodology.

**Stage 4 — Independent review**
- Obtain external security review.
- Validate assessment reproducibility.
- Review governance and certification controls.
- Resolve critical findings.

**Stage 5 — Controlled expansion**
- Expand participation only after pilot acceptance criteria are met.

# 16. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| False reports | Human review, evidence requirements and appeals |
| AI misclassification | Confidence indicators, provenance and reviewer oversight |
| Victim data exposure | Private evidence storage and redaction |
| Enterprise data leakage | Tenant isolation and access testing |
| Reward manipulation | Idempotency, rate limits and anti-abuse controls |
| Biased certification | Published criteria and independent review |
| Agent compromise | Least privilege, isolation, signed packages and security testing |
| False security claims | Scope-specific reports and carefully worded public claims |
| Solo-developer overload | Modular delivery and tightly scoped MVP |
| Excessive infrastructure costs | Start with a modular monolith and managed services |

# 17. Product Acceptance Criteria

The PRD baseline is ready for implementation planning when:

- All modules have defined responsibilities.
- Public and private data boundaries are documented.
- User roles and permissions are defined.
- Report and verification workflows are specified.
- Awareness and reward rules are defined.
- Enterprise tenant boundaries are documented.
- Assessment and certification rules are defined.
- Pilot scope is agreed.
- Major security risks are documented.
- Architecture and database design align with the requirements.

These criteria establish product requirements; they do not prove implementation or security validation.

# 18. What You Must Do

## Your actions

1. Create the `V-SURAKSHA` project folder.
2. Create a folder named `docs`.
3. Create `01-product-requirements.md` inside `docs`.
4. Copy this complete document into that file.
5. Save it using `Ctrl + S`.
6. Confirm that the file appears in the VS Code Explorer.

## Expected result

You should have:

```text
V-SURAKSHA/
└── docs/
    └── 01-product-requirements.md
```

## Completion checklist

- [ ] Project folder created.
- [ ] `docs` folder created.
- [ ] PRD file created.
- [ ] Complete document pasted.
- [ ] File saved.

# 19. Document Control

| Field | Value |
|---|---|
| Document | Product Requirements Document |
| ID | VS-PRD-001 |
| Version | 1.0 |
| Status | Draft baseline |
| Owner | V**SURAKSHA** project |
| Next review | Before architecture freeze |

**Important:** This is a product requirements baseline. It is not evidence that the product has been implemented, tested, certified or approved for production.