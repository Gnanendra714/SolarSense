# SolarSense Dashboard – Updated Frontend

## Run locally
1. Install Node.js (LTS).
2. Open this folder in PowerShell.
3. Run `npm install`.
4. Copy `.env.example` to `.env` and set `VITE_API_BASE_URL` to your deployed FastAPI API base URL.
5. Run `npm run dev` for local development or `npm run build` for a production build.

## Dashboard updates
- Overview now emphasizes daily energy, peak output, uptime, unread alerts and a daily power trend.
- Live Monitoring contains the isolated cloud-demo control, live-value freshness checks, time filters, individual sensor charts and a combined chart.
- Historical charts are downsampled for readability; per-second data is no longer rendered as a long table.
- Performance owns the historical range filters and CSV export.
- Panel Health reports measured sensor observations without inventing a health score.
- ML Insights checks the backend model status and automatically requests a prediction when a ready model and physical hardware data are available.
- Alerts show unread items separately; opening an alert marks it read in this browser.
- System status includes actionable diagnostic hints for common sensor connection failures.

## Backend dependencies and limitations
- The dashboard uses the existing FastAPI endpoints: `/dashboard`, `/readings`, `/analytics/summary`, `/analytics/daily`, `/system`, `/ml/health`, `/ml/latest-prediction`, and `/demo/*`.
- A true lifetime energy total is not exposed by the current API contract. The Overview therefore shows the backend's daily integrated energy value rather than fabricating a lifetime total.
- A validated panel degradation score requires calibrated irradiance/reference data and a validated model. The UI intentionally does not display a made-up score.
- ML inference requires a trained model artifact and working backend inference endpoint. The frontend can call the existing ML endpoints but cannot create/deploy model weights by itself.
- Alert read state is stored in browser local storage because the current API contract does not expose an alert-acknowledgement endpoint. It is local to this browser/device until backend acknowledgement support is added.
