# ArthOS Phase 8 · 16 December 2026

## Local use

Run `.\Start-ArthOS.ps1` in C:\ArthOS after stopping an older launcher with Ctrl+C. Keep the original fixture and existing workspace. The launcher applies Alembic to workspace.db only. Open http://127.0.0.1:5173/ and choose Create account for a new, empty merchant. Sign in with email and password. For populated synthetic records choose Sign in → Synthetic demo → Sharma Electronics. The local key is the value of ARTHOS_DEMO_LOGIN_SECRET in ignored backend/.env. Keep it private. No external service key is needed for this path.

Use synthetic information only. The prototype has an eight-hour tab session, scrypt password hashing, API-side token digests, login throttling and server revocation on owner sign-out or password rotation. Signed demo tokens retain their existing lifetime. The account email is read-only. Session storage, single-process throttling and local SQLite need a production security review. No email verification or password recovery service is configured.

## Optional Google sign-in

1. In Google Cloud select or create a project. In Google Auth Platform complete Branding and Audience. For external testing add the intended Google accounts as test users. Configure the basic openid, email and profile scopes.
2. Under Clients create a Web application client. Set the authorized JavaScript origin to `http://127.0.0.1:5173` and the authorized redirect URI to `http://127.0.0.1:5173/oauth/callback`. Use the same host throughout.
3. In backend/.env set ARTHOS_GOOGLE_CLIENT_ID and ARTHOS_GOOGLE_CLIENT_SECRET to that client's credentials and ARTHOS_GOOGLE_REDIRECT_URI to the exact callback above. Never place the secret in a Vite variable. Restart the launcher.
4. Use Continue with Google. Verify the callback, sign out, then repeat with the same Google account. A matching local email is never automatically linked. The OAuth flow checks state, PKCE, nonce, audience and verified email. A live client was unavailable for verification. See [Google OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect).

Optional Gemini routing and receipt extraction use GEMINI_API_KEY and GEMINI_MODEL in backend/.env. Browser recognition can send audio to the browser provider. Physical audio and live Gemini were not verified. There is no outbound call, SMS or email adapter to activate by adding credentials.

## Scope and files

- 8.1 and 8.2 use frontend/src/premium.css, App.css, ThemeProvider, Shell, Marks, specialists, LandingPage and welcome.css for shared typography, sidebar, themes, motion and the public illustration. See [visual guidance](DESIGN_SYSTEM.md).
- 8.3 uses backend/app/api/v1/accounts.py, api/dependencies.py, models/workspace.py, migration 81ad708cf100, frontend services/owner, LoginPage, Owner and SettingsPage. Existing merchant identities stay separate.
- 8.4 uses Munshi, Payment, services/munshi, services/api, AssistantPage, VoicePage, actions.py and orchestrator.py. Select a customer or unpaid invoice in Finance, or type “Rahul ne 5000 rupaye pay kiye hain, update kar do.” Resolve matches explicitly. Check the invoice, amount, mode and unique reference. A five-minute preview requires confirmation. Reported claims stay pending. Manual receipts change the local ledger and allocations. Neither verifies a bank payment. Avoid confirming manual entries during a baseline demonstration.
- 8.5 uses i18n, Languages and phrases across navigation, accounts, dashboard, charts, controls and agent pages. Browser speech uses a locale hint followed by editable transcript detection. The fallback understands a limited set of Hinglish expressions. Stored content, historical descriptions, some agent evidence, errors, accessible labels and date formats may remain in English. Language changes affect new answers. They do not rewrite messages or financial identifiers.
- 8.6 uses Reminder, RecoveryPage, ApprovalsPage and actions.py. Select a contact with consent and an unpaid balance. Review the localized draft, schedule in local business hours, choose an interval and cap, then submit for approval. Phone simulation accepts a typed reply such as “Main paanch din baad payment karunga”. Confirming the date prefills a proposed follow-up. Reply notes and promise date are part of the saved schedule. No live audio call, background dispatch, confirmed delivery, automated retry or separate promise ledger entry occurs. Status is evaluated on read. A simulated stop blocks that proposal and does not change an existing consent record.
- 8.7 includes backend/tests/test_workspace.py, scripts/demo_smoke.py, frontend/src/phase8.test.tsx and [selected captures](../assets/screenshots/). The browser script uses loopback ports 5187 and 8019, a temporary Edge profile and an isolated migrated fixture copy. It refreshes QA screenshots. Run from backend with the existing environment. Do not point it at the persistent workspace.

## Verification boundary

The baseline had 15 frontend tests. Phase 8 has 19 frontend and 52 backend tests. The Edge checks cover a dashboard matrix of five widths, three languages and two themes. The additional route check uses 390 px in English. This is not a full device, screen-reader or translation audit. See [current state](../CURRENT_STATE.md) for results and remaining work.