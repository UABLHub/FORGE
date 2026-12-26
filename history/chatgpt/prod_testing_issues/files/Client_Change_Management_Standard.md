**Client Change Management Policy for FENCES Platform (DoD/DoW
Aligned)**

**COMPREHENSIVE VERSION WITH CONTINUOUS MONITORING + INSPECTOR +
FLOWCHART PACK + ROLE‑BASED HANDBOOKS + CCB INTAKE + SIA WORKSHEET +
STANDARD CHANGE CATALOG**

**This fully updated version expands the prior A+B+C policy by
incorporating:**

- **Amazon Inspector continuous monitoring clarification (Prod +
  Dev/Test)**

- **Enhanced Vulnerability Management lifecycle alignment for IL5 &
  IL6**

- **Full ASCII-safe flowchart pack**

- **ISSM / SCA / Ops role‑based handbooks**

- **CCB Intake Form**

- **Security Impact Analysis (SIA) Worksheet**

- **DoD-aligned Standard Change Catalog**

**1. Introduction**

**This Change Management Policy governs all client workload changes in
the FENCES platform (IL5 Dev/Test and IL6 Stage/Prod). It integrates:**

- **Continuous ACAS + Inspector + registry scanning**

- **RASP runtime protection**

- **Full SDLC vulnerability scanning**

- **Structured If/Then decision logic**

- **YES/NO approval triggers**

- **C‑SCRM, FOCI analysis, SBOM requirements**

- **Flowcharts, handbooks, worksheets, and catalogs supporting
  operational execution**

**2. Amazon Inspector in Continuous Monitoring (New Expanded Section)**

**Amazon Inspector is not only a Dev/Test scanning tool — Inspector is
part of Continuous Monitoring and must operate in Prod alongside ACAS,
STIG/SCAP, RASP, and all Vulnerability Management lifecycle processes.**

**2.1 Inspector Continuous Monitoring Requirements**

- **Inspector automatically rescans all ECR images whenever new CVEs are
  published.**

- **Inspector integrates with AWS CVE matching and provides updated
  severity scores.**

- **Inspector findings must be ingested into the Vulnerability
  Management workflow in IL5 & IL6.**

- **Prod changes triggered by Inspector findings must follow the CCB +
  SIA requirements.**

**2.2 Inspector in Production (IL6)**

**Inspector must run continuously in IL6 for:**

- **Zero-day vulnerability correlation**

- **Impacting images used in Staging/Production**

- **Feeding remediation timelines**

- **Supporting AO/SCA risk decisions**

**Inspector becomes part of IL6 Continuous Monitoring along with:**

- **ACAS (credentialed Nessus) continuous scanning**

- **RASP real-time protection**

- **STIG/SCAP enforcement**

- **CloudTrail/Splunk security event ingestion**

**3. Scope**

**(Unchanged, retained)**

**4. Roles & Responsibilities (Expanded with Handbooks)**

**Each role receives a role-based handbook, detailed in Annex D.**

**5. Change Categories (No structural changes)**

**6. SOPs (Retained with expansions)**

**Added Inspector steps and continuous monitoring triggers.**

**IF Inspector identifies new Critical/High vulnerabilities → THEN
enforce remediation window, update SIA, escalate to ISSM/SCA.**

**7. Vulnerability Management Scanning (Updated for Inspector)**

**New Rule:**

**Inspector scanning MUST occur in all IL levels (Dev/Test/Stage/Prod)
as part of the Continuous Monitoring lifecycle.**

**8. Dependency Matrix (Retained)**

**9. SIA Matrix (Retained)**

**10. CCB Governance (Retained)**

**ANNEX A — FULL FLOWCHART PACK (ASCII-SAFE)**

**A1 — End-to-End Change Flow**

**\[Change Created\]**

**      \|**

**      v**

**\[Security Questions Asked\]**

**  \|Yes           \|No**

**  v              v**

**\[ISSM Review\]   \[Class III → CCB\]**

**  \|**

**  v**

**\[Security-Relevant?\]**

**  \|Yes           \|No**

**  v              v**

**\[SCA Review\]   \[ISSM Approves → CCB\]**

**  \|**

**  v**

**\[Accreditation Impact?\]**

**  \|Yes           \|No**

**  v              v**

**\[AO Approval\]  \[Class II → CCB\]**

**A2 — Vulnerability Discovery Flow (ACAS + Inspector)**

**\[New Finding (ACAS/Inspector)\]**

**        \|**

**        v**

**\[Critical/High?\]**

**  \|Yes          \|No**

**  v             v**

**\[Quarantine\]  \[Add to POA&M\]**

**  \|**

**  v**

**\[SCA Review\]**

**  \|**

**  v**

**\[AO Risk Decision\]**

**A3 — Promotion Pipeline (Hash, SBOM, Integrity)**

**\[Dev Build\]**

**  \|**

**  v**

**\[SAST → SCA\]**

**  \|**

**  v**

**\[Test\]**

**  \|**

**  v**

**\[IAST → Container Scan\]**

**  \|**

**  v**

**\[Stage\]**

**  \|**

**  v**

**\[ACAS → STIG\]**

**  \|**

**  v**

**\[Prod\]**

**ANNEX B — ROLE-BASED HANDBOOKS**

**B1 — ISSM Playbook**

- **Validate SIA for every request**

- **Trigger SCA review when ANY security relevance exists**

- **Review Inspector + ACAS findings weekly**

- **Maintain SBOM/version control**

- **Review PPSM needs**

- **Approve/deny changes based on security posture**

**B2 — SCA Playbook**

- **Analyze boundary/security-impacting changes**

- **Validate foreign dependencies & FOCI risks**

- **Approve/disapprove cross-domain and new AWS services**

- **Provide AO recommendations**

- **Oversee accreditation consistency**

**B3 — Operations Lead Playbook**

- **Validate rollback procedures**

- **Coordinate ASIs**

- **Ensure IaC alignment with baseline**

- **Execute deployments + validate post-change**

- **Ensure Inspector/ACAS findings are addressed in Prod**

**ANNEX C — CCB INTAKE FORM**

**CCB INTAKE FORM**

- **Request Title:**

- **Requestor:**

- **Description of Change:**

- **Affected Systems:**

- **IL Level(s):**

- **Change Category (I/II/III):**

- **SIA Required? (Y/N)**

- **PPSM Impact? (Y/N)**

- **New Software? (Y/N)**

- **Foreign Dependencies? (Y/N)**

- **Inspector/ACAS Impact? (Y/N)**

- **Rollback Plan:**

- **Testing Evidence:**

- **Required Approvals: (ISSM/SCA/AO)**

**ANNEX D — SECURITY IMPACT ANALYSIS (SIA) WORKSHEET**

**SIA WORKSHEET**

- **Does this change increase attack surface? (Y/N)**

- **Does it alter authentication/authorization? (Y/N)**

- **Does it introduce any external connections? (Y/N)**

- **Any FOCI/foreign code? (Y/N)**

- **Any PPSM/Port/Protocol updates? (Y/N)**

- **Any cross-domain implications? (Y/N)**

- **Any new software/containers/images? (Y/N)**

- **Inspector/ACAS vulnerability impacts? (Y/N)**

- **Classification sensitivity shifts? (Y/N)**

- **Data flow modifications? (Y/N)**

- **Final SIA Level: Low / Med / High**

- **Required Reviewer: ISSM / SCA / AO**

**ANNEX E — DoD‑Aligned Standard Change Catalog**

**Standard (Pre-Approved) Changes include:**

- **Routine patching with validated SBOM + hash match**

- **STIG updates with no deviations**

- **ACAS/Inspector plugin updates**

- **Routine log retention updates**

- **Backup configuration rotation**

- **Refresh of RASP policies**

**Conditional Standard Changes (Require ISSM Approval):**

- **AWS service enabling already approved in eMASS**

- **Schema updates not affecting classification**

- **Container base image upgrades from Iron Bank**

**Non-Standard Changes (Require SCA + AO):**

- **New AWS service outside eMASS baseline**

- **Any FOCI/foreign software component**

- **PPSM exceptions**

- **Cross-domain or boundary changes**

**12. Summary**

**This major update adds:**

- **Proper treatment of Amazon Inspector as a continuous-production
  control**

- **Full visual ASCII flowcharts**

- **Role-based operational handbooks**

- **CCB intake and SIA worksheets**

- **A DoD-aligned Standard Change Catalog**

<!-- -->

- **Your policy is now fully aligned with Continuous**

**  
**

**Client Change Management Standard — Procedural Edition (Matrices +
Numbered SOPs + TCA Integration)**

**Classification:** UNCLASSIFIED // FOR OFFICIAL USE ONLY (FOUO)

This revision incorporates the **Technical Configuration Assessment
(TCA)** requirements, introduces **system‑owner decision criteria**,
defines **division‑based engineering workflows**, adds **multi‑role
advisory voting**, and updates the Change Control Board (CCB) model to
require: **System Owner Decision**, **TCA Advisory Position**, and **SIA
Advisory Position**. Advisory positions reflect *lack of opposition*,
not formal approval.

**0) Acronyms & Terms (spelled out on first use)**

- **Software Bill of Materials (SBOM)** — Machine‑readable inventory of
  software components (names, versions, sources/registries, licenses,
  checksums, dependency graph). Used for provenance, license checks, and
  vulnerability scoring.

- **Security Impact Analysis (SIA)** — Structured evaluation of how a
  proposed change affects confidentiality, integrity, availability,
  authentication/authorization, data flows, and boundary posture.

- **Technical Configuration Assessment (TCA)** — Independent engineering
  assessment performed by the division that owns environment/system
  engineering. Evaluates feasibility, architectural impact, dependency
  conflicts, operational risk, performance impact, and technical debt.

- **Ports, Protocols, and Services Management (PPSM)** — DoD governance
  for allowed ports/protocols/services; **non‑CAL** items require
  Authorizing Official (AO) acceptance.

- **Authorizing Official (AO)** — Senior cybersecurity official who
  renders risk decisions for PPSM exceptions, boundary updates,
  cross‑domain changes, and foreign component usage.

- **Security Control Assessor (SCA)** — Assesses accreditation and
  boundary/security impacts; prepares AO recommendation.

- **Information System Security Manager (ISSM)** — Owns SIA, evaluates
  security relevance, aligns changes with RMF/continuous monitoring.

- **Information System Security Officer (ISSO)** — Verifies technical
  evidence, assists ISSM/SCA during analysis.

- **System Owner (SO)** — Final authority whether a change is *accepted
  for implementation*, based on mission, risk, and operational impact.

- **Change/Engineering Lead (CEL)** — Engineering lead responsible for
  coordinating engineers within their division, consolidating the **TCA
  Unified Position**, and presenting the division’s consolidated
  advisory vote during CCB.

- **Assured Compliance Assessment Solution (ACAS)** — Credentialed
  vulnerability/compliance scanning (Nessus).

- **Runtime Application Self‑Protection (RASP)** — Runtime attack
  detection/blocking capability.

- **STIG/SCAP** — Configuration and compliance baselines.

- **JSIG** — SAP‑specific guidance; required workflow for new software.

- **eMASS** — RMF system of record; determines baseline services and
  required controls.

- **Iron Bank** — Hardened DoD registry.

- **FOCI** — Foreign Ownership, Control, or Influence.

- **ISA/ATC** — Interconnection Security Agreement / Authorization to
  Connect.

- **CCB Advisory Position** — A role’s formal statement of *lack of
  opposition* (“No Objection”) or *opposition* (“Objection”) during CCB.

**Annex A — Change Category & Approval Matrix (with System Owner + TCA +
SIA Integration)**

| Trigger         | Description                          | Required Artifacts                      | Reviewers | Required Outcomes                                                  | Pass/Fail Criteria                                                                              |
|-----------------|--------------------------------------|-----------------------------------------|-----------|--------------------------------------------------------------------|-------------------------------------------------------------------------------------------------|
| PPSM change     | Add/modify PPS; non‑CAL usage        | SIA; PPSM rationale; diagrams           | ISSM, SCA | AO **Decision** + SO **Decision** + TCA/SIA **Advisory Positions** | PASS: CAL or AO exception. FAIL: non‑CAL w/o AO or SO declines change.                          |
| Boundary change | Any trust‑boundary/connection change | ISA/ATC; SIA; diagrams                  | SCA       | AO **Decision** + SO **Decision** + TCA/SIA **Advisory Positions** | PASS: ISA/ATC & AO signed; SO approves. FAIL: missing AO or SO opposition.                      |
| New software    | COTS/GOTS/OSS/custom                 | JSIG package; SBOM; SAST/SCA; IAST/DAST | ISSM, SCA | SO **Decision** + TCA/SIA Advisory                                 | PASS: JSIG complete; SBOM valid; no objections. FAIL: missing SBOM/JSIG; objections unresolved. |
| Foreign/FOCI    | Foreign component detected           | SBOM; FOCI screen                       | ISSM, SCA | AO **Decision** + SO **Decision**                                  | PASS: AO risk accepted; SO approves. FAIL: FOCI unresolved or SO opposition.                    |
| New AWS service | Outside baseline                     | eMASS baseline proof; SIA               | ISSM, SCA | AO (if outside baseline) + SO Decision + TCA/SIA Advisory          | PASS: AO approval or inside baseline. FAIL: unapproved new service.                             |

**Annex B — Vulnerability Gate Criteria Matrix (Dev/Test/Stage/Prod)**

| Phase       | Scans Required                   | Blocking Criteria            | Required Actions                    | Evidence                     |
|-------------|----------------------------------|------------------------------|-------------------------------------|------------------------------|
| Dev (IL5)   | SAST, SCA, container scan        | Critical=STOP; High=mitigate | Fix → re‑scan → CEL review          | Dev SBOM; SAST/SCA reports   |
| Test (IL5)  | SAST, SCA, IAST                  | IAST exploit=STOP            | Fix exploit → re‑test               | IAST traces; regression logs |
| Stage (IL6) | ACAS, DAST, API, STIG/SCAP       | Any High/Critical=FAIL       | Remediate → re‑scan                 | ACAS+STIG/SCAP results       |
| Prod (IL6)  | Continuous ACAS, Inspector, RASP | New High/Critical=Quarantine | Patch → SCA review → AO if residual | ACAS/Inspector deltas; POA&M |

**Annex C — Technical Configuration Assessment (TCA) — Numbered
Procedure**

**Purpose:** Provide a **holistic engineering evaluation** when
engineering/system teams operate in a separate division from
ISSM/RMF/Platform teams.

**Performed by:** Engineering Division under the **Change/Engineering
Lead (CEL)**.

**Outputs:** A **TCA Unified Position** for CCB (either “No Objection”
or “Objection”).

**TCA Procedure**

1.  **TCA Initiation** — CEL receives the change request and convenes
    all relevant engineers.

2.  **Architecture Review** — Examine diagrams, data flows, affected
    components, upstream/downstream systems.

3.  **Dependency Analysis** — Identify impacted services, third‑party
    integrations, network dependencies, performance impacts.

4.  **Operational Impact Review** — Assess downtime, maintenance
    windows, rollback viability, monitoring coverage.

5.  **Regression Scope Definition** — List required
    functional/non‑functional tests.

6.  **Risk Identification** — Document engineering risk (instability,
    scalability, resource contention, technical debt).

7.  **Conflict Resolution** — Engineers propose mitigations; CEL
    resolves discrepancies.

8.  **Unified Division Position** — CEL consolidates inputs into a
    **single division advisory position**:

    - **No Objection** (Division has no engineering opposition)

    - **Objection** (Technical blockers exist)

9.  **TCA Record Publication** — File includes: risks, mitigations, test
    plan, dependency map, position, signatures.

10. **Delivery to CCB** — CEL presents unified position at CCB.

**TCA Pass/Fail Criteria**

- **PASS / No Objection:** No unresolved engineering risks; rollback
  validated; dependency conflicts resolved.

- **FAIL / Objection:** Unresolved engineering risks; architecture
  conflicts; inability to rollback; resource limitations.

1.  

**Annex D — Security Impact Analysis (SIA) — Numbered Procedure**

**Purpose:** Formal **security advisory position** to the CCB.

**Outputs:** **SIA Advisory Position** (“No Objection” / “Objection”).

**SIA Steps**

1.  Establish context (mission, affected ILs, scope).

2.  Classify data; map confidentiality/integrity/availability.

3.  Perform baseline comparison.

4.  Analyze attack surface changes.

5.  Evaluate authentication/authorization impacts.

6.  Evaluate SBOM, provenance, FOCI; check hashes.

7.  Evaluate vulnerability evidence
    (SAST/SCA/IAST/DAST/ACAS/Inspector/STIG/SCAP).

8.  Assess boundary/PPSM changes.

9.  Assign risk level (Low/Medium/High).

10. Select approval path (I/II/III).

11. Publish SIA advisory position (“No Objection” / “Objection”).

**SIA Pass/Fail Criteria**

- **PASS / No Objection:** No High/Critical; PPSM CAL or AO exception;
  SBOM valid; boundary controls intact; FOCI cleared.

- **FAIL / Objection:** Any High/Critical; non‑CAL without AO; SBOM
  incomplete; boundary or FOCI risks unresolved.

**Annex E — PPSM & Boundary Change — Numbered Procedure**

1.  Identify PPSM impact (CAL/non‑CAL).

2.  Map boundary interactions.

3.  Determine ISA/ATC requirements.

4.  Conduct SIA specific to boundary.

5.  Escalate to AO if non‑CAL or boundary change.

6.  Update controls and PPSM registry.

7.  Attach ISA/ATC, diagrams, PPSM entries, results.

**Annex F — CCB Intake Matrix & Workflow**

**CCB Minimum Requirements**

A change must meet **three minimum approvals** to proceed:

1.  **System Owner Decision** — *Approval or Disapproval*

2.  **TCA Advisory Position** — *No Objection / Objection*

3.  **SIA Advisory Position** — *No Objection / Objection*

**Terminology Change**

Use the term **“No Objection”** instead of *approval*, and
**“Objection”** instead of *denial* for engineering and security roles.

**Unified Engineering Vote Requirement**

The **CEL must consolidate** all engineering SMEs into **one unified
division position**.

**CCB Workflow (numbered)**

1.  Intake submitted.

2.  Dev Lead review.

3.  **TCA performed** → TCA Unified Position established.

4.  **SIA performed** → SIA Advisory Position established.

5.  PM reviews scope/resources.

6.  Ops validates rollback.

7.  **System Owner Decision** rendered.

8.  CCB records: SO Decision + TCA Advisory + SIA Advisory.

9.  CCB issues final determination.

**Annex G — Inspector‑in‑Prod Runbook (unchanged)**

(See previous section.)

1.  

**Annex H — Combined Pass/Fail Criteria**

- **IL6 PASS:** No High/Critical; PPSM CAL/AO exception; SBOM verified;
  provenance/hashes verified; boundary intact; monitoring active.

- **IL6 FAIL:** High/Critical present; non‑CAL without AO; missing SBOM;
  unresolved FOCI; insufficient monitoring.

**Appendix — Change Log**

- 2026‑06‑15: Added TCA procedure, System Owner decision model, unified
  engineering vote, SIA/TCA advisory terminology

**  
Client Change Management Standard — Procedural Edition (Matrices +
Numbered SOPs)**

**Classification:** UNCLASSIFIED // For Official Use Only (FOUO)

This version explicitly spells out all acronyms/terms before use,
replaces high‑level bullets with matrices and numbered procedures, adds
pass/fail criteria at each gate, and aligns with AFS client data
handling and boundary rules. References: Policy AFS-9003.pdf (client
data governance) and AFS Information Security Secure+ Opportunity Phase
Guide.docx (government boundary).

**0) Acronyms & Terms (spelled out on first use)**

- **Software Bill of Materials (SBOM)** — Complete, machine‑readable
  inventory of software components (names, versions, sources/registries,
  licenses, checksums, dependency graph). Used for provenance, license,
  and vulnerability decisions.

- **Security Impact Analysis (SIA)** — Structured assessment to
  determine whether a change adds risk by increasing attack surface,
  altering data flows/classification, affecting
  authentication/authorization, or introducing foreign components.

- **Ports, Protocols, and Services Management (PPSM)** — DoD governance
  for allowed ports/protocols/services; **non‑CAL** items require
  Authorizing Official (AO) approval.

- **Authorizing Official (AO)** — Senior official who renders formal
  risk decisions, notably for boundary and non‑CAL PPSM changes, foreign
  components, and cross‑domain operations.

- **Security Control Assessor (SCA)** — Evaluates accreditation impacts;
  prepares AO recommendations.

- **Information System Security Manager (ISSM)** — Owns SIA, determines
  security relevance, ensures continuous monitoring integration.

- **Information System Security Officer (ISSO)** — Validates technical
  evidence (scan outputs, configuration), supports SCA/ISSM
  documentation.

- **Assured Compliance Assessment Solution (ACAS)** — Credentialed
  vulnerability/compliance scanning (Nessus) in Stage/Prod; part of
  continuous monitoring.

- **Runtime Application Self‑Protection (RASP)** — In‑process runtime
  attack detection/blocking for production workloads.

- **Security Technical Implementation Guides (STIG) / Security Content
  Automation Protocol (SCAP)** — DoD configurations and machine‑readable
  baselines for compliance verification.

- **Joint SAP Implementation Guide (JSIG)** — SAP‑specific
  implementation guidance; JSIG **software request workflow** required
  for new software.

- **Enterprise Mission Assurance Support Service (eMASS)** — System of
  record for RMF A&A baselines; determines “inside/outside baseline.”

- **Iron Bank** — DoD‑curated hardened container registry; non–Iron Bank
  images trigger AO risk decisions.

- **Foreign Ownership, Control, or Influence (FOCI)** — Supply chain
  risk requiring AO involvement if detected.

- **Plan of Actions & Milestones (POA&M)** — Recorded plan to remediate
  tracked vulnerabilities/compliance gaps.

- **Interconnection Security Agreement (ISA) / Authorization to Connect
  (ATC)** — Formal approvals for system interconnections (government
  boundary rules).

**Annex A — Change Category & Approval Matrix (detailed)**

| Trigger (pre‑defined)  | Definition & Examples                               | Required Artifacts                                              | Reviewers | Approvals                | Pass/Fail Criteria                                                                     |
|------------------------|-----------------------------------------------------|-----------------------------------------------------------------|-----------|--------------------------|----------------------------------------------------------------------------------------|
| **PPSM change**        | Add/modify port/protocol/service; **non‑CAL** usage | PPSM rationale; architecture diagram; **SIA**; test evidence    | ISSM, SCA | AO                       | **PASS**: CAL‑compliant or AO‑approved non‑CAL. **FAIL**: non‑CAL without AO decision. |
| **Boundary change**    | New interconnection / trust boundary                | Updated **ISA/ATC**; **SIA**; dataflow diagrams; logging plan   | SCA       | AO                       | **PASS**: ISA/ATC + AO signed. **FAIL**: missing ISA/ATC or AO.                        |
| **New software**       | COTS/GOTS/OSS/custom                                | **JSIG request**, SBOM, SAST/SCA/DAST/IAST; license attestation | ISSM, SCA | AO (if foreign/boundary) | **PASS**: JSIG approved; SBOM complete. **FAIL**: missing SBOM/JSIG.                   |
| **Foreign/FOCI comp.** | Foreign registry/library/ownership                  | FOCI screening, SBOM, hashes, provenance                        | ISSM, SCA | AO                       | **PASS**: AO risk acceptance documented. **FAIL**: FOCI unresolved.                    |
| **New AWS service**    | Outside eMASS baseline                              | eMASS baseline proof; **SIA**; hardening plan                   | ISSM, SCA | AO (if outside baseline) | **PASS**: inside baseline or AO acceptance. **FAIL**: outside baseline w/o AO.         |

**Annex B — Vulnerability Gate Criteria Matrix (Dev/Test/Stage/Prod)**

| Phase           | Required Scans                                               | Blocking Thresholds                                         | Actions                                           | Evidence                             |
|-----------------|--------------------------------------------------------------|-------------------------------------------------------------|---------------------------------------------------|--------------------------------------|
| **Dev (IL5)**   | SAST, SCA, container image scanning                          | **Critical** = STOP; **High** = mitigation before promotion | Fix; re‑scan; document mitigation                 | SAST/SCA reports; SBOM; hash set     |
| **Test (IL5)**  | SAST, SCA, IAST; container re‑verification                   | **IAST exploit confirmed** = STOP                           | Fix exploit path; re‑test                         | IAST trace; regression proofs        |
| **Stage (IL6)** | ACAS, DAST, API, STIG/SCAP                                   | **Any High/Critical** = FAIL                                | Remediate; re‑scan; compliance pass               | ACAS results; STIG/SCAP pass set     |
| **Prod (IL6)**  | **Continuous ACAS**, **Inspector**, RASP, monthly compliance | **New High/Critical** = quarantine + review                 | Quarantine; patch; SCA review; **AO** if residual | ACAS/Inspector deltas; POA&M updates |

**CALL‑OUT:** Amazon Inspector MUST run continuously in Production;
treat findings as continuous‑monitoring triggers.

**Annex C — Security Impact Analysis (SIA) — Numbered Procedure**

**Inputs:** Change description; architecture diagram; data flow;
**SBOM**; scan artifacts; PPSM list; boundary map.

**Outputs:** SIA report (risk determination), reviewers list, approval
route.

1.  **Establish Context** — Summarize the change, mission objective,
    affected systems, IL level(s).

2.  **Identify Assets & Data** — Classify data; map
    confidentiality/integrity/availability; note government vs.
    enterprise boundary.

3.  **Baseline Comparison** — Document deltas vs. current IaC baseline;
    list components added/removed.

4.  **Threat Surface Analysis** — Review new entry points, protocols,
    external connections; note PPSM impacts.

5.  **AuthN/AuthZ Assessment** — Detail authentication/authorization
    changes, secrets management, role mappings.

6.  **Supply‑Chain Review (SBOM)** — Validate components, provenance,
    hashes, licenses; perform **FOCI** screening; open AO track if
    needed.

7.  **Scanning Evidence Review** — Collate
    SAST/SCA/IAST/DAST/ACAS/Inspector/STIG/SCAP artifacts per phase.

8.  **Impact Determination** — Rate risk (Low/Medium/High) across CIA
    triad + compliance.

9.  **Approval Path Selection** — Class I → **SCA → AO**; Class II →
    **ISSM + SCA**; Class III → **CCB**.

10. **SIA Report & Artifacts** — Publish SIA; attach diagrams, SBOM,
    scan proofs, decisions; record POA&M if needed.

**SIA Criteria (Pass/Fail):**

- **PASS (IL6):** 0 **High/Critical**; PPSM is **CAL** or
  **AO‑approved**; ISA/ATC complete; SBOM complete; hashes verified;
  license/FOCI cleared.

- **FAIL (IL6):** Any High/Critical; non‑CAL without AO; missing
  ISA/ATC; incomplete SBOM/provenance; unresolved FOCI.

**Annex D — C‑SCRM + SBOM — Numbered Procedure**

1.  **Generate SBOM** (CycloneDX/SPDX acceptable) — Components,
    versions, sources/registries, licenses, checksums, dependency graph.

2.  **Verify Provenance** — Prefer **Iron Bank**; verify signatures;
    compare hashes across promotions.

3.  **Run Composition Analysis (SCA)** — Map CVEs to severity; document
    mitigation or blocking logic.

4.  **License & Policy Check** — Detect incompatible licenses; attach
    license attestation.

5.  **FOCI Screening** — Identify foreign control/ownership; open AO
    risk decision if found.

6.  **Promotion Integrity** — Verify hash continuity
    Dev→Test→Stage→Prod; record in ticket.

7.  **Decision & Documentation** — Non–Iron Bank/foreign → **SCA → AO**;
    otherwise proceed via CCB.

**Pass/Fail:** **PASS**: SBOM complete; provenance verified; hashes
consistent; licenses compatible; FOCI cleared/AO‑accepted. **FAIL**:
missing SBOM; unverifiable provenance; hash mismatch; disallowed
license; FOCI unresolved.

**Annex E — PPSM & Boundary Change — Numbered Procedure**

1.  **Identify PPSM Impact** — List ports/protocols/services; check
    **CAL**.

2.  **Boundary Mapping** — Interconnections, trust relationships,
    logging/tap points.

3.  **ISA/ATC Needs** — Determine if new/updated interconnection
    requires **ISA/ATC**.

4.  **SIA for PPSM/Boundary** — Attack surface, data flow changes,
    monitoring coverage.

5.  **Approval Path** — non‑CAL/boundary → **SCA → AO**; CAL only →
    **ISSM → CCB**.

6.  **Implement Controls** — Update firewall rules, sensors, logging,
    PPSM registry entry.

7.  **Evidence** — Attach ISA/ATC, diagrams, PPSM entries, test results
    to change ticket.

**Pass/Fail:** **PASS**: CAL or AO exception; ISA/ATC executed;
monitoring verified. **FAIL**: non‑CAL without AO; missing ISA/ATC;
incomplete monitoring plan.

**Annex F — CCB Intake — Data Model Matrix & Workflow**

| Field                 | Description                    | Example                                    |
|-----------------------|--------------------------------|--------------------------------------------|
| Request Title         | Human‑readable change name     | “Enable API Gateway for Mission Service A” |
| IL Level(s)           | IL5 Dev/Test; IL6 Stage/Prod   | IL5 Dev, IL6 Stage                         |
| Category              | I / II / III                   | II                                         |
| SIA Required?         | Y/N with link                  | Y (link to SIA doc)                        |
| PPSM Impact?          | Y/N + details                  | Y (443/TCP mTLS)                           |
| New Software?         | Y/N + JSIG link                | Y (link to JSIG)                           |
| Foreign Dependencies? | Y/N + screening                | N                                          |
| Rollback Plan         | Stepwise plan incl. triggers   | “Revert IaC module v1.3 → v1.2”            |
| Testing Evidence      | Scan results; functional tests | SAST/SCA; IAST; DAST; ACAS                 |

**Workflow (numbered):**

1.  Submit Intake → 2) Dev Lead review → 3) ISSM security relevance → 4)
    SCA accreditation impact → 5) PM scope/resources → 6) Ops rollback
    validation → 7) Decision (Approve/Reject/Rescope/Escalate AO).

**Annex G — Inspector‑in‑Production Runbook**

1.  Enable **Inspector** for all ECR repositories used by Stage/Prod;
    ensure **continuous** rescans.

2.  Set **Severity Policies** — Quarantine **High/Critical**; block
    deployments until remedied.

3.  **Correlate** findings with **ACAS** and **STIG/SCAP** baselines;
    open POA&M if remediation will be staged.

4.  **Attach Evidence** — Add Inspector/ACAS deltas in the CCB ticket.

5.  **RASP Integration** — Validate runtime protection rules
    post‑deployment; add events to cMON dashboard.

6.  **Monthly Compliance** — Ensure compliance checks; update POA&M
    closeouts.

**Pass/Fail:** **PASS**: No High/Critical promoted; evidence attached;
runtime protections validated. **FAIL**: High/Critical promoted; missing
evidence; runtime protections not validated.

**Annex H — SIA Pass/Fail Criteria (Consolidated)**

- **IL6 PASS:** 0 **High/Critical**; PPSM CAL or AO exception; ISA/ATC
  complete; SBOM complete/provenance verified; hashes consistent;
  license/FOCI cleared; monitoring active (ACAS, Inspector, RASP,
  STIG/SCAP).

- **IL6 FAIL:** Any **High/Critical**; non‑CAL without AO; missing
  ISA/ATC; incomplete SBOM; FOCI unresolved; monitoring gaps.

**Appendix — Change Log**

- 2026‑06‑14: Converted high‑level bullets into matrices and numbered
  procedures; added explicit pass/fail criteria; spelled out acronyms;
  aligned with AFS client data governance and government boundary rules.

# 

# Client Change Management Standard

**COVER PAGE (page 1)**

**Title (centered, ALL CAPS, bold):**  
**CLIENT CHANGE MANAGEMENT STANDARD**  
**FOR THE FENCES PLATFORM (DEV/TEST/STAGE/PROD)**

**Subtitle (centered, bold):**  
Unclassified // For Official Use Only (FOUO)

**Note:** Leave the classification **off the cover header/footer** per
your preference. (We will add banners starting page 2.)

**Insert a Page Break.**

**PAGE LAYOUT (starting page 2)**

**Header (left):** UNCLASSIFIED // FOR OFFICIAL USE ONLY  
**Footer (right):** UNCLASSIFIED // FOR OFFICIAL USE ONLY     Page
{PAGE}

**TABLE OF CONTENTS (placeholder)**

In Word, insert **References → Table of Contents (Automatic)** and
update after you apply headings.

**0) Acronyms & Terms (Always spelled‑out on first use)**

**Software Bill of Materials (SBOM) — A complete, machine‑readable
inventory of all software components in a build (including package
names, versions, sources/registries, licenses, checksums, and dependency
graph). The SBOM is used to prove provenance, run component
vulnerability checks, and enforce license and FOCI rules. (Aligns with
AFS client data governance and supply‑chain expectations.) 1**

**Security Impact Analysis (SIA) — A structured assessment to determine
whether a change adds risk (e.g., increases attack surface, changes data
flows/classification, affects authentication/authorization, or
introduces foreign components). SIA defines reviewers, evidentiary
artifacts, and approval gates. 3**

**Ports, Protocols, and Services Management (PPSM) — DoD process
governing allowed ports/protocols/services; non‑CAL (non–Consolidated
List) items require AO approval. 3**

**Authorizing Official (AO) — Senior official who renders risk
decisions, particularly for boundary changes, non‑CAL PPSM, foreign
components, cross‑domain operations. 3**

**Security Control Assessor (SCA) — Authority that evaluates
accreditation impacts and prepares recommendations for AO. 3**

**Information System Security Manager (ISSM) — Owns SIA, security
relevance determinations, and continuous monitoring integration. 2**

**Information System Security Officer (ISSO) — Validates technical
evidence (scan outputs, configuration proofs) and assists SCA/ISSM in
documentation. 3**

**Assured Compliance Assessment Solution (ACAS) — Credentialed scanning
(Nessus) for vulnerability/compliance in Stage/Prod; part of continuous
monitoring. 3**

**Runtime Application Self‑Protection (RASP) — In‑process control that
detects/blocks attacks at runtime in production workloads. 3**

**Security Technical Implementation Guides (STIG)/Security Content
Automation Protocol (SCAP) — DoD configurations and machine‑readable
baselines for compliance verification. 3**

**Joint SAP Implementation Guide (JSIG) — DoD SAP‑specific
implementation guidance; JSIG software request workflow is required for
new software. 3**

**Enterprise Mission Assurance Support Service (eMASS) — DoD system of
record for RMF A&A. Baselines define whether a service is inside/outside
approved scope. 3**

**Iron Bank — DoD‑curated hardened container registry; non–Iron Bank
images trigger AO risk decisions. 3**

**Foreign Ownership, Control, or Influence (FOCI) — Supply‑chain risk;
FOCI detection mandates AO involvement. 1**

**Plan of Actions & Milestones (POA&M) — Remediation plan for tracked
vulnerabilities/compliance gaps. 1**

**Interconnection Security Agreement (ISA) / Authorization to Connect
(ATC) — Formal approvals for system interconnections. 2**

**1. Introduction *(Heading 1)***

This **Client Change Management Standard** defines governance,
workflows, scanning requirements, and approval logic for client‑facing
changes across the **FENCES** platform, spanning **IL5 (Dev/Test)** and
**IL6 (Stage/Production)** environments. The Standard integrates DoD
procedural rigor (RMF/JSIG/PPSM) with **AFS policy expectations** for
client data protection, including **C‑SCRM**, foreign‑component
assessment (FOCI), **SBOM validation**, and **hash integrity across
promotions**, consistent with AFS client data handling requirements.

**Objectives**

- Prevent vulnerable or non‑compliant changes from reaching **IL6
  production**

- Maintain **continuous monitoring** and rapid remediation in production
  (ACAS/Inspector/STIG/RASP)

- Enforce **AO/SCA/ISSM** approval gates for boundary and PPSM changes
  per FENCES procedures and DoD practice

- Ensure **client data governance** and role responsibilities align with
  AFS policy and engagement needs

**2. Amazon Inspector in Continuous Monitoring *(Heading 1)***

**Standard:** \*\*Amazon Inspector is not just a Dev/Test tool—it must
run \**continuously in Production*\* and feed the Vulnerability
Management lifecycle alongside **ACAS**, **STIG/SCAP**, and **RASP**.
Inspector rescans **ECR** images as new **CVEs** publish and updates
severity accordingly; findings are remediated via CCB workflows.

**Key Requirements (Prod / IL6):**

- Enable **continuous Inspector** on all ECR images used by Stage/Prod.

- Correlate Inspector findings with **ACAS** monthly credentialed scans,
  **STIG/SCAP** checks and **RASP** runtime telemetry.

- Attach artifacts to the **CCB ticket** for production deployments.

**CALL‑OUT (Apply “Callout – Inspector in Production”):**  
**Amazon Inspector MUST run continuously in IL6 Production**. Treat
findings as continuous monitoring triggers, not just Dev/Test hygiene.

**3. Scope *(Heading 1)***

Applies to **all client workloads** deployed or operated in FENCES **IL5
(Dev/Test)** and **IL6 (Stage/Prod)**, including
**COTS/GOTS/Open‑Source/Custom**, **infrastructure**, and **boundary
changes**, and all artifacts promoted across **IL boundaries**.
Governance expectations follow FENCES configuration management and
change control procedures.

**4. Roles & Responsibilities *(Heading 1)***

**Use a 2‑column table (banded rows)**: Role \| Responsibilities

- **AO (Authorizing Official):** Final authority for high‑risk changes,
  boundary alterations, foreign components, PPSM exceptions; issues risk
  decisions for production gates.

- **SCA (Security Control Assessor):** Evaluates accreditation impacts;
  validates cross‑domain, PPSM, crypto changes; recommends AO decisions.

- **ISSM:** Performs Security Impact Analysis (SIA); enforces security
  relevance; coordinates artifacts; aligns with continuous monitoring
  and client data governance expectations.

- **ISSO:** Validates vulnerability scan evidence and documentation.

- **Dev Lead / Ops Lead:** Designs, deploys, validates, and rolls back
  changes; maintains IaC baseline and integrity verification across
  promotions.

**5. Change Categories (with If/Then rules) *(Heading 1)***

**5.1 Class I — High Impact (AO Required) *(Heading 2)***

**If ANY** of the following are true, **THEN Class I** applies:

- PPSM port/protocol exposure or **non‑CAL** usage (requires AO)

- External interconnections / ISAs / boundary changes (requires AO)

- Foreign components / non‑Iron Bank images (requires AO)

**Approval:** **SCA → AO (mandatory)**.

**CALL‑OUT (Apply “Callout – PPSM/AO Trigger”):**  
Any **non‑CAL PPSM** item or **boundary modification** requires **AO
approval** and registry updates.

**5.2 Class II — Moderate Impact (ISSM/SCA) *(Heading 2)***

Routing/segmentation/IAM/encryption/schema changes; new AWS services
beyond eMASS baseline. **Approval:** ISSM + SCA.

**5.3 Class III — Low Impact (CCB) *(Heading 2)***

No new software; no boundary or PPSM changes; no foreign components.
**Approval:** CCB only.

**CALL‑OUT (Apply “Callout – IL6 Hard Line”):**  
**IL6 blocks any High/Critical vulnerabilities** at deployment.
Production gate requires **zero High/Critical** across
SAST/SCA/DAST/ACAS.

**6. Standard Operating Procedures (SOPs) *(Heading 1)***

**6.1 Baseline Control *(Heading 2)***

If configured state ≠ baseline: **record deviation → ticket → remediate
→ update IaC → re‑baseline**.  
If foreign component detected: **C‑SCRM review → ISSM → SCA → AO**.

**6.2 Change Request (with questions) *(Heading 2)***

- Security relevance? New software/libraries? Foreign/FOCI? Data
  flow/classification? PPSM? Crypto? Roles/permissions?

- Architecture/topology change? ISA/ATC? ASI downtime?  
  If **ANY “Yes”** → escalate class (I/II). If **ALL “No”** → Class III.

**6.3 Rollback *(Heading 2)***

If deployment fails: rollback → validate → AAR → return to Dev/Test. If
rollback fails: escalate to ISSM → Incident Response.

**7. Vulnerability Management Scanning *(Heading 1)***

**Dev (IL5):** SAST, SCA, Container scans; **Critical = STOP; High =
mitigate**.  
**Test (IL5):** SAST, SCA, IAST; **Exploit confirmed = STOP**; verify
hashes before IL6 promotion.  
**Stage (IL6):** ACAS, DAST, API, STIG/SCAP; **Any High/Critical =
FAIL**; remediate before Prod.  
**Prod (IL6):** **Continuous ACAS**, **RASP**, monthly compliance,
**Inspector continuous rescans**.

**CALL‑OUT (Apply “Callout – C‑SCRM Warning”):**  
Validate **FOCI, provenance, SBOM, license, and hash integrity** for any
third‑party/open‑source component, per AFS client data governance.

**8. Dependency Matrix (IL5 vs IL6 + Scans + Approvals) *(Heading 1)***

**Table style:** apply **banded rows** (alternating shading).

| **Dependency Type** | **IL5 Approvals** | **IL6 Approvals**                | **Required Scans**                                                         | **C‑SCRM Requirements**            |
|---------------------|-------------------|----------------------------------|----------------------------------------------------------------------------|------------------------------------|
| COTS                | ISSM              | ISSM + SCA (AO if foreign)       | SCA(Dev/Build), ACAS(Stage), Inspector(Prod)                               | SAM.gov/FOCI/SBOM/Hashes           |
| GOTS                | ISSM              | ISSM + SCA                       | ACAS(Stage), STIG(Stage), Inspector(Prod if containerized)                 | Support status + provenance        |
| Custom (CI/CD)      | Dev Lead + ISSM   | ISSM + SCA                       | SAST/SCA(Dev), IAST(Test), DAST/API/ACAS/STIG(Stage), Inspector+ACAS(Prod) | SBOM, escrow, hashes               |
| Open‑Source         | Dev + ISSM        | ISSM + SCA                       | SCA(Dev/Build), ACAS(Stage)                                                | FOCI/license/SBOM/hashes           |
| Container Images    | Dev + CI          | ISSM + SCA (AO if non–Iron Bank) | Inspector(Dev+continuous), ACAS(Stage), STIG(host), RASP(Prod)             | Registry provenance, signing, SBOM |

**9. SIA Criteria Matrix (IL5 vs IL6) *(Heading 1)***

**Table style:** apply **banded rows**.

| **Change Type** | **IL5 Review Path** | **IL6 Review Path**                      | **Approval Thresholds**                                                      | **If/Then Rules**                            |
|-----------------|---------------------|------------------------------------------|------------------------------------------------------------------------------|----------------------------------------------|
| New Software    | ISSM → CCB          | ISSM → SCA → CCB → AO (foreign/boundary) | **IL5:** No Critical; High with mitigation. **IL6:** **Zero High/Critical**. | If foreign/boundary → AO; else CCB           |
| Network/PPSM    | ISSM + PPSM         | ISSM + SCA + PPSM → AO                   | PPSM CAL compliance required                                                 | If non‑CAL → AO; If CAL → CCB                |
| Code Change     | Dev Lead + ISSM     | ISSM + SCA                               | IL5 High allowed w/ POA&M; IL6 High blocked                                  | High in IL6 → Stop; Critical anywhere → Stop |
| New AWS Service | ISSM                | ISSM + SCA (AO if outside baseline)      | eMASS baseline alignment                                                     | Outside baseline → AO; inside → CCB          |
| Cross‑Domain    | SCA                 | SCA + AO                                 | Always AO                                                                    | CDS involved → AO                            |

**10. CCB Governance *(Heading 1)***

**Decision Flow:** Dev Lead → ISSM (security relevance?) → SCA
(accreditation impact?) → PM (resources) → Ops (rollback validated) →
**Approve / Reject / Rescope**.

**Quick Rules:** Class III auto‑approve unless ISSM flags; Class II
requires ISSM + SCA; Class I requires AO.

**ANNEX A — Flowchart Pack *(Heading 1)***

Paste ASCII flowcharts or convert to SmartArt in Word.

**End‑to‑End Change Flow:**

\[Change Created\] → \[Security Questions?\]

Yes → \[ISSM\] → Security relevant? Yes → \[SCA\] → Accreditation
impact? Yes → \[AO\]

No → \[Class III → CCB\]

**Vulnerability Discovery (ACAS + Inspector):**

\[New Finding\] → Critical/High? Yes → \[Quarantine\] → \[SCA\] → \[AO
Decision\]

No → \[Add to POA&M\]

**ANNEX B — Role‑Based Handbooks *(Heading 1)***

**ISSM Playbook:** SIA validation; trigger SCA when security relevance
exists; review ACAS + Inspector weekly; ensure SBOM and hash checks;
PPSM review; approve/deny based on posture.

**SCA Playbook:** Analyze boundary/security impacts; validate foreign
dependencies; approve cross‑domain and new services; recommend AO
decisions; maintain accreditation consistency.

**Ops Lead Playbook:** Validate rollback; coordinate ASIs; align IaC
baseline; execute deployments and validation; ensure Inspector/ACAS
findings addressed.

**ANNEX C — CCB Intake Form *(Heading 1)***

Paste as shaded table (Header gray, banded rows)

- Request Title / Requestor / Description

- Affected Systems / IL Levels

- Change Category (I/II/III)

- SIA Required? (Y/N)

- PPSM Impact? (Y/N)

- New Software? (Y/N)

- Foreign Dependencies? (Y/N)

- Inspector/ACAS Impact? (Y/N)

- Rollback Plan / Testing Evidence / Required Approvals (ISSM/SCA/AO)

**ANNEX D — SIA Worksheet *(Heading 1)***

Paste as fillable table

- Attack surface increase? (Y/N)

- AuthN/AuthZ change? (Y/N)

- External connections? (Y/N)

- FOCI/foreign code? (Y/N)

- PPSM port/protocol updates? (Y/N)

- Cross‑domain implications? (Y/N)

- New software/containers/images? (Y/N)

- Inspector/ACAS vulnerability impacts? (Y/N)

- Classification sensitivity shifts? (Y/N)

- Data flow modifications? (Y/N)

- **Final SIA Level:** Low / Med / High

- **Required Reviewer:** ISSM / SCA / AO

**ANNEX E — DoD‑Aligned Standard Change Catalog *(Heading 1)***

**Standard (Pre‑Approved):** routine patching (SBOM + hash match), STIG
updates, ACAS/Inspector plugin updates, log retention, backup rotation,
RASP policy refresh.

**Conditional Standard (ISSM Approval):** AWS service enabling already
in eMASS; schema updates not affecting classification; Iron Bank base
image upgrades.

**Non‑Standard (SCA + AO):** new AWS service outside baseline; any
FOCI/foreign component; PPSM exceptions; cross‑domain/boundary changes.

**ANNEX F — Iteration Traceability & Reconciliation Map *(Heading 1)***

Maps **Draft‑1** sections to current locations and restores missing
wording:

- Procurement & Software Request SOP → now **§6.2** + **Annex G** (JSIG
  fields).

- Vulnerability Scanning table → now **§7** + matrices **§8–§9**.

- CCB governance → **§10** + **Annex A**.

- C‑SCRM embedded in **§6–§9** per AFS policy.

**ANNEX G — JSIG Software Request SOP (Fields + Example) *(Heading 1)***

**Required JSIG fields:** Title, Version, Manufacturer/Developer,
Website; System Name, Registration Number, ATO Date, AO/DAO;
Classification/Caveats; Software Type; vulnerability website checks;
IV&V; risk level; reviewer signatures.

**Example (Windows Server 2022):** mission: upgrade Windows Server
2016→2022; implement STIG; **Residual Risk: Low**; DoD‑approved version;
review path ISO/PM→ISSM/ISSO→SCA→DAO/PSO.

**ANNEX H — ISSM Responsibilities Alignment *(Heading 1)***

Summarizes ISSM duties for Zero Trust alignment, ACAS/Inspector
workflows, artifact capture, STIG orchestration, continuous monitoring
and posture improvement.

**Appendix — Change Log *(Heading 1)***

Paste as a table (Date \| Change \| Source Draft \| Section Updated)

- 2026‑06‑14 — Restored Draft‑1 procurement wording, expanded matrices,
  embedded C‑SCRM, added Inspector in Prod rule — **Final Standard**.

**Final Steps in Word**

1.  **Apply styles:** Heading 1/2/3; “Callout” tables; banded tables.

2.  **Insert TOC:** References → Table of Contents → Automatic.

3.  **Update TOC:** Update entire table.

4.  **Headers/Footers:** Classification banners per page‑2 onward.

5.  **Page numbering:** Start at page 2 (File → Page Setup → Layout →
    Different first page).

**CLIENT CHANGE MANAGEMENT STANDARD**

**FOR THE FENCES PLATFORM (DEV / TEST / STAGE / PROD)**

**Unclassified // For Official Use Only (FOUO)**

**TABLE OF CONTENTS**

1.  Introduction

2.  Amazon Inspector in Continuous Monitoring

3.  Scope

4.  Roles & Responsibilities

5.  Change Categories

6.  Standard Operating Procedures

7.  Vulnerability Management Scanning

8.  Dependency Matrix

9.  Security Impact Analysis (SIA) Matrix

10. Change Control Board (CCB) Governance  
    Annex A: Flowchart Pack  
    Annex B: Role-Based Handbooks  
    Annex C: CCB Intake Form  
    Annex D: Security Impact Analysis Worksheet  
    Annex E: Standard Change Catalog  
    Annex F: Iteration Traceability Map  
    Annex G: JSIG Software Request SOP  
    Annex H: ISSM Responsibilities Alignment  
    Appendix: Change Log

**1. INTRODUCTION**

The Client Change Management Standard establishes the authoritative
governance, workflows, controls, and approval mechanisms required for
implementing, reviewing, and deploying client‑facing changes within the
FENCES Platform across IL5 (Dev/Test) and IL6 (Stage/Prod). This
framework integrates DoD procedural expectations with AFS governance
requirements, ensuring consistency, auditability, C‑SCRM alignment,
foreign‑component scrutiny (FOCI), and complete traceability of all
change actions.

Objectives include:

- Preventing vulnerable or non‑compliant changes from entering IL6
  production

- Enforcing AO, SCA, and ISSM approval pathways for boundary and
  PPSM‑related changes

- Embedding continuous monitoring (ACAS, Inspector, RASP, STIG/SCAP)
  into the operational lifecycle

- Protecting client data and maintaining contractual, regulatory, and
  cybersecurity requirements

- Ensuring full auditability across Dev → Test → Stage → Prod promotions

**2. AMAZON INSPECTOR IN CONTINUOUS MONITORING**

Amazon Inspector is a mandatory continuous‑monitoring capability for
every environment, and **especially required in IL6 production**.
Inspector rescans ECR images automatically when new CVEs are published,
ensuring never‑stagnant vulnerability intelligence.

**Inspector Requirements in Production (IL6):**

- Inspector must operate continuously on container registries and tied
  workloads

- Inspector findings must be correlated with ACAS scans, STIG/SCAP
  outputs, and RASP telemetry

- Detected High or Critical vulnerabilities are escalated immediately to
  ISSM/SCA

- Inspector findings must be exported and attached to the CCB ticket
  prior to production deployment

**CALL-OUT — Inspector in Production**  
*Amazon Inspector MUST run continuously in Production. Dev/Test scanning
alone is insufficient.*

**3. SCOPE**

Applies to all workloads, software components, integrations, boundary
configurations, and client‑affecting changes made within:

- IL5 Dev environments

- IL5 Test environments

- IL6 Stage environments

- IL6 Production environments

Scope includes:

- COTS, GOTS, Open‑Source, and Custom software

- All infrastructure components

- Cross‑domain solutions, PPSM items, networking, logging, and telemetry

- Any change that impacts confidentiality, integrity, availability,
  compliance, or audit posture

**4. ROLES & RESPONSIBILITIES**

| **Role**                                   | **Responsibilities**                                                                                                                                      |
|--------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------|
| Authorizing Official (AO)                  | Approves high‑risk, PPSM, foreign component, and boundary‑affecting changes; renders final risk decisions.                                                |
| Security Control Assessor (SCA)            | Assesses accreditation impacts; validates security relevance; determines need for AO involvement; provides authoritative risk guidance.                   |
| Information System Security Manager (ISSM) | Conducts SIA; governs C‑SCRM implementation; ensures compliance and continuous monitoring; enforces escalation paths.                                     |
| Information System Security Officer (ISSO) | Validates scan artifacts; supports SCA/ISSM reviews; ensures technical documentation accuracy.                                                            |
| Development Lead                           | Designs and documents proposed changes; ensures secure coding, dependency validation, and technical readiness.                                            |
| Operations Lead                            | Ensures rollback capability, validates change execution, maintains IaC baseline correctness, and ensures monitoring systems capture post‑change behavior. |

**5. CHANGE CATEGORIES**

**5.1 Class I — High Impact (Requires AO Approval)**

Triggered when:

- PPSM items are added/modified/removed

- Non‑CAL ports/protocols are introduced

- Boundary changes or interconnection modifications occur

- Foreign components, FOCI risks, or non‑Iron Bank container images are
  introduced

**CALL-OUT — PPSM/AO Trigger**  
*Any boundary modification or non‑CAL PPSM change requires AO approval.*

**5.2 Class II — Moderate Impact (Requires ISSM + SCA Approval)**

Triggered when:

- IAM, schema, encryption, routing, segmentation, or data‑path changes
  occur

- New AWS services are introduced within the existing eMASS baseline

**5.3 Class III — Low Impact (Requires CCB Approval Only)**

Triggered when:

- No new software is introduced

- No foreign dependencies are added

- No boundary or PPSM changes occur

**CALL-OUT — IL6 Hard Line**  
*IL6 authorizes ZERO High or Critical vulnerabilities. This is a
blocking condition.*

**6. STANDARD OPERATING PROCEDURES**

**6.1 Baseline Control Procedures**

- If configuration ≠ baseline: document → ticket → remediate → update
  IaC → re‑baseline

- If foreign code: mandatory C‑SCRM → ISSM → SCA → AO review

- Maintain continuous integrity verification across Dev, Test, Stage,
  Prod

**6.2 Change Request Requirements**

Mandatory questions for all change requests:

- Does the change modify security controls?

- Introduce new software or libraries?

- Introduce foreign/FOCI elements?

- Modify data flows or classification levels?

- Affect PPSM ports/protocols?

- Require certificates/crypto changes?

- Change authentication/authorization?

- Alter architecture or require new interconnections?

If **any YES** → escalate to Class I or II.  
If **all NO** → Class III.

**6.3 Rollback Procedures**

If deployment fails: rollback → validate → AAR → send to Dev/Test  
If rollback fails: escalate to ISSM → initiate Incident Response

**7. VULNERABILITY MANAGEMENT SCANNING**

**IL5 Dev**

- SAST, SCA, container scanning

- Critical = STOP; High = mitigation required

**IL5 Test**

- SAST, SCA, IAST, container re‑validation

- Exploit confirmed via IAST = STOP

- Hash matching required prior to IL6 promotion

**IL6 Stage**

- ACAS credentialed scan

- DAST, API scanning

- STIG/SCAP compliance check

- Any High/Critical = FAIL

**IL6 Production**

- Continuous ACAS

- Continuous Inspector rescans

- RASP

- Monthly compliance

- Findings → SCA → AO (if unresolved)

**CALL-OUT — C‑SCRM Warning**  
*All components must pass FOCI, provenance, SBOM, license, and hash
checks.*

**8. DEPENDENCY MATRIX (IL5 vs IL6)**

| **Dependency Type** | **IL5 Approvals** | **IL6 Approvals**                  | **Required Scans**                        | **C‑SCRM Requirements**              |
|---------------------|-------------------|------------------------------------|-------------------------------------------|--------------------------------------|
| COTS                | ISSM              | ISSM + SCA (+ AO if foreign)       | SCA, ACAS, Inspector                      | SBOM, FOCI, hashes                   |
| GOTS                | ISSM              | ISSM + SCA                         | ACAS, STIG, Inspector                     | Provenance, version support          |
| Custom              | Dev Lead + ISSM   | ISSM + SCA                         | SAST/SCA, IAST, DAST/API, ACAS, Inspector | SBOM, escrow, hashes                 |
| Open‑Source         | Dev + ISSM        | ISSM + SCA                         | SCA, ACAS                                 | License, FOCI, SBOM                  |
| Container Images    | Dev + CI/CD       | ISSM + SCA (+ AO if non‑Iron Bank) | Inspector, ACAS, STIG, RASP               | Registry verification, signing, SBOM |

**9. SECURITY IMPACT ANALYSIS (SIA) MATRIX**

| **Change Type** | **IL5 Review Path** | **IL6 Review Path**                   | **Thresholds**          | **Rules**                |
|-----------------|---------------------|---------------------------------------|-------------------------|--------------------------|
| New Software    | ISSM → CCB          | ISSM → SCA → CCB → AO                 | IL6: Zero High/Critical | Foreign/boundary = AO    |
| PPSM            | ISSM + PPSM         | ISSM + SCA + PPSM → AO                | Must meet CAL           | Non‑CAL = AO             |
| Code Changes    | Dev Lead + ISSM     | ISSM + SCA                            | IL6 High blocked        | Critical anywhere = STOP |
| AWS Services    | ISSM                | ISSM + SCA (+ AO if outside baseline) | Baseline alignment      | Outside baseline = AO    |
| Cross‑Domain    | SCA                 | SCA + AO                              | Always AO               | Mandatory CDS review     |

**10. CHANGE CONTROL BOARD (CCB) GOVERNANCE**

**Process:**  
Dev Lead → ISSM (security relevance) → SCA (accreditation/relevance) →
PM (scope/resources) → Ops (rollback readiness) → Decision.

**Decision Types:**

- Approve

- Reject

- Request Re‑Scope/Documentation

- Escalate to AO

**ANNEX A — FLOWCHART PACK**

**Change Flow**

\[Change Created\]

\|

\[Security Questions?\]

\|Yes \|No

\[ISSM\] \[CCB/Class III\]

\|

\[Security Relevant?\]

\|Yes \|No

\[SCA\] \[ISSM Approves → CCB\]

\|

\[Accreditation Impact?\]

\|Yes \|No

\[AO\] \[Class II → CCB\]

**Vulnerability Discovery**

\[Finding from ACAS/Inspector\]

\|

\[High/Critical?\]

\|Yes \|No

\[Quarantine\] \[POA&M\]

\|

\[SCA\]

\|

\[AO Decision\]

**ANNEX B — ROLE‑BASED HANDBOOKS**

**ISSM Playbook**

- Perform SIA

- Validate scan results

- Enforce C‑SCRM

- Align with continuous monitoring outputs

- Ensure documentation completeness

- Drive risk adjudication

**SCA Playbook**

- Validate control impact

- Assess boundary effects

- Review PPSM/Crypto/Cross‑Domain

- Provide AO recommendations

**Ops Lead Playbook**

- Validate rollback

- Execute deployments

- Ensure monitoring fidelity

- Confirm change success criteria

**ANNEX C — CCB INTAKE FORM**

Fields to include:

- Request Title

- Requestor

- Description

- Affected Systems

- IL Level(s)

- Change Category (I/II/III)

- SIA Required?

- PPSM Impact?

- Foreign Dependencies?

- Inspector/ACAS Impact?

- Rollback Plan

- Testing Evidence

- Approvals Required

**ANNEX D — SIA WORKSHEET**

- Attack surface increase?

- AuthN/AuthZ change?

- External connections?

- FOCI/foreign code introduced?

- PPSM updates?

- Cross‑domain implications?

- New software/containers?

- Inspector/ACAS impacts?

- Classification change?

- Data flow modifications?

- Final SIA Level

- Required Reviewer

**ANNEX E — STANDARD CHANGE CATALOG**

**Standard:**  
Patching, STIG updates, Inspector/ACAS definitions, backup rotation,
RASP refresh.

**Conditional Standard:**  
AWS services within baseline, non‑classification schema updates, Iron
Bank base updates.

**Non‑Standard:**  
Boundary changes, PPSM exceptions, foreign components, new AWS services
outside baseline.

**ANNEX F — ITERATION TRACEABILITY MAP**

Maps Draft‑1 → A+B+C → Final Standard to ensure no lost content.

**ANNEX G — JSIG SOFTWARE REQUEST SOP**

Include JSIG fields:  
Title, Version, Developer, Classification, Type, Vulnerability checks,
IV&V, Risk, Signatures.  
Example: Windows Server 2022 upgrade process; reviewer path: ISO/PM →
ISSM/ISSO → SCA → AO/PSO.

**ANNEX H — ISSM RESPONSIBILITIES ALIGNMENT**

- Zero Trust alignment

- ACAS + Inspector workflows

- STIG/SCAP orchestration

- POA&M updates

- Continuous posture improvement

**Annex A — Change Category & Approval Matrix (Detailed)**

Use alternating row shading; each row is a **procedural unit** with
explicit artifacts and pass/fail.

<table>
<colgroup>
<col style="width: 14%" />
<col style="width: 21%" />
<col style="width: 21%" />
<col style="width: 10%" />
<col style="width: 17%" />
<col style="width: 14%" />
</colgroup>
<thead>
<tr class="header">
<th><strong>Trigger (pre‑defined)</strong></th>
<th><strong>Definition &amp; Examples</strong></th>
<th><strong>Required Artifacts</strong></th>
<th><strong>Reviewers</strong></th>
<th><strong>Approvals</strong></th>
<th><strong>Pass/Fail Criteria</strong></th>
</tr>
</thead>
<tbody>
<tr class="odd">
<td><strong>PPSM change</strong></td>
<td>Add/modify port/protocol/service; <strong>non‑CAL</strong>
usage</td>
<td>PPSM rationale; architecture diagram; <strong>SIA</strong>; test
results</td>
<td>ISSM, SCA</td>
<td>AO</td>
<td><p><strong>PASS</strong>: CAL‑compliant OR AO‑approved non‑CAL;
<strong>FAIL</strong>: non‑CAL without AO decision</p>
<p>3</p></td>
</tr>
<tr class="even">
<td><strong>Boundary change</strong></td>
<td>New interconnection / trust boundary</td>
<td>Updated ISA/ATC; <strong>SIA</strong>; diagrams; logging plan</td>
<td>SCA</td>
<td>AO</td>
<td><p><strong>PASS</strong>: ISA/ATC + AO signed;
<strong>FAIL</strong>: missing ISA/ATC or AO</p>
<p>2</p></td>
</tr>
<tr class="odd">
<td><strong>New software</strong></td>
<td>COTS/GOTS/OSS or custom</td>
<td><strong>JSIG request</strong>, SBOM, SAST/SCA/DAST/IAST; license
attestations</td>
<td>ISSM, SCA</td>
<td>AO (if foreign/boundary)</td>
<td><p><strong>PASS</strong>: JSIG approved; <strong>FAIL</strong>:
missing SBOM or JSIG</p>
<p>3</p></td>
</tr>
<tr class="even">
<td><strong>Foreign/FOCI comp.</strong></td>
<td>Foreign registry/library</td>
<td>FOCI screening, SBOM, hashes, provenance</td>
<td>ISSM, SCA</td>
<td>AO</td>
<td><p><strong>PASS</strong>: AO risk acceptance; <strong>FAIL</strong>:
FOCI w/o AO</p>
<p>1</p></td>
</tr>
<tr class="odd">
<td><strong>New AWS service</strong></td>
<td>Service outside eMASS baseline</td>
<td>eMASS baseline proof; <strong>SIA</strong>; service hardening
plan</td>
<td>ISSM, SCA</td>
<td>AO (if outside baseline)</td>
<td><p><strong>PASS</strong>: inside baseline or AO;
<strong>FAIL</strong>: outside baseline w/o AO</p>
<p>3</p></td>
</tr>
</tbody>
</table>

**Annex B — Vulnerability Gate Criteria Matrix (Dev/Test/Stage/Prod)**

| **Phase**       | **Required Scans**                                           | **Blocking Thresholds**                                 | **Actions**                                | **Evidence**                         |
|-----------------|--------------------------------------------------------------|---------------------------------------------------------|--------------------------------------------|--------------------------------------|
| **Dev (IL5)**   | SAST, SCA, container image scanning                          | **Critical** = STOP; **High** = mitigate before promote | Fix; re‑scan; document mitigation          | SAST/SCA reports; SBOM; hash set     |
| **Test (IL5)**  | SAST, SCA, IAST; container re‑verification                   | **IAST exploit confirmed** = STOP                       | Fix exploit path; re‑test                  | IAST trace; regression proofs        |
| **Stage (IL6)** | ACAS, DAST, API, STIG/SCAP                                   | **Any High/Critical** = FAIL                            | Remediate; re‑scan; compliance pass        | ACAS results; STIG/SCAP pass set     |
| **Prod (IL6)**  | **Continuous ACAS**, **Inspector**, RASP, monthly compliance | **New High/Critical** = quarantine + review             | Quarantine; patch; SCA; **AO** if residual | ACAS/Inspector deltas; POA&M updates |

Inspector MUST run continuously in Production; treat findings as cMON
triggers.

3

**Annex C — Security Impact Analysis (SIA) — Numbered Procedure**

**Inputs:** Change description; architecture diagram; data flow;
**SBOM**; scan artifacts; PPSM list; boundary map.  
**Outputs:** SIA report (risk determination), reviewers list, approval
route.

1.  **Establish Context** — Summarize the change, mission objective,
    affected systems, IL level(s).

3

2.  **Identify Assets & Data** — Classify data; map
    confidentiality/integrity/availability requirements; note government
    boundary vs. enterprise boundary.

2

3.  **Baseline Comparison** — Document control deltas vs. current IaC
    baseline; list components added/removed.

4.  **Threat Surface Analysis** — Examine new entry points, protocols,
    external connections; note PPSM impacts.

5.  **AuthN/AuthZ Assessment** — Detail authentication, authorization
    changes, secrets management, role mappings.

6.  **Supply‑Chain Review** — Validate **SBOM**, provenance, hashes,
    license compatibility, and FOCI screening (foreign registry or
    ownership).

1

7.  **Scanning Evidence Review** — Collate
    SAST/SCA/IAST/DAST/ACAS/Inspector/STIG/SCAP artifacts appropriate to
    phase.

3

8.  **Impact Determination** — Rate risk (Low/Medium/High) across
    confidentiality/integrity/availability + compliance.

9.  **Approval Path Selection** —

    - **Class I**: PPSM/non‑CAL, boundary, foreign → **SCA → AO**

    - **Class II**: routing/IAM/encryption/schema/new service (inside
      baseline) → **ISSM + SCA**

    - **Class III**: routine change → **CCB**

10. **SIA Report & Artifacts** — Publish SIA; attach diagrams, SBOM,
    scan proofs, decisions; record POA&M if needed.

**SIA Criteria & Pass/Fail:**

- **PASS (IL6)**: **Zero High/Critical**; PPSM is **CAL** or **AO
  approved**; boundary controls documented with **ISA/ATC**; SBOM
  complete; hashes verified; license/FOCI cleared.

- **FAIL (IL6)**: Any High/Critical; non‑CAL PPSM without AO; missing
  ISA/ATC; incomplete SBOM/provenance; unresolved FOCI.

**Annex D — C‑SCRM + SBOM — Numbered Procedure**

1.  **Generate SBOM** — Include component names, versions,
    sources/registries, licenses, checksums and dependency graph
    (CycloneDX/SPDX acceptable).

2.  **Verify Provenance** — Confirm registry origin (prefer **Iron
    Bank**); verify signatures; compare hashes.

3

3.  **Run Composition Analysis** — SCA against SBOM; record CVEs; map to
    severity.

4.  **License & Policy Check** — Detect incompatible licenses; attach
    license attestation.

1

5.  **FOCI Screening** — Identify foreign ownership/control/influence
    indicators; open AO track if found.

1

6.  **Promotion Integrity** — Verify hash continuity
    Dev→Test→Stage→Prod; record in change ticket.

7.  **Decision & Documentation** — If non‑Iron Bank or foreign component
    → **SCA → AO**; else proceed via CCB.

**Pass/Fail:**

- **PASS:** SBOM complete; provenance verified; hashes consistent; no
  disqualifying licenses; FOCI cleared or AO‑accepted.

- **FAIL:** Missing SBOM, unverifiable provenance, hash mismatch,
  disallowed license, FOCI unresolved.

**Annex E — PPSM & Boundary Change — Numbered Procedure**

1.  **Identify PPSM impact** — List ports/protocols/services touched;
    verify against PPSM CAL.

2.  **Boundary Mapping** — Show interconnections, trust relationships,
    logging/tap points.

3.  **ISA/ATC Needs** — Determine if new/updated interconnection
    requires **ISA/ATC**.

2

4.  **SIA for PPSM/Boundary** — Evaluate attack surface, data flow
    changes, monitoring coverage.

5.  **Approval Path** —

    - **non‑CAL or boundary change** → **SCA → AO**

    - **CAL only** → **ISSM → CCB**

6.  **Implement Controls** — Update firewall rules, sensors, logging,
    PPSM registry entry.

7.  **Evidence** — Attach ISA/ATC, diagrams, PPSM entries and test
    results to the change ticket.

**Pass/Fail:**

- **PASS:** PPSM CAL or AO‑approved exception; ISA/ATC executed;
  monitoring verified.

- **FAIL:** non‑CAL without AO; missing ISA/ATC; incomplete monitoring
  plan.

**Annex F — CCB Intake — Data Model Matrix & Workflow**

| **Field**             | **Description**                | **Example**                                |
|-----------------------|--------------------------------|--------------------------------------------|
| Request Title         | Human‑readable change name     | “Enable API Gateway for Mission Service A” |
| IL Level(s)           | IL5 Dev/Test; IL6 Stage/Prod   | IL5 Dev, IL6 Stage                         |
| Category              | I / II / III                   | II                                         |
| SIA Required?         | Y/N with link                  | Y (link to SIA doc)                        |
| PPSM Impact?          | Y/N + details                  | Y (443/TCP mTLS)                           |
| New Software?         | Y/N + JSIG link                | Y (link to JSIG)                           |
| Foreign Dependencies? | Y/N + screening                | N                                          |
| Rollback Plan         | Stepwise plan incl. triggers   | “Revert IaC module v1.3 → v1.2”            |
| Testing Evidence      | Scan results; functional tests | SAST/SCA; IAST; DAST; ACAS                 |

**Workflow (numbered):**

1.  Submit Intake → 2) Dev Lead review → 3) ISSM security relevance → 4)
    SCA accreditation impact → 5) PM scope/resources → 6) Ops rollback
    validation → 7) Decision (Approve/Reject/Rescope/Escalate AO).

**Annex G — Inspector‑in‑Production Runbook (Numbered)**

1.  **Enable Inspector** for all ECR repositories used by Stage/Prod;
    turn on **continuous** rescans.

2.  **Set Severity Policies** — Quarantine **High/Critical** images;
    block deployments until remedied.

3.  **Correlate** findings with **ACAS** and **STIG/SCAP** baselines;
    open POA&M if remediation is staged.

4.  **Attach Evidence** — Include Inspector and ACAS deltas in the CCB
    ticket.

5.  **RASP Integration** — Validate runtime protection rules
    post‑deployment; add detected events to cMON dashboard.

6.  **Monthly Compliance** — Ensure compliance checks; update POA&M
    closeouts.

**Pass/Fail:**

- **PASS:** No High/Critical promoted; evidence attached; runtime
  protections validated.

- **FAIL:** High/Critical promoted; missing evidence; runtime
  protections not validated.

**Annex H — SIA Pass/Fail Criteria (Consolidated)**

- **IL6 PASS:** 0 **High/Critical** at deployment; PPSM CAL or AO
  exception; boundary controls documented; SBOM complete/provenance
  verified; hashes consistent; license/FOCI cleared; monitoring active
  (ACAS, Inspector, RASP, STIG/SCAP).

- **IL6 FAIL:** Any **High/Critical**; non‑CAL PPSM without AO; missing
  ISA/ATC; incomplete SBOM; FOCI unresolved; monitoring gaps.

**Implementation Notes**

- This structure **pre‑defines** all components and **spells out
  acronyms** before use.

- All **procedural bullets are numbered** for clarity.

- All annexes are now **matrices** with **descriptions** + **pass/fail**
  criteria.

- The SIA is fully defined with **steps**, **criteria**, and
  **outcomes**.

**Want me to apply these changes to the Page and produce an updated
Word/PDF?**

I can push this into
[Client_Change_Management_Policy_Draft](https://www.office365.us/chat/pages/eyJ1IjoiaHR0cHM6Ly9hZnNkZWZlbnNlLnNoYXJlcG9pbnQudXMvY29udGVudHN0b3JhZ2UveDhGTk8teHRza3VDUlgyX2ZNVEhMZHlXT0lnTFMydERzV0drUGw4UlFKMD9uYXY9Y3owbE1rWmpiMjUwWlc1MGMzUnZjbUZuWlNVeVJuZzRSazVQSlRKRWVIUnphM1ZEVWxneUpUVkdaazFVU0V4a2VWZFBTV2RNVXpKMFJITlhSMnRRYkRoU1VVb3dKbVE5WWlVeU1WSlFUblFsTlVaQlFTVXlSRlpGZFNVeVJHUnFOMVUwVEVKNFRYVmxaWEZOY2psWVdVSkJiRGhwTnlVeVJGUTBUR0ZGTWtsSlVDVTFSbmczYm0xWFUySlZPVlpoTkdaUlNVbEpKbVk5TURGUldVRkZVVk5VUnpKWFMxRlFXVTlCTTBwQldVVkpRMXBhU2tORFJWUlZSU1pqUFNVeVJnIn0?auth=2)
and then generate a **DoD‑formatted Word** with the matrices and
numbering.  
Say **“Update the Page and generate Word”** and I’ll do it.

4
