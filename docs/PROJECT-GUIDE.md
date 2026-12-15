# AI Chatbot Platform: Project Guide (Locked Design)


## 1. Goal
Build an enterprise-style DevOps platform end to end, from scratch:
a 3-tier AI chatbot delivered with CI/CD, infrastructure as code,
policy checks, change management,
and dev/sqa/prd environments on AWS EKS.


## 2. Tools (locked)
| Area | Tool |
|---|---|
| Code | VS Code + GitHub Copilot |
| Repo | GitHub (personal, public) |
| App | nginx (frontend), FastAPI (backend), PostgreSQL / RDS (database) |
| AI | Google Gemini Developer API Free tier for non-sensitive demos; Google AI Pro subscription and API billing are separate |
| Containers | Docker, Trivy |
| Registry | GHCR (GitHub Container Registry) |
| CI | GitHub Actions |
| CD + orchestration | Harness (free) with in-cluster delegate |
| IaC | Terraform + HCP Terraform (free), private module registry |
| Policy | OPA (HCP Terraform policy set, or conftest step if not in free tier) |
| Local K8s | kind |
| Cloud K8s | AWS EKS (KodeKloud playground) |
| Cluster add-ons | AWS Load Balancer Controller, External Secrets Operator, metrics-server |
| Monitoring | Prometheus + Grafana + Alertmanager |


## 3. Environments
| Env | Where | How deployed |
|---|---|---|
| local | kind on laptop | manual helm install |
| dev | EKS | Harness, always runs |
| sqa | EKS | Harness, when Run_sqa = true |
| prd | EKS | Harness, when Run_sqa = true AND Run_prd = true, approval + change request |


Current scope: dev only. Terraform lives in the separate private repo `conrmu/ai-chatbot-infra`
(single branch `main`, single environment, files at repo root).
HCP Terraform free tier allows only one organization (`conrmu`) per user, so there is one
workspace, `banzai-dev`. SQA and PRD are not planned for now.


## 4. Branching
feature/<name> -> Pull Request -> develop (default branch)
Releases are built from develop.
develop is protected: PR required, CI must pass, no direct push.


## 5. Architecture: 4 flows


### Flow A: Infrastructure (Harness -> HCP Terraform -> AWS)
Harness "infra" pipeline inputs:
| Input | Values |
|---|---|
| TF_Action | plan / apply |
| Run_sqa | true / false |
| Run_prd | true / false |
| git_branch | feature/xxx or develop |
| change_request | dev / sqa / CR-<issue number> for prd |


Flow: Harness -> HCP Terraform API run (workspace banzai-dev)
-> plan -> OPA policy check -> apply -> AWS.
Auto-apply is off: every apply needs manual confirmation in HCP Terraform (confirmed by the same user in the personal org).
Harness integration is planned and not yet configured.
Creates: VPC (2 AZs, public + private subnets, NAT), EKS, RDS (private), IAM roles (IRSA),
Secrets Manager secrets, then add-ons + Harness delegate.
Modules (vpc, eks, rds) are versioned and published to the HCP Terraform private registry.


### Flow B: App delivery (GitHub Actions -> GHCR -> Harness -> EKS)
PR to develop: lint -> unit tests -> docker build -> Trivy (fail on CRITICAL).
The PR workflow tests the proposed merge result.
Push to a release/* branch: run the same CI checks; this does not publish images.
Sandbox image (manual, feature branch): tag <VERSION>-dev-<initials> for personal testing.
After successful CI on a develop push that changes app/: read app/VERSION
  -> fail if tag already exists (immutable)
  -> push <VERSION> -> trigger Harness with the version.
Harness "app-cd" pipeline inputs: image_version, git_branch, Run_sqa, Run_prd, change_request.
  dev -> smoke test -> sqa -> smoke test -> approval -> prd -> smoke test.
  Automatic rollback on failure. Build once, deploy the same image everywhere.


### Flow C: Runtime (3-tier)
Browser -> ALB (from Ingress) -> "/" frontend (nginx) | "/api" backend (FastAPI)
Backend -> RDS PostgreSQL (private subnet, security group allows EKS nodes only)
Backend -> Gemini API over HTTPS (GEMINI_API_KEY from environment; free-tier data must not include sensitive or confidential information)
Secrets: AWS Secrets Manager -> External Secrets Operator (IRSA) -> K8s Secret -> backend env.
NetworkPolicy: frontend -> backend -> database only.

Initially, after RDS is created, provision a separate application database user and password
manually with only the permissions the app needs. The RDS-managed master secret is for
administration, not for the application. Automate application-user provisioning later.

For an external RDS database, the Helm chart optionally accepts private subnet CIDRs in
`networkPolicy.rdsCidrs`. The dev RDS subnets currently use `10.0.2.0/24` and
`10.0.4.0/24`. Each configured CIDR allows backend egress to TCP port 5432 across that
entire subnet, not only to RDS. The list is empty by default. This rule takes effect only
when NetworkPolicy is enabled and enforced by the cluster. The EKS VPC CNI configuration
enables network policy, but its version compatibility and enforcement remain unverified.
In the default enforcement mode, new Pods can briefly allow traffic before policies apply.
RDS security groups and application credentials are separate.


### Flow D: Observability
Prometheus scrapes backend /metrics + cluster -> Grafana dashboards (latency, errors, SLO)
-> Alertmanager -> email -> runbook in docs/runbooks/.


## 6. Pipeline flag rules (Flow A and Flow B)
| Target | Run_sqa | Run_prd | change_request |
|---|---|---|---|
| dev | false | false | dev |
| sqa | true | false | sqa |
| prd | true | true | CR-<issue number> (required) |
Run_prd = true with Run_sqa = false must fail validation.
Change request = a GitHub Issue with label "change-request" (simulates a CRQ).


## 7. Repository structure
ai-chatbot-platform/
├── app/
│   ├── VERSION
│   ├── frontend/       (index.html, nginx.conf, Dockerfile)
│   ├── backend/        (FastAPI, tests/, Dockerfile)
│   └── docker-compose.yml
├── helm/chatbot/       (Chart.yaml, templates/, values-local|dev|sqa|prd.yaml)
├── .github/
│   ├── workflows/      (ci.yml, sandbox-image.yml, release-image.yml)
│   ├── copilot-instructions.md
│   ├── CODEOWNERS
│   └── pull_request_template.md
├── .harness/           (infra-pipeline.yaml, app-cd-pipeline.yaml)
└── docs/
    ├── PROJECT-GUIDE.md
    ├── PROMPTS.md
    ├── backlog.md
    ├── decisions/      (ADRs: why each choice)
    └── runbooks/       (how to fix common failures)


## 8. Roadmap (done-when checks)
| Step | Build | Done when |
|---|---|---|
| 1 | Repo + structure + docs | Repo on GitHub with folders, .gitignore, README, these docs |
| 2 | 3-tier app locally | docker compose up -> chat works in browser, history survives restart |
| 3 | Dockerfiles + Trivy | Both images: non-root, multi-stage, zero CRITICAL CVEs |
| 4 | GitHub Actions + governance | PR runs CI; develop protected; sandbox + release images in GHCR; duplicate version fails |
| 5 | kind + Helm + Calico | App on kind via values-local; probes, limits, HPA, NetworkPolicy; pod kill self-heals |
| 6 | Terraform + HCP Terraform | Modules in private registry; dev EKS + RDS created and destroyed from workspace runs |
| 7 | Harness | Delegate connected; infra + app-cd pipelines with flags, change request, approval, rollback |
| 8 | Monitoring | Grafana dashboard + SLO; test alert fires; runbook written |
| Phase 2 | Mini self-service platform | API creates repo from template + CI + HCP Terraform workspace + notification; upgrade-PR feature |
| Phase 3 | AI DevOps | On pipeline failure, AI reads logs and posts root cause + fix suggestion |

Local Kind uses Calico because kindnet does not enforce Kubernetes NetworkPolicies. The cluster config disables the default CNI and sets the Calico pod subnet. HPA requires metrics-server; the kubelet TLS bypass used for local Kind is lab-only and must not be copied to EKS.


## 9. Playground session runbook (3 hours)
| Time | Action |
|---|---|
| 0:00-0:15 | Start playground, update keys in HCP Terraform variable set |
| 0:15-0:40 | Infra pipeline: plan -> apply (dev, or all envs for demo) |
| 0:40-2:30 | Delegate check, app-cd pipeline, testing, troubleshooting |
| 2:30-2:45 | Screenshots, notes in "What I Learned" |
| 2:45-3:00 | terraform destroy (must) |


## 10. Troubleshooting map
| Symptom | Connection | First check |
|---|---|---|
| CI never runs | GitHub -> Actions | .github/workflows path and trigger |
| GHCR push denied | Actions -> GHCR | workflow permissions: packages write |
| Harness not triggered | Actions -> Harness | webhook URL / API key secret |
| "No eligible delegate" | Harness -> delegate | delegate pod status |
| ExpiredToken / 403 in Terraform | HCP Terraform -> AWS | playground keys in variable set |
| Policy check failed | OPA | which rule failed in run details |
| ImagePullBackOff | K8s -> GHCR | image tag / package visibility |
| CrashLoopBackOff | Pod | kubectl logs, DB connection, secrets |
| 502/503 | ALB -> pods | readiness probe, service selector |
| DB timeout | Backend -> RDS | security group, subnet |
| LLM auth / rate limit | Backend -> Gemini API | API key, model availability, free-tier quota, or project billing tier |
| Secret missing | ESO -> Secrets Manager | IRSA role trust policy |


## 11. Out of scope (with reason)
Multi-account AWS (playground is one account), SSO, service mesh, Vault, Datadog (paid),
multi-region DR, WAF/CDN. Each is documented in docs/decisions/ with how it would be done in production.


## 12. Interview story (2 minutes)
Infra runs through a Harness pipeline that drives HCP Terraform per environment, with plan,
OPA policy checks, automatic dev applies, approved SQA and PRD applies, and versioned modules
from a private registry. App changes
run CI in GitHub Actions: tests, Trivy, an immutable semver image in GHCR. Harness deploys the
same image dev -> sqa -> prd through an in-cluster delegate, with flags, a change request,
approval, and automatic rollback. At runtime an ALB routes to frontend and backend; the backend
uses RDS in a private subnet and gets secrets from Secrets Manager via External Secrets and IRSA.
Prometheus and Grafana track SLOs and alert, with runbooks for each failure.