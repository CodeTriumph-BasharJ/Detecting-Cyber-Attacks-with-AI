# ACIRO Frontend

Web UI for the ACIRO security analyst assistant.

## Prerequisites

- [Node.js](https://nodejs.org/) 18 or later
- [pnpm](https://pnpm.io/installation) 11 or later

## Setup

```bash
cd frontend
pnpm i
```

## Development

```bash
pnpm dev
```

Open http://localhost:5173

**Demo login (mock auth):**
- Admin: `admin` / `admin123`
- User: `user` / `user123`

Optional: create `.env.local` to point at a backend:

```
VITE_API_URL=http://localhost:8000/api
```

## Production build

```bash
pnpm build
pnpm preview
```

## More context

See [AGENTS.md](./AGENTS.md) for architecture, API contracts, and conventions.
