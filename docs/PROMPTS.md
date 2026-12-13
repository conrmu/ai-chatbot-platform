# Copilot Chat Prompts


## Every session: start
Read .github/copilot-instructions.md and docs/PROJECT-GUIDE.md.
We are at Step <N>. Check what is already done in the repo, then guide me
one sub-step at a time with What / Why / Where / Expected output.


## Step 2: 3-tier app
Following docs/PROJECT-GUIDE.md Flow C, create a 3-tier chatbot in app/:
frontend (nginx serving a simple chat page that calls /api),
backend (FastAPI: POST /api/chat streams Gemini output using GEMINI_API_KEY from the environment;
use only non-sensitive demo prompts on the Free tier; saves completed exchanges to PostgreSQL; GET /api/history;
GET /health; GET /metrics),
and docker-compose.yml with frontend, backend, postgres.
Create app/VERSION = 0.1.0. Explain each file before I run it.


## Step 3: Docker review
Review app/frontend/Dockerfile and app/backend/Dockerfile against the Dockerfile
standards in copilot-instructions.
Then explain my Trivy results and how to reach
zero CRITICAL CVEs.


## Step 4: CI
Create .github/workflows/ci.yml, sandbox-image.yml, release-image.yml exactly as in
PROJECT-GUIDE Flow B. Also CODEOWNERS and pull_request_template.md.
Then guide me to create the develop branch, make it default, and protect it.


## Step 5: Kubernetes
Guide me to create a kind cluster with ingress, then build helm/chatbot with
values-local|dev|sqa|prd.yaml, probes, resources, HPA, NetworkPolicy.
After deploy, give me 3 break-and-fix exercises (CrashLoopBackOff, ImagePullBackOff, 503).


## Step 6: Terraform
Following Flow A, build infra/modules/vpc, eks, rds and infra/envs/dev|sqa|prd.
Then guide me to set up HCP Terraform: workspaces, variable set for AWS keys,
private registry publishing, and an OPA policy requiring tags.


## Step 7: Harness
Guide me to set up Harness free: delegate on EKS via Helm, GitHub connector,
infra pipeline and app-cd pipeline with inputs and flag validation from
PROJECT-GUIDE section 6, approval stage, change_request check, and rollback.


## Step 8: Monitoring
Guide me to install kube-prometheus-stack, scrape backend /metrics, build a Grafana
SLO dashboard (availability, p95 latency), an alert, and a runbook in docs/runbooks/.


## When I get an error
Here is the error and the command I ran: <paste>
Explain: root cause, which connection in PROJECT-GUIDE broke, the fix,
and how to prevent it. Do not change the design.


## Review my work
Review <file> like a senior DevOps engineer. List problems by severity,
explain why each matters in production, and what the interviewer would ask.


## End of each step
Ask me 5 interview questions about this step. After I answer, correct me.