# AI Chatbot Platform on EKS


A 3-tier AI chatbot delivered with an enterprise-style DevOps platform: CI/CD, infrastructure as code, policy checks, change management,
and dev / sqa / prd environments on AWS EKS.


## Application (3-tier)


```
Browser
   |
   ▼
AWS Load Balancer
    ├───── "/"     → Frontend (nginx)
    └───── "/api"  → Backend (FastAPI)
                 |
                 ▼
              PostgreSQL / Amazon RDS (private subnet)
Backend AI provider: Google Gemini API Free tier (demo prompts only; no sensitive data)
```


## Delivery Platform


```
Developer (VS Code + Copilot)
   | feature branch → Pull Request → develop
   ▼
GitHub Actions (CI): test → build → Trivy scan → immutable semver image (GHCR)
   |
   ▼
Harness (CD): dev → sqa → [approval + change request] → prd   (automatic rollback)
   |
   ▼
AWS EKS  ◄── Harness → HCP Terraform: plan → OPA policy check → confirm → apply
```


## Tech Stack


| Area | Tools |
|---|---|
| Frontend | nginx |
| Backend | Python, FastAPI |
| AI | Google Gemini API Free tier for non-sensitive demo prompts |
| Database | PostgreSQL (local), Amazon RDS (EKS envs |
| Containers | Docker, Trivy |
| CI | GitHub Actions, GHCR |
| CD | Harness (in-cluster delegate) |
| Infrastructure | Terraform, HCP Terraform (private module registry), OPA |
| Kubernetes | kind (local), AWS EKS, Helm |
| Security | IRSA, AWS Secrets Manager, External Secrets Operator, NetworkPolicies |
| Monitoring | Prometheus, Grafana, Alertmanager |


## Environments


| Env | Where | Deploy |
|---|---|---|
| local | kind (laptop) | Manual (Helm) |
| dev | EKS | Harness, always |
| sqa | EKS | Harness, when `Run_sqa = true` |
| prd | EKS | Harness, `Run_sqa = true` + `Run_prd = true` + change request + approval |


## Repository Structure


| Folder | Purpose |
|---|---|
| `app/` | Frontend, backend, `VERSION`, docker-compose |
| `helm/` | Helm chart with values per environment |
| `infra/modules/` | Reusable Terraform modules (vpc, eks, rds) |
| `infra/envs/` | dev / sqa / prd configuration |
| `infra/addons/` | Cluster add-ons |
| `infra/policies/` | OPA policies |
| `.github/workflows/` | CI pipelines |
| `.harness/` | Infra and CD pipelines |
| `docs/` | Project guide, decisions, runbooks |


Full design: [docs/PROJECT-GUIDE.md](docs/PROJECT-GUIDE.md)


## Progress


- [x] Step 1: Repository setup
- [ ] Step 2: 3-tier app (local, docker compose)
- [ ] Step 3: Docker + Trivy
- [ ] Step 4: GitHub Actions CI + branch governance
- [ ] Step 5: Kubernetes (kind) + Helm
- [ ] Step 6: Terraform + HCP Terraform + EKS
- [ ] Step 7: Harness (infra + app pipelines)
- [ ] Step 8: Monitoring
- [ ] Phase 2: Mini self-service platform
- [ ] Phase 3: AI failure analysis