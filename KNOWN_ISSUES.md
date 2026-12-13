# Known issues and limitations

- Both provided WebP references are zero bytes, so their visual design could not be inspected. Current UI follows the written specification and needs owner visual review.
- All business and transaction records are fictional demo data. Values and trends are illustrative, not accounting, tax, investment, or payment advice.
- Login, settings, approvals, invoice payments, reminder drafts, reconciliation and CSV export are frontend demo behavior only. No external actions occur.
- Assistant results are simulated previews; no AI service is connected.
- Receipt uploads are only locally previewed. No OCR, authenticity, or fraud verification is available.
- Microphone, transcription and speech playback are unavailable.
- State changes are in-memory except the demo language selection stored in browser local storage. Reloading resets payment and approval actions.
- Product margin/source values are deterministic sample records and should be validated with a merchant before any production use.
- `npm run build`, `npm run lint`, `npm test` (9 tests), and the described browser checks pass. Vite emits a non-blocking warning for an 864.26 kB minified JavaScript chunk (247.84 kB gzip); consider code splitting if bundle optimization is prioritized.
