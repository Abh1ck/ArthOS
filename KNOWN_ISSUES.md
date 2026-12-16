# Known limitations

- Local synthetic demo only. The shared login secret and sessionStorage bearer are unsuitable for production. There is no production identity service. Sign out before handing the browser to someone else.
- The public landing page contains a static illustration. Signed-in workspace records come from the selected backend merchant. The dashboard is tied to the December 13, 2026 scenario. Categories use the fixture SKU convention and recovery classification uses seed notes.
- No live Gemini credentials were available. Routing and recommendation selections were checked with test doubles. Real Gemini extraction remains unverified. Manual entry works offline. Speech support depends on browser permissions, remote recognition availability and installed voices. Physical microphone and audio playback were not exercised.
- No real bank, Paytm, messaging, Sarvam or payment execution. Uploaded images never establish authenticity. Approval decisions have no external side effects. No invoice payment posting, promise creation or merchant profile editing.
- The assistant shows the latest 100 active threads. Activity and approval views show up to 100 recent entries. An archived conversation remains in the database. Basic fallback classification can miss nuanced questions.
- Product margins depend on recorded costs. The prototype has no general returns accounting, bank posting, inventory valuation or currency conversion.
- Vite reports a large JavaScript chunk. The existing Python environment reports a leftover pip metadata warning and Starlette warns about its httpx TestClient. Original visual reference files were empty. Browser interaction checks do not establish full visual or device coverage.
