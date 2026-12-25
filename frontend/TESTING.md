# Frontend Tests

## Test Overview

| File | What it tests | Speed | External deps |
|---|---|---|---|
| `button.test.tsx` | Shared button rendering, click handling, and disabled state | Fast | Testing Library + user-event |
| `login.test.tsx` | Login form rendering and authentication flow (admin/user login and invalid credentials) | Fast | Testing Library + user-event + react-router |
| `routing.test.tsx` | Route protection and redirect behavior for public/private/admin routes | Fast | Testing Library + react-router |
| `threatmap.test.tsx` | Threat map loading, incident filtering, and search behavior using mocked incident data | Fast | Testing Library + user-event + mocked API service |

## Running

From `cp2/frontend/`:

```bash
# Run all frontend tests
pnpm test:run

# Run tests interactively
pnpm test
```

## Test Descriptions

### button.test.tsx
Three small component tests for the shared Button UI element.
- `renders button with text` — checks the button renders with the expected accessible name.
- `calls onClick when clicked` — verifies the click handler is invoked when the button is pressed.
- `is disabled when disabled prop is set` — confirms the button becomes disabled when requested.

### login.test.tsx
Three interaction tests for the login page.
- `renders username and password fields` — confirms the form inputs appear for sign-in.
- `logs in as admin with correct credentials` / `logs in as regular user with correct credentials` — verifies valid credentials store the user in local storage and navigate home.
- `does not navigate on wrong credentials` — ensures invalid login does not create a session or redirect.

### routing.test.tsx
Seven route-based tests that exercise protected-route logic.
- `unauthenticated user is redirected to login from /` and `/admin` — confirms unauthenticated users are sent to the login page.
- `authenticated user can access threat map` / `reasoning dashboard` — verifies authenticated users can reach protected pages.
- `admin user can access admin panel` — checks admin-only access works.
- `non-admin user is redirected away from /admin` — ensures regular users cannot access the admin panel.
- `/login route renders the login page` — validates the login route renders as expected.

### threatmap.test.tsx
Five tests for the Threat Map page behavior with mocked incident data.
- `renders incident cards after loading` — checks incidents appear after the async load completes.
- `shows loading state initially` — validates the loading indicator appears while data is pending.
- `filters incidents by severity` — confirms severity filtering narrows the displayed incidents.
- `searches incidents by id` / `attack type` — verifies search works for both incident IDs and attack types.
- `shows empty state when no incidents match search` — ensures no-match searches render an empty state.

## GitLab CI

The frontend test job in `cp2/.gitlab-ci.yml` is `frontend:unit`:

```yaml
frontend:unit:
  stage: unit_test
  image: node:22
  cache:
    key:
      files:
        - frontend/pnpm-lock.yaml
    paths:
      - .pnpm-store/
  before_script:
    - corepack enable
    - corepack prepare pnpm@11.5.2 --activate
    - pnpm config set store-dir "$PNPM_STORE_PATH"
  script:
    - cd frontend
    - pnpm install --frozen-lockfile
    - pnpm test:run
```

This runs the frontend Vitest suite in CI using pnpm.