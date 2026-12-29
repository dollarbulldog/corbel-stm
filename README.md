# CORBEL-STM™ ACI 318-25 | Windows + Web
Developed by ALPS CONSULTANTS, Copyright 2026.
Adisorn Owatsiriwong, D.Eng. · alpsconsult@gmail.com · www.alpsconsult.net

## Architecture
- **Local development:** Windows 64-bit + licensed MATLAB R2024a + Python 3.11 + Streamlit. Browser connects to loopback on port 8501; no Internet exposure.
- **Public web deployment:** Streamlit Community Cloud serves an authenticated frontend (Google OIDC, verified email and allowlist). Only approved accounts can use the app. The frontend calls the Windows calculation service through a configured HTTPS reverse proxy. The service validates requests and runs the original .m functions on Windows through MATLAB Engine. MATLAB source stays on Windows. The app must not use an exposed local preview.
- **Production prerequisites:** Confirm MathWorks license permits this server/shared use; select an always-on authorized Windows machine, install the service, and configure a secure HTTPS reverse proxy/tunnel with request size and rate limits. Keep the service bound to loopback. Do not port-forward Windows or expose MATLAB directly. If licensed deployment is not appropriate, consider MATLAB Compiler SDK and its matching runtime instead. A running Windows session and a reachable HTTPS backend are required for this Engine version.

## Step 1 — run locally
1. Extract this ZIP to a local folder, e.g. C:\\ALPS\\CORBEL_STM_WEB.
2. Confirm MATLAB R2024a is installed and licensed. In MATLAB run `version('-release')` and confirm `2024a`.
3. Install 64-bit Python **3.11** from python.org, including the Windows py launcher. R2024a supports 3.9–3.11, not 3.12.
4. Double-click **setup_windows.cmd**. It creates an isolated Python environment, installs Python libraries including MATLAB Engine 24.1.3, and runs the real MATLAB verification script.
   If the installation of matlabengine fails, check the installation and Python architecture. With the same virtual environment active, MathWorks also documents installing from the engine folder inside matlabroot. Do not install a later Engine version.
5. Double-click **run_local.cmd**. Open http://127.0.0.1:8501 if the browser does not open automatically.
6. Run Calculate and compare maximum DCR, individual faces, STM geometry and report with the MATLAB GUI. Run SA for both SINGLE_CORBEL and DOUBLE_CORBEL. The optimizer is stochastic; compare feasibility and recomputed DCR/cost, not exact iteration history.

The original MATLAB desktop GUI is included. Stop the local web process with Ctrl+C. The local preview is deliberately bound to 127.0.0.1 and requires no Google credentials; do not tunnel or publish this mode.

## Step 2 — prepare the protected Windows backend
1. Close the local web preview before starting the server (to avoid competing MATLAB sessions).
2. Double-click **run_backend.cmd**. A random token is generated privately to backend-token.txt on first run. Keep this file confidential and never commit it to GitHub.
3. The API binds only to http://127.0.0.1:8765. A trusted, authorized reverse proxy must terminate TLS and route the dedicated hostname to that loopback address. No direct LAN or public binding is configured. Apply request body limits (e.g. 64 KiB), rate limits, and a suitable calculation timeout (e.g. 300 s); restrict proxy administration. Only expose /calculate and /health. A token-protected health endpoint confirms HTTP connectivity, not MATLAB readiness until the first calculation.
4. Use a stable HTTPS hostname on an always-on Windows host. Do not expose the Python local preview. The backend accepts only a fixed JSON schema and two modes, run and optimize; no arbitrary MATLAB evaluation. Requests serialize and return busy if a job is already running. No actual reverse proxy is installed by this package. If the host sleeps/shuts down, public calculations will be unavailable.
5. Copy backend-token.txt's value privately into Streamlit's backend token secret. Never share it through chat or GitHub.

## Step 3 — deploy the Streamlit frontend
Use the separate **CORBEL_STM_Streamlit_Frontend.zip**. It contains only the web UI and remote client, not the MATLAB code, Windows engine or any real credentials.
1. Create a GitHub repository (prefer private for code confidentiality) named corbel-stm, and upload the extracted frontend files, including the .streamlit directory and .gitignore.
2. Log into https://share.streamlit.io using GitHub, choose Create app, repository, main branch, entry point app.py. Choose a unique subdomain such as corbel-stm-alps; set app viewing to public, not public source unless intentional.
3. In an authorized Google Cloud project, create OAuth client type Web application. Register the exact deployed URL plus /oauth2callback as an authorized redirect URI. Set the consent screen as appropriate for the approved accounts. Use an authorized OAuth Client ID and secret; no secrets go into the repository.
4. In Streamlit app Settings / Secrets, fill the template .streamlit/secrets.example.toml. Provide the real Google Client ID and secret, a separate cryptographically random cookie secret, the exact redirect URI, allowlist emails and the backend HTTPS endpoint/token. Generate the cookie secret on Windows with:
   ` .venv\\Scripts\\python.exe -c "import secrets; print(secrets.token_urlsafe(48))" `
5. Verify with an approved Google email (initial proposal: approved.user@example.com), then in a separate browser session test a non-approved account and a signed-out user. Login credentials alone do not authorize use; the verified Google email must match the allowlist. To revoke a user remove the email from Streamlit Secrets and restart the app if needed.
6. Run both corbel models and SA through the deployed frontend. Verify each result against MATLAB desktop before use for engineering work.

No live credentials, public backend, GitHub repository, or deployed Streamlit URL are provisioned by this ZIP.

## Functionality and scope
- Existing MATLAB calculation and SA functions, original GUI and report computation retained unchanged; web adapters export JSON and PNG.
- Geometry auto-computes h=h1+h2, cover=40+db/2, d=h-cover, xmax=av+bl/2. The form follows desktop defaults (d=450 mm with default DB20; the older CSV/GUI seed value is not authoritative after auto-depth).
- DCR table row colors: green <0.6, orange 0.6–0.9, red >0.9. Successful SA updates input fields; failed SA leaves original inputs and shows the original fixed-cx recommendation. Fixed initial geometry plot scale after successful SA; optional Zoom extents. SA final iteration log and TXT report available; no live iteration-by-iteration progress, cancellation or web PDF report in this build.
- User-specific input state held in each Streamlit session. JSON import/export and direct PNG download. No persistent cloud project database, no login credentials stored in repository. DCR PASS/NG reflects the retained solver, not a certification or a complete detailing/anchorage compliance assessment.

## Tests
`python -m unittest discover -s tests -v` (requires FastAPI, httpx; development only). These test validation, login allowlist predicate, authenticated API routing, and a mock MATLAB adapter. The actual Windows verification is `python verify_matlab.py`, run automatically by setup. It checks both model types and numerical DCR parity between the direct original solver and web adapter, and verifies PNG output. Actual MATLAB and OAuth end-to-end testing have not been performed in the build environment. SA numerical acceptance must be checked on Windows.

## Sources
- MathWorks Python compatibility: https://www.mathworks.com/support/requirements/python-compatibility.html
- MATLAB Engine 24.1.3 for R2024a: https://pypi.org/project/matlabengine/24.1.3/
- Streamlit authentication: https://docs.streamlit.io/develop/concepts/connections/authentication
- Streamlit Community Cloud: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

Optional optimizer regression: after setup, execute `.venv\Scripts\python.exe verify_sa.py` from the extracted folder. It checks successful SA solutions against the direct MATLAB engine and checks preservation of the original geometry when no feasible candidate is found. Stochastic non-convergence is not a software test failure. The script does not certify the underlying engineering formulas.
