# Manual deployment

Deployment credentials are not stored in the repository. This guide describes the manual Render + Vercel path; do not commit provider tokens or `.env` files.

## 1. Deploy the API on Render

Push the project branch to GitHub, then in Render:

1. Select **New → Blueprint** and connect the `MIHIRstoic/Lexiheild` repository.
2. Select `render.yaml` and create the `lexishield-api` web service.
3. Set `CORS_ORIGINS` to `http://localhost:5173` temporarily if the Vercel domain is not known yet. After deploying the frontend, replace it with the exact HTTPS origin.
4. Wait for the service health check to pass. Copy the service URL, for example `https://<service-name>.onrender.com`.

The blueprint uses SQLite for a minimal demo. Render's filesystem is ephemeral, so saved contracts may not survive restarts or redeployments. For durable data, provision PostgreSQL, set `DATABASE_URL` to its connection URL, and run `alembic upgrade head` in the backend service before using the API.

## 2. Deploy the frontend on Vercel

1. Import the same GitHub repository as a Vercel project.
2. Set **Root Directory** to `frontend`.
3. Add `VITE_API_BASE_URL` with the full Render API URL, such as `https://<service-name>.onrender.com`.
4. Deploy and copy the production domain, such as `https://<project-name>.vercel.app`.

## 3. Complete CORS and verify

In the Render service environment, set `CORS_ORIGINS` to the exact Vercel origin (scheme and host only, no path), then redeploy the API. From a terminal:

```bash
API="https://<service-name>.onrender.com"
WEB="https://<project-name>.vercel.app"

curl -fsS "$API/health"
curl -sS -D- -o /dev/null \
  -H "Origin: $WEB" "$API/health" | grep -i access-control-allow-origin
curl -fsS -F 'file=@samples/vendor_msa_acme.pdf' "$API/analyze"
```

Record the final API and frontend URLs in `STATE.md`. A successful API health check alone does not verify the browser integration; also load the Vercel site and test an upload with the browser console open.
