# V**SURAKSHA** — Functional Requirements and MVP Scope Specification

**Document ID:** VS-FR-007  
**Version:** 1.0  
**Status:** Proposed baseline — stakeholder validation and implementation pending  
**Product:** V**SURAKSHA**  
**Tagline:** Intelligence. Collaboration. Protection.  
**Initial audience:** Public users and enterprise/fintech organizations  
**Launch strategy:** Controlled pilot  
**Development team:** Solo developer initially  
**Visual identity:** Light theme  
**Evidence storage:** Supabase Storage  
**Frontend:** Next.js, React, JavaScript ES6+  
**Backend:** Python FastAPI  
**Database:** PostgreSQL through Supabase  
**Authentication:** Supabase Auth  

**Language restriction:** Frontend implementation must use JavaScript and JSX. TypeScript and TSX are excluded.

---

# 1. Document purpose

This document converts the V**SURAKSHA** product vision into structured, testable functional and non-functional requirements.

It defines:

- What the platform must do.
- Who can use each capability.
- What information each module handles.
- What belongs in the controlled pilot.
- What must be postponed.
- How feature completion is measured.
- What performance, privacy, security and reliability standards are expected.
- How requirements map to implementation and testing.

This document is intended to guide product development, architecture, database implementation, API implementation, UI design and quality assurance.

It is not a claim that the requirements have already been implemented.

# 2. Product definition

V**SURAKSHA** is an AI-powered collaborative cybersecurity and financial threat intelligence ecosystem.

It connects:

1. Public cybersecurity intelligence.
2. Community reporting and collaboration.
3. AI-assisted threat intelligence.
4. Human verification and responsible disclosure.
5. Cybersecurity awareness and gamified learning.
6. Public educational simulations.
7. Enterprise defensive simulations.
8. Independent security assessment and certification.

The platform is designed to improve digital safety by transforming observations, reports and authorized security test results into structured intelligence, practical awareness and measurable security improvements.

## 2.1 Product objectives

| ID | Objective | Expected outcome |
|---|---|---|
| OBJ-01 | Improve public cyber awareness | Users learn to recognize and avoid scams |
| OBJ-02 | Enable collaborative reporting | People can submit useful threat information |
| OBJ-03 | Improve intelligence quality | Reports are classified, correlated and reviewed |
| OBJ-04 | Improve threat visibility | Approved information becomes searchable and understandable |
| OBJ-05 | Encourage useful contributions | Contributors receive recognition for quality work |
| OBJ-06 | Improve defensive readiness | Organizations can evaluate their detection capabilities |
| OBJ-07 | Improve assessment transparency | Organizations receive reproducible, scoped assessments |
| OBJ-08 | Establish credible certification | Only organizations passing defined criteria receive certification |

## 2.2 Product non-goals

V**SURAKSHA** is not intended to:

- Replace banks' fraud prevention systems.
- Replace law-enforcement agencies.
- Automatically declare a person or company guilty.
- Guarantee that an organization cannot be attacked.
- Provide unrestricted penetration-testing services.
- Host or distribute malware.
- Publish unpatched vulnerabilities without an approved disclosure process.
- Sell favorable security assessments.
- Expose private enterprise information to the public.
- Treat popularity as proof of intelligence quality.

# 3. Stakeholders and user personas

## 3.1 Public users

People who want to learn about cyber threats, understand scams and protect themselves.

Primary needs:
- Understand current threats.
- Read trustworthy educational material.
- Report suspicious activity.
- Participate safely.
- Track learning progress.

## 3.2 Contributors

Users who submit reports, provide supporting information and help improve intelligence quality.

Primary needs:
- Submit reports.
- Attach evidence safely.
- Track report status.
- Receive clarification requests.
- Build contribution history.

## 3.3 Security researchers

People who submit security findings and participate in responsible disclosure.

Primary needs:
- Submit private disclosures.
- Track triage and remediation.
- Communicate securely with reviewers.
- Protect their identity where applicable.
- Receive appropriate attribution.

## 3.4 Moderators and security analysts

Authorized personnel responsible for report review, threat analysis and publication decisions.

Primary needs:
- Review queues.
- Evidence provenance.
- AI-assisted analysis.
- Decision history.
- Escalation and correction workflows.

## 3.5 Fintech organizations

Organizations using private dashboards, threat intelligence and defensive simulations.

Primary needs:
- Private organizational workspace.
- Internal incident management.
- Relevant threat intelligence.
- Synthetic defensive simulations.
- Confidential assessment reports.

## 3.6 Assessment reviewers and independent experts

Authorized reviewers responsible for evaluating evidence and overseeing certification decisions.

Primary needs:
- Assessment scope.
- Reproducible test evidence.
- Methodology versioning.
- Independent review.
- Conflict-of-interest controls.
- Certification decision history.

# 4. Requirement classification

Every requirement receives a unique identifier and priority.

| Priority | Meaning |
|---|---|
| P0 — Mandatory | Required for the controlled pilot or its safety |
| P1 — Important | Important for a complete first release; may be staged within the pilot |
| P2 — Later | Suitable for a later release |
| P3 — Optional | Enhancement that should not block core development |

Requirement status must be tracked separately:

- Proposed.
- Approved.
- In design.
- Implemented.
- Tested.
- Accepted.
- Deferred.
- Rejected.

A priority is not a completion status.

# 5. Product-wide functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-001 | The platform shall provide a public-facing website with a consistent V**SURAKSHA** identity. | P0 |
| FR-002 | The platform shall provide authenticated user accounts. | P0 |
| FR-003 | The platform shall support multiple user roles and explicit permissions. | P0 |
| FR-004 | The platform shall provide a public threat intelligence feed containing approved information only. | P0 |
| FR-005 | The platform shall support structured threat reports. | P0 |
| FR-006 | The platform shall support human moderation and verification. | P0 |
| FR-007 | The platform shall maintain separate threat, incident and campaign records. | P0 |
| FR-008 | The platform shall support AI-assisted classification and analysis. | P0 |
| FR-009 | The platform shall provide awareness articles and comprehension quizzes. | P0 |
| FR-010 | The platform shall provide separate awareness and research-contribution reputation systems. | P0 |
| FR-011 | The platform shall support private organization workspaces. | P0 |
| FR-012 | The platform shall enforce organization-level data isolation. | P0 |
| FR-013 | The platform shall support synthetic educational and enterprise simulations. | P1 |
| FR-014 | The platform shall support a controlled assessment and certification workflow. | P1 |
| FR-015 | The platform shall provide an auditable administrative interface. | P0 |
| FR-016 | The platform shall provide notification capabilities for important workflow events. | P1 |
| FR-017 | The platform shall provide accessible correction and appeal workflows. | P1 |
| FR-018 | The platform shall provide responsible vulnerability disclosure handling. | P1 |
| FR-019 | The platform shall support a scoped company-hosted assessment agent prototype for an authorized pilot. | P1 |
| FR-020 | The platform shall support explicit publication consent for confidential assessment information. | P0 for any public assessment disclosure |

# 6. Module 1 — Suraksha Network

## 6.1 Purpose

Suraksha Network is the public cybersecurity intelligence and collaboration layer.

It allows users to discover threats, submit reports, contribute information and learn from approved intelligence.

## 6.2 Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| NET-001 | Users shall be able to view published threat intelligence without logging in, subject to publication rules. | P0 |
| NET-002 | Authenticated users shall be able to submit scam and cyber incident reports. | P0 |
| NET-003 | Reports shall support predefined categories. | P0 |
| NET-004 | Reports shall support structured descriptions and relevant metadata. | P0 |
| NET-005 | Reports shall support private evidence attachments. | P0 |
| NET-006 | Users shall be able to view the status of their own reports. | P0 |
| NET-007 | Users shall be able to search published threats. | P0 |
| NET-008 | Users shall be able to filter threats by category and status. | P1 |
| NET-009 | Authorized users shall be able to comment on permitted public intelligence records. | P1 |
| NET-010 | Users shall be able to submit additional corroborating information. | P1 |
| NET-011 | The system shall link related reports to common threat or incident records. | P0 |
| NET-012 | The system shall preserve the provenance of each report and evidence item. | P0 |
| NET-013 | Users shall be able to request correction or review of eligible content. | P1 |
| NET-014 | The system shall display clear verification labels and statuses. | P0 |
| NET-015 | The system shall support following selected threat categories or organizations. | P2 |

## 6.3 Report categories

Initial categories:

**Financial fraud**
- UPI fraud.
- Payment impersonation.
- Phishing.
- Fake customer support.
- Investment scams.
- Payment-request scams.

**Cyber incidents**
- Account takeover.
- Data exposure.
- Malware-related incidents.
- Identity impersonation.
- Social engineering.

**Security intelligence**
- Vulnerability disclosures.
- Emerging threat patterns.
- Security advisories.
- Other approved cybersecurity observations.

Categories must be extensible without changing the core report lifecycle.

## 6.4 Report visibility

| Status | Public visibility |
|---|---|
| Submitted | Private |
| AI analyzed | Private |
| Under review | Private |
| More information required | Private |
| Rejected | Private, except approved aggregate information |
| Verified | Public only after publication approval |
| Published | Public |
| Resolved | Public if previously approved |
| Archived | According to retention and visibility policy |

A verified finding is not automatically a publicly publishable finding.

## 6.5 Acceptance criteria

- A user can submit a valid report.
- A report receives a unique identifier.
- A user can view their own report status.
- Unauthorized users cannot view private reports.
- Evidence is stored privately.
- A report cannot become publicly verified through an ordinary user request.
- Public intelligence has an identifiable review and publication history.

# 7. Module 2 — Suraksha Intelligence

## 7.1 Purpose

Suraksha Intelligence is the AI-assisted processing and correlation engine.

It converts incoming information into structured intelligence for authorized human review.

## 7.2 Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| INT-001 | The system shall normalize submitted reports into a consistent format. | P0 |
| INT-002 | The system shall classify reports into supported categories. | P0 |
| INT-003 | The system shall extract relevant threat indicators. | P1 |
| INT-004 | The system shall generate concise summaries. | P0 |
| INT-005 | The system shall identify potentially duplicate reports. | P0 |
| INT-006 | The system shall suggest relationships between reports. | P1 |
| INT-007 | The system shall maintain source provenance. | P0 |
| INT-008 | The system shall distinguish severity from confidence. | P0 |
| INT-009 | The system shall record the model and processing version used. | P1 |
| INT-010 | The system shall support analyst review of AI results. | P0 |
| INT-011 | The system shall support retry and failure handling for analysis jobs. | P0 |
| INT-012 | The system shall prevent AI-only publication or certification decisions. | P0 |
| INT-013 | The system should support campaign clustering. | P2 |
| INT-014 | The system should support trend analysis and predictive prioritization. | P2 |

## 7.3 Processing outputs

Each AI analysis result should contain:

- Analysis ID.
- Source resource ID.
- Suggested category.
- Summary.
- Indicators.
- Severity estimate.
- Confidence estimate.
- Similarity references.
- Model and pipeline version.
- Processing timestamp.
- Source provenance.
- Human review status.

## 7.4 Acceptance criteria

- AI analysis does not overwrite source submissions.
- Every result is linked to its source.
- Invalid model output is rejected or safely handled.
- Duplicate suggestions remain distinguishable from confirmed duplicates.
- Analysts can review and reject AI suggestions.
- AI cannot independently publish verified intelligence.

# 8. Module 3 — Suraksha Verification

## 8.1 Purpose

Suraksha Verification manages human review, responsible publication, appeals and vulnerability disclosure.

## 8.2 Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| VER-001 | Authorized reviewers shall have a review queue. | P0 |
| VER-002 | Reviewers shall be able to inspect permitted report details and evidence. | P0 |
| VER-003 | Reviewers shall be able to accept, reject or request more information. | P0 |
| VER-004 | Review decisions shall require an accountable actor. | P0 |
| VER-005 | Important decisions shall record reasons. | P0 |
| VER-006 | The system shall check reviewer permissions and conflicts. | P0 |
| VER-007 | The system shall separate internal verification from public publication. | P0 |
| VER-008 | The system shall maintain decision history. | P0 |
| VER-009 | The system shall support correction requests and appeals. | P1 |
| VER-010 | The system shall support private vulnerability disclosures. | P1 |
| VER-011 | The system shall support disclosure triage and remediation tracking. | P1 |
| VER-012 | The system shall support controlled authority-referral records. | P2 |

## 8.3 Acceptance criteria

- Review actions require appropriate permissions.
- Reviewers cannot silently erase decision history.
- A company cannot suppress an independent report by virtue of being the subject.
- Private vulnerability submissions do not appear in public feeds.
- Publication requires a distinct approved decision.
- Important decisions produce audit records.

# 9. Module 4 — Suraksha Awareness

## 9.1 Purpose

Suraksha Awareness teaches users to recognize scams and cyber threats through educational content, quizzes and responsible gamification.

## 9.2 Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| AWR-001 | Users shall be able to view published awareness articles. | P0 |
| AWR-002 | Each eligible article shall have an associated comprehension quiz. | P0 |
| AWR-003 | The quiz shall assess understanding of the article. | P0 |
| AWR-004 | The initial standard quiz shall contain five questions. | P0 |
| AWR-005 | The initial passing threshold shall be four correct answers out of five. | P0 |
| AWR-006 | Question order shall be randomized where appropriate. | P1 |
| AWR-007 | The system shall record quiz attempts and results. | P0 |
| AWR-008 | Eligible successful attempts shall earn awareness tokens. | P0 |
| AWR-009 | Users shall be able to view token balances and transaction history. | P0 |
| AWR-010 | The system shall award badges based on defined achievements. | P1 |
| AWR-011 | The system shall provide a weekly awareness leaderboard. | P1 |
| AWR-012 | The system shall support reward eligibility and fulfillment records. | P2 |
| AWR-013 | The system shall provide explanations after quiz submission. | P0 |
| AWR-014 | The system shall prevent duplicate reward issuance. | P0 |

## 9.3 Awareness loop

```text
Daily Check-in
      |
      v
Read Awareness Article
      |
      v
Complete Comprehension Quiz
      |
      v
Evaluate Answers
      |
      +---- Failed ----> Explanations and Learning
      |
      +---- Passed ----> Awareness Tokens
                              |
                              v
                         Badge Eligibility
                              |
                              v
                       Weekly Leaderboard
                              |
                              v
                      Eligible Reward Review
```

## 9.4 Initial scoring policy

- Five questions per standard article.
- Four correct answers required.
- 80% passing threshold.
- Explanations after submission.
- Reward eligibility checked by the backend.
- Duplicate successful attempts do not automatically produce repeated rewards.

Attempt limits, cooldowns and reward values remain configurable policy decisions.

## 9.5 Separate reputation systems

**Awareness tokens**

Measure demonstrated learning participation.

**Research reputation**

Measures the quality and usefulness of approved security contributions.

**Certification**

Represents a formal assessment outcome and cannot be purchased or obtained through user tokens.

These systems must never be combined into one score.

## 9.6 Acceptance criteria

- Quiz questions are linked to an approved article.
- The server evaluates submitted answers.
- Users cannot award themselves tokens.
- Rewards are recorded in a ledger.
- Duplicate requests do not issue duplicate rewards.
- Leaderboard entries derive from validated activity.

# 10. Module 5 — Suraksha Lab

## 10.1 Purpose

Suraksha Lab provides two distinct simulation environments.

**A. Public educational simulations**

Teach users to identify suspicious activity through safe fictional examples.

**B. Enterprise defensive simulations**

Evaluate detection capabilities using authorized synthetic scenarios.

## 10.2 Public simulation requirements

| ID | Requirement | Priority |
|---|---|---|
| LAB-001 | Users shall be able to browse approved educational scenarios. | P1 |
| LAB-002 | Users shall be able to complete fictional scam scenarios. | P1 |
| LAB-003 | The system shall evaluate user choices. | P1 |
| LAB-004 | The system shall explain relevant warning signs. | P1 |
| LAB-005 | The system shall record completion and learning outcomes. | P1 |
| LAB-006 | Simulations shall not execute real transactions or malicious actions. | P0 |

## 10.3 Enterprise simulation requirements

| ID | Requirement | Priority |
|---|---|---|
| LAB-007 | Authorized organizations shall be able to select approved synthetic scenarios. | P1 |
| LAB-008 | The system shall record authorized simulation scope. | P0 |
| LAB-009 | The system shall support controlled test execution. | P1 |
| LAB-010 | The system shall calculate agreed detection metrics. | P1 |
| LAB-011 | Results shall remain private to the organization and authorized reviewers. | P0 |
| LAB-012 | The system shall preserve scenario and methodology versions. | P1 |
| LAB-013 | The system shall support recommendations and retesting. | P2 |

## 10.4 Metrics

- Precision.
- Recall.
- Detection rate.
- False-positive rate.
- False-negative rate.
- Response latency.
- Scenario coverage.
- Reliability.

Metric definitions and denominators must be documented before comparisons are published.

## 10.5 Acceptance criteria

- Public simulations use fictional information.
- Enterprise simulations require explicit authorization.
- No uncontrolled real-world attack is initiated.
- Results are tenant-isolated.
- Metrics can be reproduced from recorded scenarios and results.

# 11. Module 6 — Suraksha Enterprise

## 11.1 Purpose

Provide private workspaces for fintechs and organizations.

## 11.2 Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| ENT-001 | Organizations shall be able to request registration. | P0 |
| ENT-002 | Organization identity and authorization shall be verified before privileged access. | P0 |
| ENT-003 | Organizations shall have private workspaces. | P0 |
| ENT-004 | Authorized administrators shall manage organization members. | P0 |
| ENT-005 | Organizations shall be able to submit internal incidents. | P1 |
| ENT-006 | Organizations shall be able to view authorized threat intelligence. | P1 |
| ENT-007 | Organizations shall be able to view their own simulation history. | P1 |
| ENT-008 | Organizations shall be able to access their confidential assessment reports. | P1 |
| ENT-009 | The system shall enforce tenant isolation. | P0 |
| ENT-010 | The system shall record membership and permission changes. | P0 |
| ENT-011 | Organizations shall be able to manage approved publication consent. | P0 |
| ENT-012 | Organizations shall not access another organization's private data. | P0 |

## 11.3 Enterprise workspace sections

- Overview dashboard.
- Organization profile.
- Members and roles.
- Internal incidents.
- Threat intelligence.
- Simulation history.
- Assessment workspace.
- Confidential reports.
- Certification and consent.
- Audit activity.

## 11.4 Acceptance criteria

- Organization membership is validated on every protected request.
- Users cannot switch tenant IDs to access another organization's resources.
- Organization administrators cannot access platform-wide administration.
- Private dashboards are inaccessible to public users.
- Publication consent is explicitly recorded.

# 12. Module 7 — Suraksha Assurance

## 12.1 Purpose

Suraksha Assurance provides structured security assessment and independent certification for eligible digital organizations.

It may assess:

- Banks.
- Fintech companies.
- Payment applications.
- E-commerce platforms.
- SaaS services.
- Other eligible digital services.

Industry-specific assessment profiles are required.

## 12.2 Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| ASS-001 | An organization shall be able to request an assessment. | P1 |
| ASS-002 | Organization authority shall be verified. | P0 |
| ASS-003 | Assessment scope shall be documented and approved. | P0 |
| ASS-004 | Assessment methodology and version shall be recorded. | P1 |
| ASS-005 | Approved synthetic scenarios shall be assigned. | P1 |
| ASS-006 | The system shall support company-hosted agent enrollment. | P1 |
| ASS-007 | Agent identity and authorization shall be validated. | P0 |
| ASS-008 | Assessment results shall be authenticated and integrity-protected. | P0 |
| ASS-009 | The system shall calculate reproducible metrics. | P1 |
| ASS-010 | The system shall generate a confidential assessment report. | P1 |
| ASS-011 | Assessment results shall be reviewed by authorized humans. | P0 |
| ASS-012 | The system shall support remediation and retesting. | P1 |
| ASS-013 | Certification shall require defined passing criteria. | P0 |
| ASS-014 | Certification approval shall follow independent governance. | P0 |
| ASS-015 | Public score publication shall require explicit consent. | P0 |
| ASS-016 | The system shall support certification expiry, suspension and revocation. | P1 |
| ASS-017 | The system shall provide a public certificate verification page for approved certificates. | P1 |

## 12.3 Assessment agent requirements

Selected primary communication:

**Authenticated outbound connection using mutual TLS.**

Fallback:

**Offline signed assessment packages.**

The agent must:
- Have a unique identity.
- Run with least privilege.
- Verify signed packages.
- Execute approved scenarios only.
- Restrict filesystem and network access.
- Return approved minimal outputs.
- Protect result integrity.
- Support replay prevention.
- Support revocation.
- Produce auditable execution records.

Company source code and production data must remain in the company's environment under the selected architecture.

No claim of zero access is permitted unless the architecture demonstrably enforces and independently validates it.

## 12.4 V-SEC Score

Initial provisional dimensions:

| Dimension | Weight |
|---|---:|
| Scam and fraud detection | 25% |
| Phishing and impersonation detection | 20% |
| Account security and takeover detection | 15% |
| Transaction risk detection | 15% |
| Response and alert effectiveness | 15% |
| Reliability and false-positive control | 10% |
| **Total** | **100%** |

The methodology requires expert calibration before formal certification.

Provisional interpretation:

| Score | Description |
|---|---|
| 9.0–10.0 | Excellent test performance |
| 8.0–8.9 | Strong |
| 7.0–7.9 | Good |
| 5.0–6.9 | Improvement required |
| Below 5.0 | Significant weaknesses |

A score describes performance within the defined assessment scope. It does not establish that the entire organization is secure.

## 12.5 Certification requirements

Only organizations that pass the defined criteria can receive the V**SURAKSHA** Certified Badge.

Requirements include:
- Verified organization and authorization.
- Defined assessment scope.
- Required scenarios completed.
- Mandatory criteria satisfied.
- Minimum thresholds achieved.
- Certification-blocking findings resolved.
- Required retests completed.
- Independent approval recorded.

Assessment completion alone does not grant certification.

## 12.6 Confidentiality requirements

- Scores remain private by default.
- Confidential reports are available only to authorized people.
- No public score without explicit consent.
- Non-participation means Not assessed.
- Public badge information must be limited to approved details.
- Certification is scoped to the assessed product and version.

## 12.7 Acceptance criteria

- Assessment cannot start without authorization and approved scope.
- Agent identity is validated.
- Invalid or replayed results are rejected.
- Scores preserve methodology versions.
- Assessment reports are private.
- AI cannot independently approve certification.
- Organizations failing mandatory criteria do not receive a badge.
- Public disclosure requires consent.

# 13. Module 8 — Administration and Governance

## 13.1 Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| ADM-001 | Authorized administrators shall manage platform configuration. | P0 |
| ADM-002 | Administrators shall manage role assignments within their permitted scope. | P0 |
| ADM-003 | Moderators shall access assigned review queues. | P0 |
| ADM-004 | Assessment reviewers shall access assigned assessment records. | P1 |
| ADM-005 | The system shall record sensitive administrative actions. | P0 |
| ADM-006 | The system shall support review assignment and escalation. | P1 |
| ADM-007 | The system shall support trusted-source management. | P1 |
| ADM-008 | The system shall support audit review. | P1 |
| ADM-009 | The system shall support controlled account restriction and reinstatement. | P1 |
| ADM-010 | The system shall prevent sponsor influence over independent verification and certification. | P0 |

# 14. Cross-module requirements

The modules must work together without merging their permissions or data ownership.

| ID | Requirement | Priority |
|---|---|---|
| SYS-001 | Reports shall be linkable to threats and incidents. | P0 |
| SYS-002 | Multiple reports may be associated with one incident. | P0 |
| SYS-003 | Multiple incidents may be associated with a campaign. | P1 |
| SYS-004 | AI analysis results shall preserve source references. | P0 |
| SYS-005 | Approved threat information may be used to create awareness material. | P1 |
| SYS-006 | Approved fictional scenarios may be derived from generalized threat patterns. | P1 |
| SYS-007 | Enterprise assessments shall use approved synthetic scenarios. | P1 |
| SYS-008 | All modules shall use consistent identity and authorization services. | P0 |
| SYS-009 | All sensitive transitions shall create audit records. | P0 |
| SYS-010 | Cross-module data access shall follow explicit authorization rules. | P0 |
| SYS-011 | The platform shall use a stable Threat Intelligence Record identifier. | P0 |
| SYS-012 | Public and private information shall remain separated. | P0 |

# 15. Non-functional requirements

Non-functional requirements describe the quality and operational characteristics of the platform.

Targets below are proposed initial engineering objectives. They must be measured under defined workloads before being treated as verified service levels.

## 15.1 Performance

| ID | Requirement | Proposed target |
|---|---|---|
| NFR-PER-001 | Common public API requests should respond promptly. | p95 under 500 ms for simple cached or indexed reads |
| NFR-PER-002 | Standard interactive pages should load efficiently. | Target LCP under 2.5 seconds on a representative test profile |
| NFR-PER-003 | Search should return usable results. | p95 under 1 second for the pilot dataset |
| NFR-PER-004 | Background AI work shall not block normal API requests. | Asynchronous processing |
| NFR-PER-005 | Large evidence uploads shall use controlled upload handling. | Configurable file-size limits |

Targets require a documented test environment, dataset, network profile and measurement method.

## 15.2 Availability and reliability

| ID | Requirement |
|---|---|
| NFR-REL-001 | The application shall handle recoverable service failures without corrupting records. |
| NFR-REL-002 | Background jobs shall support bounded retries. |
| NFR-REL-003 | Important operations shall be idempotent. |
| NFR-REL-004 | Failed uploads shall be reconciled. |
| NFR-REL-005 | Database backup and restoration procedures shall be documented and tested. |
| NFR-REL-006 | Critical workflows shall provide understandable failure states. |

A production availability target must be established after selecting hosting and operational support arrangements.

## 15.3 Security

| ID | Requirement |
|---|---|
| NFR-SEC-001 | All protected APIs shall require validated authentication. |
| NFR-SEC-002 | All private resources shall enforce resource-level authorization. |
| NFR-SEC-003 | Enterprise resources shall enforce tenant isolation. |
| NFR-SEC-004 | Private evidence shall use protected storage. |
| NFR-SEC-005 | Secrets shall not be committed to source control. |
| NFR-SEC-006 | Sensitive actions shall be auditable. |
| NFR-SEC-007 | User inputs and uploaded files shall be validated. |
| NFR-SEC-008 | Dependencies shall be scanned for known vulnerabilities. |
| NFR-SEC-009 | Privileged accounts shall use stronger authentication controls. |
| NFR-SEC-010 | Critical security findings shall block pilot release. |

## 15.4 Privacy

| ID | Requirement |
|---|---|
| NFR-PRI-001 | Collect only information necessary for the feature. |
| NFR-PRI-002 | Keep private reports private by default. |
| NFR-PRI-003 | Protect personal information in published content. |
| NFR-PRI-004 | Keep enterprise data private by default. |
| NFR-PRI-005 | Do not publish assessment scores without explicit consent. |
| NFR-PRI-006 | Define retention and deletion rules. |
| NFR-PRI-007 | Provide appropriate correction and privacy-request handling. |

## 15.5 Usability and accessibility

| ID | Requirement |
|---|---|
| NFR-UX-001 | The interface shall use a consistent light visual identity. |
| NFR-UX-002 | Important workflows shall provide clear progress and status indicators. |
| NFR-UX-003 | Forms shall provide understandable validation errors. |
| NFR-UX-004 | The application shall support responsive desktop and mobile layouts. |
| NFR-UX-005 | Important interactions shall be keyboard accessible. |
| NFR-UX-006 | Color shall not be the only way to communicate status. |
| NFR-UX-007 | Public content shall use understandable language. |
| NFR-UX-008 | Sensitive actions shall have clear confirmation and feedback. |

Use WCAG 2.2 AA as the accessibility design target, subject to testing.

## 15.6 Maintainability

| ID | Requirement |
|---|---|
| NFR-MNT-001 | The frontend shall use JavaScript and JSX only. |
| NFR-MNT-002 | Backend modules shall have clear domain boundaries. |
| NFR-MNT-003 | Database changes shall use version-controlled migrations. |
| NFR-MNT-004 | API contracts shall be version-controlled. |
| NFR-MNT-005 | Business logic shall not be duplicated across frontend and backend. |
| NFR-MNT-006 | Core workflows shall have automated tests. |
| NFR-MNT-007 | Important design decisions shall be documented. |
| NFR-MNT-008 | Application configuration shall be environment-specific. |

## 15.7 Observability

| ID | Requirement |
|---|---|
| NFR-OBS-001 | The backend shall provide structured logs. |
| NFR-OBS-002 | Requests shall have correlation IDs. |
| NFR-OBS-003 | Background jobs shall expose status and failure information. |
| NFR-OBS-004 | Critical failures shall be monitored. |
| NFR-OBS-005 | Sensitive values shall be redacted from logs. |
| NFR-OBS-006 | Security-relevant events shall be auditable. |

# 16. MVP and release strategy

The platform has a broad vision. Attempting to implement all capabilities at full production maturity as a solo developer would create unnecessary delivery risk.

Use a controlled pilot with explicit release gates.

## 16.1 MVP definition

The MVP is the smallest credible system that validates the core product loops while preserving privacy, security and operational accountability.

It must not be reduced to a static landing page or a collection of disconnected UI screens.

## 16.2 MVP Release 1 — Core platform

<badge color="success">First implementation milestone</badge>

Required capabilities:

**Identity**
- Registration and login.
- User profiles.
- Basic roles and permissions.
- Account management.

**Suraksha Network**
- Public threat feed.
- Report submission.
- Private evidence storage.
- Report status tracking.
- Basic search and filters.

**Suraksha Verification**
- Moderator queue.
- Accept, reject and request-information decisions.
- Publication approval.
- Audit history.

**Suraksha Intelligence**
- Basic AI classification.
- Summary generation.
- Duplicate suggestions.
- Human review of AI results.

**Administration**
- Role-scoped dashboard.
- Basic user and report management.
- Audit access for authorized administrators.

**Security**
- JWT verification.
- RLS and backend authorization.
- Private Storage policies.
- Rate limiting.
- Input validation.
- Tenant isolation foundations.
- Backup and recovery procedure.

## 16.3 MVP Release 2 — Awareness and engagement

- Article management.
- Five-question quizzes.
- 80% pass threshold.
- Quiz explanations.
- Awareness token ledger.
- Basic badges.
- Weekly awareness leaderboard.
- Basic anti-abuse controls.

## 16.4 MVP Release 3 — Enterprise pilot

- Organization registration.
- Organization verification.
- Member management.
- Private organization dashboards.
- Internal incident records.
- Tenant-isolated access.
- Private assessment workspace.
- Approved synthetic scenario library.
- Baseline defensive simulation results.

## 16.5 MVP Release 4 — Assurance pilot

- Assessment registration.
- Assessment authorization.
- Defined scope.
- Initial methodology version.
- Company-hosted agent prototype.
- mTLS outbound connection.
- Signed synthetic scenario packages.
- Result integrity and replay protection.
- Preliminary V-SEC metrics.
- Confidential assessment report.
- Human assessment review.
- Certification decision workflow.
- Consent-controlled public verification.

Formal certification must not be marketed as independently validated until the methodology, governance and assessment controls have undergone appropriate independent review.

## 16.6 Deferred capabilities

| Capability | Release |
|---|---|
| Advanced threat campaign graph | V2 |
| Predictive threat forecasting | V2 |
| Public intelligence API | V2 |
| Advanced contributor reputation | V2 |
| Automated sponsor reward marketplace | V2 |
| Broad enterprise integrations | V2 |
| Large-scale threat data ingestion | V2 |
| Advanced graph intelligence | V2 |
| Multiple AI model orchestration | V2 |
| Automated certification renewal | V2 |
| Advanced reward fulfillment integrations | V2 |

# 17. Explicit MVP exclusions

Do not include these in the initial pilot unless a separate security and product review approves them:

1. Unrestricted public vulnerability exploit demonstrations.
2. Live malware execution.
3. Real payment transaction simulation.
4. Automated submission of reports to authorities.
5. Public display of confidential assessment scores without consent.
6. Unrestricted access to enterprise source code.
7. Production customer-data ingestion for ordinary assessments.
8. Unreviewed AI-generated accusations.
9. Self-service certification approval.
10. Open public uploads without file validation.
11. Automated rewards without fraud controls.
12. Unrestricted third-party AI access to private evidence.

# 18. End-to-end acceptance scenarios

These scenarios validate that the modules work together.

## Scenario A — A user reports a suspicious payment request

**Given**
- An authenticated user.
- A valid report form.

**When**
- The user submits a suspicious payment-request report.

**Then**
- A report is created.
- Evidence is stored privately.
- The report receives an ID.
- AI analysis is queued.
- The user can see the report status.
- A moderator can review it.
- It is not publicly verified automatically.

## Scenario B — AI identifies a potential duplicate

**Given**
- Two reports describing similar suspicious activity.

**When**
- AI analyzes the second report.

**Then**
- A possible relationship is suggested.
- The original submissions remain preserved.
- An authorized analyst can review the relationship.
- No confirmed campaign attribution is made without sufficient evidence.

## Scenario C — A moderator approves publication

**Given**
- A report under review.
- An authorized moderator.

**When**
- The moderator approves the report for publication.

**Then**
- The decision is recorded.
- Sensitive details are checked.
- Public visibility changes only through the approved publication workflow.
- An audit event is created.

## Scenario D — A user completes an awareness quiz

**Given**
- A published article and an eligible quiz.
- An authenticated user.

**When**
- The user answers at least four of five questions correctly.

**Then**
- The server evaluates the attempt.
- The result is stored.
- The user receives eligible awareness tokens once.
- Badge eligibility is checked.
- The transaction is auditable.

## Scenario E — A fintech creates an internal incident

**Given**
- A verified organization.
- An active authorized member.

**When**
- The member submits an internal incident.

**Then**
- The incident belongs to the correct organization.
- Other organizations cannot access it.
- Authorized organization members can view it.
- Sensitive changes are recorded.

## Scenario F — An organization completes a defensive simulation

**Given**
- An authorized organization.
- An approved synthetic scenario.
- An approved assessment scope.

**When**
- The simulation runs.

**Then**
- The system records the scenario and version.
- Results are validated.
- Metrics are calculated.
- The report remains private.
- Retesting can be scheduled.

## Scenario G — An organization requests certification

**Given**
- A completed assessment.
- Valid scope and evidence.
- A methodology version.

**When**
- The organization requests certification review.

**Then**
- Eligibility is checked.
- Mandatory criteria are evaluated.
- Independent review is performed.
- The decision is recorded.
- Only a passing organization receives certification.
- Public information is displayed only when consent permits it.

## Scenario H — An unauthorized user attempts cross-tenant access

**Given**
- Organization A and Organization B.
- A member of Organization A.

**When**
- The member requests a private resource belonging to Organization B.

**Then**
- The request is denied.
- No sensitive resource data is returned.
- The security event is recorded according to policy.

# 19. Requirement traceability

Every requirement must connect to an implementation and a test.

Use the following traceability structure:

| Field | Description |
|---|---|
| Requirement ID | Unique requirement identifier |
| Module | Owning product module |
| Priority | P0, P1, P2 or P3 |
| Design reference | Architecture or workflow section |
| API reference | Endpoint or contract reference |
| Database reference | Relevant table or schema |
| Implementation reference | Source file or component |
| Test reference | Automated test ID |
| Status | Proposed through accepted |
| Evidence | Test result, review or approval |

Example:

| Field | Example |
|---|---|
| Requirement ID | NET-005 |
| Module | Suraksha Network |
| Priority | P0 |
| Design reference | Document 05, Evidence Security |
| API reference | Report evidence upload |
| Database reference | Report evidence metadata |
| Implementation | Reports module |
| Test reference | SEC-STOR-001 |
| Status | Proposed |

The example is illustrative; no implementation is claimed.

# 20. Initial quality assurance strategy

## 20.1 Unit tests

Test:
- Validation rules.
- Permission functions.
- State transitions.
- Quiz evaluation.
- Token eligibility.
- Score calculations.
- Metric calculations.

## 20.2 Integration tests

Test:
- Supabase Auth and FastAPI integration.
- Database persistence.
- Storage authorization.
- Background processing.
- AI result persistence.
- Organization membership.
- Assessment result ingestion.

## 20.3 End-to-end tests

Test:
- Registration and login.
- Report submission.
- Moderation and publication.
- Awareness article and quiz.
- Enterprise incident creation.
- Tenant isolation.
- Assessment submission and review.

## 20.4 Security tests

Test:
- Invalid and expired JWTs.
- Unauthorized resource access.
- Cross-tenant access.
- Privilege escalation.
- Evidence download restrictions.
- Duplicate reward requests.
- Malicious uploads.
- Prompt injection.
- Invalid assessment packages.
- Replayed assessment results.

## 20.5 Release acceptance

A feature is accepted only when:
- Its requirements are approved.
- Its implementation is complete.
- Its expected behavior is tested.
- Its security implications are reviewed.
- Its failure paths are considered.
- Its documentation is updated.

# 21. Product success metrics

Metrics should demonstrate whether the product is actually improving user outcomes.

## 21.1 Public network metrics

- Number of valid reports.
- Percentage of reports reviewed.
- Median review time.
- Percentage of reports with useful evidence.
- Duplicate-report rate.
- Correction and appeal rate.
- Public intelligence engagement.

## 21.2 Awareness metrics

- Article completion rate.
- Quiz participation rate.
- First-attempt pass rate.
- Repeat learning participation.
- Knowledge improvement on repeat assessment.
- Reward abuse rate.

Quiz completion alone is not proof of improved real-world safety. Include learning-outcome measurements.

## 21.3 Enterprise metrics

- Active pilot organizations.
- Authorized incidents submitted.
- Simulation completion rate.
- Detection precision and recall.
- False-positive and false-negative rates.
- Retest improvement.
- Organization satisfaction.

## 21.4 Assurance metrics

- Assessments completed.
- Assessments requiring remediation.
- Retest completion rate.
- Mandatory criterion failure rate.
- Certification decision turnaround.
- Review disagreement rate.
- Certification expiry and revocation events.

Do not optimize certification pass rates. The goal is reliable assessment, not maximizing the number of badges.

# 22. Open product decisions

The following require approval before their respective capabilities become production-ready:

1. Anonymous reporting policy.
2. Report attachment limits and supported file types.
3. Public feed publication standards.
4. Moderator staffing and review service levels.
5. Trusted-source admission criteria.
6. AI model providers and data-processing terms.
7. Research reputation calculation.
8. Awareness token values.
9. Quiz attempt and cooldown policies.
10. Weekly reward budget and eligibility.
11. Enterprise organization verification process.
12. Industry-specific assessment profiles.
13. V-SEC score calibration.
14. Certification validity period.
15. Independent certification reviewer quorum.
16. Assessment-agent certificate authority.
17. Evidence retention and deletion periods.
18. Pilot organization selection criteria.
19. Pilot incident response ownership.
20. Legal and regulatory review requirements.

These decisions must be documented in an approved decision register rather than assumed.

# 23. Development sequence and dependency graph

The following order minimizes rework:

```mermaid id="q9m1oe"
flowchart TD
    A[Requirements Approval] --> B[Architecture and Data Model]
    B --> C[Authentication and RBAC]
    C --> D[Organization and Tenant Model]
    D --> E[Report and Evidence Workflows]
    E --> F[Moderation and Audit]
    F --> G[AI Intelligence]
    G --> H[Awareness and Quizzes]
    D --> I[Enterprise Workspace]
    I --> J[Defensive Simulations]
    J --> K[Assessment Agent]
    K --> L[Scoring and Reports]
    L --> M[Independent Certification Governance]
    M --> N[Controlled Pilot]
```

This is a dependency guide, not a requirement to finish every feature before beginning the next.

# 24. What You Must Do

## Task 1 — Save the document

Save this document as:

`docs/07-functional-requirements-and-mvp-scope.md`

## Task 2 — Create the requirements register

Create:

`docs/requirements-register.md`

Include:
- Requirement ID.
- Description.
- Priority.
- Status.
- Owner.
- Design reference.
- Test reference.
- Completion evidence.

Do not manually duplicate requirements with different wording. Use the IDs in this document as the source of truth until formally revised.

## Task 3 — Establish the first milestone

Your first implementation milestone should be:

**Identity + Authorization + Organization Foundation + Report Submission.**

Completion should demonstrate:
- A user can register and log in.
- Roles are assigned by trusted backend processes.
- An organization can be created and verified through the approved process.
- Membership is tenant-scoped.
- A user can submit a report.
- Evidence is stored privately.
- A moderator can review it.
- Unauthorized access is denied.
- Sensitive actions are audited.

## Task 4 — Build a requirements traceability matrix

Create:

`docs/requirements-traceability-matrix.md`

Connect each approved requirement to:
- API.
- Database.
- UI.
- Backend service.
- Security control.
- Test case.

## Task 5 — Validate requirements before coding

For each P0 requirement:
1. Confirm the expected user outcome.
2. Confirm its workflow.
3. Confirm its API contract.
4. Confirm its database dependencies.
5. Confirm its authorization rules.
6. Define its acceptance test.

Resolve contradictions between Documents 03, 04, 05, 06 and 07 before final implementation.

## Task 6 — Track implementation honestly

Use these statuses:

- Proposed.
- Approved.
- Designed.
- Implemented.
- Unit tested.
- Integration tested.
- Security tested.
- Accepted.

Do not mark a requirement accepted merely because a UI screen exists.

# 25. Final status

**Document 07 status: Proposed functional requirements and MVP scope baseline.**

This document establishes a structured scope for V**SURAKSHA**. It has not yet been approved by external stakeholders, implemented, load-tested or independently security-reviewed.

The performance figures, scoring weights, release boundaries and policy thresholds are proposed targets and require validation before production commitments.

**Next document: Document 08 — Technical Stack, Development Environment and Repository Engineering Specification.**