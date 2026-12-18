# Phase 9B · External configuration

**Phase 9A runs locally without provider credentials.** No provider account was provisioned or charged. The dashboard links below are for the developer. Twilio and SendGrid are examples for evaluating missing channels, not selected or connected services. Outside the Gemini, Sarvam and Google sign-in checks, live provider behavior, account entitlements, pricing, free allowances and region-specific sender requirements were not tested. Verify them in each account before enabling usage.

## Phase 9B.3.1 · repeatable voice rehearsal

Phases 9B.3 and 9B.3.1 are complete. The project owner completed physical acceptance testing and confirmed progressive transcription, automatic transcript corrections, multilingual replies, Chaitra’s natural female voice and concise financial answers.

Use a synthetic demo and keep private financial details out of speech. [Saaras realtime](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/realtime-streaming) delivers interim text over WebSocket. When a connection fails, look for the after-stop fallback indicator or select Browser speech. Audio recording starts only after user action. New replies play automatically only after enabling Voice conversation in voice settings and confirming consent.

1. Open [ArthOS](http://127.0.0.1:5173/login), hard refresh and sign into the synthetic Sharma Electronics demo. In Conversation select Auto. Use a fresh tab for default speaker choices.
2. In one conversation type “What is my current cash balance?”, “ನನ್ನ ಬಳಿ ಎಷ್ಟು ನಗದು ಇದೆ?”, “मेरा कैश बैलेंस कितना है?” and “Mera cash balance kitna hai?”. Each answer should use its own language and give ₹50,000. Expand Financial details only when needed.
3. Check system volume. Press the microphone, confirm synthetic speech and allow access. Say the Kannada question slowly. Check the waveform and changing text before pressing Stop. Wait for the final text. Correct it if necessary and send once. Verify the response remains Kannada even with English as the profile preference.
4. Select Read aloud. Check that Chaitra says fifty thousand rupees in the response language. Test Pause, Resume and Stop. Confirm each language sounds calm and clear. Check the language menu and override Auto when needed.
5. Open the floating Munshi assistant, enable Voice conversation under voice settings, and send a new question. Interrupt playback with Stop or the microphone. Cancel a new recording and confirm the previous draft returns. Repeat on Voice Assistant. Verify the microphone indicator turns off when stopped or closed.
6. Report language, timing and pronunciation issues without sending recordings, tokens or private data.

## Provider setup

Set `SARVAM_API_KEY` only in ignored backend/.env. Restart `.\Start-ArthOS.ps1` after configuration changes. The Python 3.13 backend uses HTTPX. The backend uses websockets 14–17 and HTTPX. No frontend key or extra SDK is needed. Speech requests consume credits. Check [Sarvam billing guidance](https://docs.sarvam.ai/api/getting-started/pricing) and the account dashboard. Responses did not expose remaining credits.

[Speech recognition](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe) uses `saaras:v4`. Auto requests language detection. Hinglish uses Hindi with codemix. [Synthesis](https://docs.sarvam.ai/api-reference/text-to-speech/convert) uses `bulbul:v4-flash`. The [voice catalog](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/voices) supplies these tested choices.

| Response language | Default | Alternate |
| --- | --- | --- |
| English | chaitra_kn_conversation | simran_en_customer, shubh_enhi_ads |
| Hindi | chaitra_kn_conversation | kavya_hi_conversational, shubh_enhi_ads |
| Hinglish | chaitra_kn_conversation | shubh_enhi_ads |
| Kannada | chaitra_kn_conversation | chetan_kn_conversation |

1. Open http://127.0.0.1:5173/login in Edge or Chrome and use the synthetic Sharma Electronics demo. Open Conversation. Choose the Sarvam settings button and select Auto.
2. Press the microphone, confirm synthetic use and allow browser microphone access. Say “Are there any settlement discrepancies?” Stop, check the transcript and edit it before sending. Expect the demo ₹2,500 variance. Ask “Tell me more about that” in the same conversation.
3. Press Read aloud. Confirm sending the full answer only if all details are synthetic. Check the selected speaker, pause, resume, stop and replay. Turn down device volume before testing. Browser autoplay policy may require a second click.
4. Open floating Munshi, confirm the same history and cancel a recording. Repeat with “मेरे पास कितना नकद है?” and “ನನ್ನ ಬಳಿ ಎಷ್ಟು ನಗದು ಇದೆ?” Then select Hinglish and say “Mera cash balance kitna hai?” Check the detected language and pronunciation of amounts. Mixed input can produce a Roman-script Hinglish response.
5. Deny microphone permission and check typing still works. Switch to Browser speech in voice settings or use Voice Assistant. Browser recognition may also process audio remotely. Test at mobile width and with reduced motion.

ArthOS processes recordings in memory. The current synthesized clip may stay in tab memory for replay. Submitted conversation text persists as before. Use synthetic material only. Never send personal details or real financial information. No telephone calls are made.

## Phase 9B.2 · local Google sign-in

The project owner verified live Google sign-in. Automated tests covered logout and repeat login with simulated Google responses. Live sign-out and return to the same workspace still need owner confirmation. Sign out of ArthOS, confirm the dashboard is protected, then use the same Google account and confirm the original workspace opens without new onboarding.

Use the same browser tab and `http://127.0.0.1:5173` throughout. Set the authorized redirect to `http://127.0.0.1:5173/oauth/callback`. Restart `.\Start-ArthOS.ps1` after changes. The launcher runs the API from backend against workspace.db. `GET /api/v1/auth/google` indicates settings presence only. A transient availability failure offers a retry.

Choose Continue with Google on Sign in or Create account. Complete consent within five minutes. A new verified identity receives a separate empty merchant. Complete business details in the profile drawer. If an existing password account has the same email, confirm its password and explicitly choose Link Google and sign in. A different linked identity cannot replace the original. Use the original method if you decline linking. Repeat sign-in checks the Google subject. Confirm sign-out and return to the same workspace. Never share callback URLs, session tokens, authorization codes or passwords.

## Phase 9B.1 · Gemini rehearsal

Keep the API key only in the ignored backend environment. Set `GEMINI_MODEL=gemini-3.5-flash-lite` and restart the backend. Leave either setting unset to rehearse offline. No billing change is required for the local path.

Only demo users can use the provider. Munshi sends generic words from a fixed financial vocabulary, a language hint and the previous scoped specialist topic. Raw transcripts, identifiers, amounts and customer rows stay local. Unknown words are omitted. Gemini chooses agents, focus, language and advice from a constrained schema. Local services compute values, render localized explanations and gate suggestions on evidence. An explicit “in Hindi” or “in Kannada” overrides the preference for one turn. Direct financial specialist calls stay local. MCP remains separate.

Inspect `provider_status` on chat responses or in voice run evidence. Only `live` means a validated Gemini plan. Local states include `disabled` and `local_only`. Diagnostics include `credentials`, `quota`, `timeout`, `network`, `unavailable`, `unsupported`, `invalid_response` and `error`. Network failures and 503 allow one retry. The SDK timeout is 25 seconds per attempt. Quota errors stop immediately.

Confirmed images leave the machine. Use synthetic receipts only. Confirmation cannot detect private information in pixels. Send raw bytes to `POST /api/v1/receipts/extract?synthetic=true`. Missing amount or reference skips comparison. Review `missing`, the extracted claims and any demo records. Only the reference, amount and ledger evidence drive the match. Names, displayed status and date remain unverified claims. A 503 includes a safe `X-Provider-Status` response header. Use manual entry when unavailable.

## Configuration matrix

Only variables actually read by ArthOS appear here. Existing integrations read the ignored **`backend/.env`** through `backend/app/core/config.py`. Never place a secret in a frontend environment, a screenshot, a test fixture or Git.

| Service and purpose | Dashboard and credentials | ArthOS configuration and settings | Is configuration sufficient? | Fallback |
|---|---|---|---|---|
| Google Gemini · classify questions and select a recommendation theme | [AI Studio keys](https://aistudio.google.com/app/apikey) · project API key and available model ID | `backend/.env` · `GEMINI_API_KEY`, `GEMINI_MODEL`. Choose a model that supports JSON schema output | Adapter in `services/providers.py`. Yes for a live trial with model access. Live structured routing verified in Phase 9B.1 | Local classification and evidence templates |
| Receipt image analysis · extract a claim | [AI Studio](https://aistudio.google.com/) · same project key | Same two variables, same model. It must also accept images. No separate vision key | Gemini extraction adapter implemented. Two synthetic images verified in Phase 9B.1 | Manual claim form. Extraction failure returns 503 for an otherwise valid image |
| Google OAuth · optional owner sign-in | [Google Cloud](https://console.cloud.google.com/auth/clients) · Web application client ID and secret | `backend/.env` · `ARTHOS_GOOGLE_CLIENT_ID`, `ARTHOS_GOOGLE_CLIENT_SECRET`, `ARTHOS_GOOGLE_REDIRECT_URI` | Authorization code flow implemented. Configure consent, test accounts and exact redirect URI before a live trial | Local email/password and separate synthetic demo |
| Sarvam AI · transcription and synthesis | [Sarvam dashboard](https://dashboard.sarvam.ai/) | `SARVAM_API_KEY` in backend/.env only | Authenticated REST, verified with synthetic data | Browser speech and editable typed chat |
| Telephony · outbound voice | [Twilio Console](https://console.twilio.com/) · if selected, account SID, API key SID and secret, voice-enabled number | No binding. Choose permitted destination and caller ID. Configure signed callback handling only after implementation | No. Needs provider adapter, call control, consent checks, secure callbacks, interruption handling and a worker | Typed call simulation, proposed date and unsent schedule |
| SMS · send an approved reminder | [Twilio Console](https://console.twilio.com/) · if selected, account SID, API key SID and secret, approved sender or Messaging Service | No binding. Confirm destination permissions, sender registration and templates | No. Needs transport, idempotent dispatch, retries, status callbacks and opt-out handling | Draft and local approval only |
| Email · approved reminders | [SendGrid keys](https://app.sendgrid.com/settings/api_keys) · if selected, restricted mail-send key and verified sender | No binding. Verify sender/domain and choose mail template | No. Needs adapter, queue, recipient validation, bounce and suppression handling | Unsent draft and schedule |

## Verification order

1. **Establish the offline baseline.** Use the [demo guide](DEMO_READINESS.md) and synthetic inputs. In Settings inspect Integrations. `GET /api/v1/integrations` reports whether Gemini fields are present. It does not test credentials. Record the deterministic cash answer before changing configuration.
2. **Gemini routing.** Follow [Google’s API key guide](https://ai.google.dev/gemini-api/docs/api-key). Select a supported model ID from the account. Set both variables locally, restart the combined launcher and ask “Upcoming cash shortage?”. Inspect the signed-in `POST /api/v1/chat` response in browser developer tools without copying headers. Require `mode` to say “Gemini routing · validated templates”, `failed=false` and the same underlying ₹8,000 gap. A deterministic result proves fallback only. Confirm the offline path separately with the optional credentials unset in an isolated test environment.
3. **Receipt extraction.** Use a deliberately synthetic JPEG or PNG under 2,000,000 bytes and 12 megapixels. In Payment Security upload it and compare the returned reference and paise with the visible text. Assert `verified=false` even on a ledger match. Invalid images should be rejected. The server decodes and re-encodes before external submission. Neither this process nor the provider establishes authenticity.
4. **Google OAuth.** In Google Cloud configure branding, audience and any required test users. Create a web client with origin `http://127.0.0.1:5173` and callback `http://127.0.0.1:5173/oauth/callback`. Set the same callback in `ARTHOS_GOOGLE_REDIRECT_URI` with the client ID and secret. Restart and verify `GET /api/v1/auth/google` returns enabled. Use Continue with Google on a test identity with a new email. Check return to the workspace, logout and repeat login to the same account. Check a cancelled flow and invalid state do not grant access. Existing password accounts are not automatically linked by email. See [Google’s web server flow](https://developers.google.com/identity/protocols/oauth2/web-server).
5. **Speech.** Follow the Phase 9B.3.1 rehearsal above. Check browser fallback without credentials as well as the configured path.
6. **Delivery adapters require a separate implementation decision.** Choose providers before creating credentials. Use isolated test destinations and explicit permission. For every transport test rejection before approval, duplicate suppression, cancellation, payment clearance and withdrawn consent immediately before dispatch. Validate signed callbacks, replay protection and audit entries. A provider request ID means submission only. Require verified status evidence for delivery.
   - [Voice](https://www.twilio.com/docs/voice/quickstart) · verify automated disclosure, consent, spoken language, interruption, stop request and owner-reviewed promise date with an authorized test number.
   - [SMS](https://www.twilio.com/docs/messaging/quickstart) · verify approved body and destination, message ID, delivery callback, failure path and opt-out.
   - [Email](https://www.twilio.com/docs/sendgrid/ui/account-and-settings/api-keys) · use a controlled mailbox. Verify sender identity, inbox receipt, rejected recipient and suppression handling.

Do not enable any channel solely because a schedule has been approved. There is no production deployment, bank connection, payment transfer or delegated financial authority in this phase.
