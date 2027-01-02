# FORGE A27K Inspector fixture
All findings, accounts, ARNs, packages, resources and CVEs are invented, and every IP is from 192.0.2.0/24 (RFC 5737). Do not mix these inputs with operational exports. Use only the inputs subfolder; its 5 CSVs have 27 data rows.

- ACAS: scanner CVEs 1000+1001 on both .1 and .2 (and .6), partial coverage for 1002, reference-only 1003, scanner-closed 1004, Info 1005, 1006 at another host.
- Inspector: multi-CVE/full and partial coverage, partial multi-IP coverage, missing/malformed IPs, contextual ACAS CVE, wrong-host/closed/Info ACAS, active EC2 and ECR/Lambda, fully and partially covered SUPPRESSED EC2 and SUPPRESSED ECR, closed EC2/Lambda, UNTRIAGED.
- Other scanner: one failed and one passing SCC/SCAP check; one unknown finding. The ACAS group spans two input filenames.

Expected raw/POAM/comp/baseline/app/needs counts: **27/14/1/1/3/1**, with 2 visible Suppressed POAM groups. full-coverage alone is Covered by ACAS (scanner SUPPRESSED, RouteReason Covered by ACAS; suppressed in AWS Inspector), suppressed-ec2 is partially covered and stays Suppressed on Vuln; closed-ec2 and closed-app are not on POAMs. The keyword "context" is not scanner CVE evidence, and unknown/malformed IPs cannot prove coverage. Actual native M behavior and timing must be verified in desktop Excel with privacy on and macros disabled.

After authorization, follow docs/reviews/A27K_INSPECTOR_ACCEPTANCE.md for the isolated candidate checkout/runner branch requirement. Run with -InputDir pointing to testdata/FORGE_A27K_INSPECTOR/inputs. Inspect both output rows and Source Pivot/route-reconciliation as available in the Dev reference; compare the live tables against the Python reference, including the new fields, statuses, dates and Executive Summary open counts. An advisory parity difference requires explicit investigation even if the workflow gate passes.
