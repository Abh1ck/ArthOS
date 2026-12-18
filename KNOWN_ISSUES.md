# Known limitations

## Phase 9B.2

The project owner verified live Google sign-in. Automated tests covered logout and repeat login with simulated Google responses. Live sign-out and return to the same workspace still need owner confirmation.

## Phase 9B.1

Gemini routing uses a limited vocabulary and a single prior topic. It can select extra specialists. Financial explanations use validated local templates, so unrestricted conversation and reference resolution are limited. Hinglish can select Hindi when no preference is sent. Receipt transcription can be wrong. Review fields manually and never treat a ledger comparison as bank verification. Live tests used synthetic inputs via authenticated REST. Physical audio and browser confirmation interaction remain unverified.

## Phase 9A limitations

- The fallback remembers the previous analytical topic for an unclassified follow-up. It does not infer arbitrary customer references or silently execute actions. A specialist generally supplies the same summary for different questions, with detailed evidence on its page.
- Comparisons use six existing P&L calculations. A combined turn may take several seconds on the full fixture. A missing cost makes comparison profit unavailable. The forecast stays anchored to the scenario date. A new owner has no seeded data.
- Alert review presents evidence only. It does not adjudicate fraud or resolve a provider dispute. Reconciliation review can change the local queue and should be demonstrated on a disposable workspace.
- The typed call simulation, schedule status and provider boundaries are described in [the demo guide](docs/DEMO_READINESS.md). No real speech hardware or external account was tested. Automated browser checks cover layout and selected actions, not exhaustive language quality.

## Earlier limitations

Phase 8 still needs complete language coverage of backend diagnostics, historical evidence, formatting and some controls. Existing messages and merchant identifiers retain their original content. See the [Google verification record](docs/EXTERNAL_CONFIGURATION.md). Browser recognition is locale-hinted and detection uses the returned transcript. The scheduler has no delivery worker or real-time phone agent. Typed simulation can propose a date and record schedule notes. No provider verification or live transfer occurs. See [Phase 8](docs/PHASE8.md).


- Local synthetic demo only. The shared login secret and sessionStorage bearer are unsuitable for production. There is no production identity service. Sign out before handing the browser to someone else.
- The public landing page contains an interactive illustration. Signed-in workspace records come from the selected backend merchant. The dashboard is tied to the December 13, 2026 scenario. Categories use the fixture SKU convention and recovery classification uses seed notes.
- Before Phase 9B.1 no live Gemini credentials were available. Routing and recommendation selections were checked with test doubles. Phase 9B.1 subsequently verified live extraction. Manual entry works offline. Speech support depends on browser permissions, remote recognition availability and installed voices. Physical microphone and audio playback were not exercised.
- No real bank, Paytm, messaging, Sarvam or payment execution. Uploaded images never establish authenticity. Approval decisions have no external side effects. Owner-confirmed manual posting affects the local ledger. New accounts start empty. Promise dates belong to proposed schedules.
- The assistant shows the latest 100 active threads. Activity and approval views show up to 100 recent entries. An archived conversation remains in the database. Basic fallback classification can miss nuanced questions.
- Product margins depend on recorded costs. The prototype has no general returns accounting, bank posting, inventory valuation or currency conversion.
- Vite reports a large JavaScript chunk. The existing Python environment reports a leftover pip metadata warning and Starlette warns about its httpx TestClient. Original visual reference files were empty. Browser interaction checks do not establish full visual or device coverage.
