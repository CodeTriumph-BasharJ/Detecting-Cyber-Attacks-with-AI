# Git Workflow

> GitLab is the central source control for this project.This document outlines our branching strategy, merge request process, and data contract conventions.

---

## Branch Strategy

### Protected Branches

| Branch | Purpose | Direct Pushes |
|--------|---------|-------------|
| `main` | Stable, production-ready code | ❌ Not Allowed |

All development must go through a **feature branch** and a completed **Merge Request (MR)**. No exceptions.

### Feature Branches

**Naming convention:**
MRs for specific work must be prefixed with the team you wereworking on and given a descriptive title
```
<TEAM>-<short-description>
```

| Team prefix |
|-------------|
| `FRONTEND-` |
| `BACKEND-`  |
| `RESOPS-`   |
| `AI-`       |
| `DEVOPS-`   |

**Examples:**
```
AI-rag-retrieval-pipeline
DEVOPS-update-setup-guide
```

---

## Merge Request Process

### Opening an MR

1. Push your feature branch to GitLab
2. Open a Merge Request targeting `main`
3. Fill out the **MR template** completely
4. Assign reviewers from all teams impacted by your changes
5. Link any related issues

> See merge-request-template.md

### MR Requirements (all must pass before merge)

- [ ] MR template fully completed
- [ ] Peer review approved by all impacted stakeholders
- [ ] Pipeline passes (CI/CD checks green)
- [ ] No unresolved comments
- [ ] Relevant changes documented and communicated to impacted teams

### Reviewers

Assign reviewers based on what your MR touches:

| Area changed | Who to assign |
|---|---|
| Shared data schemas / contracts | All team leads |
| CI/CD pipeline | DevOps |
| Infrastructure / VM / deployment | DevOps |
| Frontend components | Frontend lead |
| Backend API / database | Backend lead |
| Algorithm / AI / RAG | Algorithm lead |
| Documentation | Documentation lead |

---

## Data Contracts

Module-to-module interfaces are formalized as **data schemas** stored in each team's directory alongside a `README.md`.

### Rules

- Any change to a shared schema is a **breaking change**
- Breaking changes must be flagged in the MR template and communicated to all impacted teams before merging
- Schema files must be updated in the same MR as the code change

## Commit Conventions

**Format:**
```
<TEAM>: <short summary>
```

**Examples:**
```
FRONTEND: add drill-down interaction to threat map
DEVOPS: update VM setup guide for Mac users
```

---

## Quick Guide

```bash
# Start new branch for work
git checkout main
git pull origin main
git checkout -b FRONTEND-your-feature-name

# Keep your branch up to date with any changes in main
git fetch origin
git rebase origin/main

# Push and open MR
git push origin FRONTEND-your-feature-name
# Open MR, fill out the MR template
```

> **DO NOT push directly to `main`.** If you don't have an open MR, your changes aren't getting in.
