# Deploy the demo to Vercel

The demo is a read-only copy of the dashboard. It reads a JSON snapshot from `dashboard/public/demo-data` and needs no backend, database or API key.

## Vercel project settings

Import the repository in Vercel, then set these under Settings.

| Setting | Value |
| :--- | :--- |
| Root Directory | `dashboard` |
| Framework Preset | Next.js |
| Install Command | `npm ci` |
| Build Command | `npm run build` |
| Output Directory | Leave the default |
| Node.js Version | 22.x |

Add one environment variable, for both Production and Preview:

| Name | Value |
| :--- | :--- |
| `NEXT_PUBLIC_DEMO_MODE` | `1` |

Do not set `API_BASE_URL` or `NEXT_PUBLIC_API_BASE_URL`. The demo makes no API calls.

Deploy. Every page reads the snapshot, so the site works with the backend off.

## Check the build locally

From `dashboard/`:

```bash
NEXT_PUBLIC_DEMO_MODE=1 npm run build
NEXT_PUBLIC_DEMO_MODE=1 npm run start
```

CI runs the same build on every push.

## Refresh the snapshot

The stack must be running, because the exporter reads the API. Start it with `docker compose up -d`, then run from the repo root:

```bash
uv run python -m scripts.export_demo --api http://127.0.0.1:8000 \
  --v1 44ad4f4c-d59a-4d25-a424-2447accc61d1,bb41ab85-123a-40e1-9240-5e310b3f8ef0,d76daf0a-2b7b-48dc-8fa5-df0c00a3c482 \
  --v2 dfa98933-57bc-4a20-b8d1-a2d2f3ea2575,f879562f-140c-4c83-b630-9715d7cd3139,1628715f-76fe-4138-95b5-3d23339646b9
```

The exporter rewrites email addresses and URL hosts outside `example.com` to `redacted.example.com`, and the bare domain `bastionedge.com` to `bastionedge.example.com`. Names in attacker payloads are invented by the attacker model and are fictional. Read the output before you commit it. Then commit `dashboard/public/demo-data` and push. Vercel rebuilds on the push.

## What the demo does not do

- It does not start runs or suites.
- It does not accept PDF uploads. `/scan` lists five recorded scans with their PDFs.
- It has no live view. `/runs/new` and `/runs/<id>/live` return 404.
- It shows a read-only banner on every page.
