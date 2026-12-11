# GitHub Codespaces deployment

This guide connects the Vite frontend to the FastAPI backend through the Codespaces forwarded-port URLs. The API and frontend ports must both be reachable publicly for browser testing.

## Configure the origins

From the repository root, confirm the Codespaces environment variables are set:

```bash
echo "$CODESPACE_NAME"
echo "https://${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"
```

Create the backend settings using the current Codespace name and forwarding domain:

```bash
cd backend
printf 'DATABASE_URL=sqlite:///./lexishield.db\nCORS_ORIGINS=https://%s-5173.%s,http://localhost:5173\nCLASSIFIER_MODE=keyword\n' \
  "$CODESPACE_NAME" "$GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN" > .env
cd ..
```

Set `frontend/.env.local` to the forwarded API origin:

```bash
printf 'VITE_API_BASE_URL=https://%s-8000.%s\n' \
  "$CODESPACE_NAME" "$GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN" > frontend/.env.local
```

The backend reads `.env` at startup. Restart it after changing settings. Vite reads `.env.local` at startup; restart the dev server if that value changes.

## Start both services

In separate terminals, from the repository root:

```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

```bash
cd frontend
npm run dev -- --host 0.0.0.0 --port 5173
```

In the Codespaces **Ports** tab, set ports **8000** and **5173** to **Public**. A private or stopped forwarded port can return a proxy error even when the app is configured correctly.

## Verify the deployment

From a repository-root terminal:

```bash
API="https://${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"
WEB="https://${CODESPACE_NAME}-5173.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"

curl -fsS "$API/health"
curl -sS -D- -o /dev/null \
  -H "Origin: $WEB" "$API/health" | grep -i access-control-allow-origin
curl -fsS -F 'file=@samples/vendor_msa_acme.pdf' "$API/analyze" \
  | python -c 'import json,sys; d=json.load(sys.stdin); print(d["status"], len(d["clauses"]), d["meta"]["classifier_used"])'
curl -fsS -F 'file=@samples/not_a_contract.pdf' "$API/analyze"

for path in / /dashboard /upload /contracts/1 /contracts/1/clauses/1 /history /profile; do
  printf '%-28s ' "$path"
  curl -sS -o /dev/null -w '%{http_code}\n' "$WEB$path"
done
```

Expected: health reports `ok`; the CORS header allows the forwarded frontend origin; the MSA is `Accepted` with 14 clauses using `keyword-fallback`; the invoice is `Rejected`; and each SPA route returns HTTP 200 on direct navigation. `/analyze` is used for these smoke checks because it analyzes an upload without creating a saved contract.
