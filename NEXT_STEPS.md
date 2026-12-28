# Next steps

## Portfolio review

Review the [local screenshots](assets/portfolio/README.md) and choose the images for the technical update. Recheck physical voice meters when a provider session is authorized. No publication or paid requests are scheduled.

## Phase 9B.4 · Real AI telephone calls · paused

Phases 9B.3 and 9B.3.1 are fully complete. The owner accepted the physical voice experience. The starting point is the local branch `backup-before-telephony`. The current call simulator and reminder schedule do not dial or dispatch anything.

### First task

Agree on the telephony provider, supported call direction, approved test number, consent process and spending limit with the owner. Review the selected provider’s current documentation before implementation. No provider selection, paid setup, external deployment or live call is authorized by the checkpoint.

### Proposed verification sequence

1. Design a provider adapter that keeps credentials on the backend. Separate simulated and real calls in the UI and audit history.
2. Test with mocked calls first. Check tenant isolation, signed callbacks, duplicate events, timeouts, hang-up and cancellation. Recheck outstanding balances and approval immediately before dialing.
3. Plan an explicitly approved call to a consenting test recipient using synthetic data. Include AI disclosure, language choice, interruption and opt-out. Avoid recording or storing raw audio by default.
4. Keep financial calculations and payment confirmation in existing services. A spoken promise must never mark an invoice paid. Re-run the [browser voice rehearsal](docs/EXTERNAL_CONFIGURATION.md) alongside telephony regression tests.

### Separate follow-up

Phase 9B.2 live Google sign-in was verified. Owner confirmation of sign-out and return to the same workspace remains separate from voice acceptance.

## Earlier Phase 9B · developer configuration

1. Restart the existing launcher and rehearse [the local sequence](docs/DEMO_READINESS.md) without credentials. Preserve the seeded database and edited workspace.
2. Follow [the configuration matrix](docs/EXTERNAL_CONFIGURATION.md) for Gemini routing, image extraction and optional Google sign-in. Test one integration at a time using synthetic data. Do not commit configuration.
3. Verify real microphone permissions and playback on the presentation machine. Outbound channels require code and explicit provider selection first. The local schedule does not dispatch.
4. Continue native-language and accessibility review, especially raw evidence and failure states. Keep demo and provider status distinct.

## Earlier Phase 8 checklist

First open the seeded workspace in Hindi and Kannada. Exercise transaction filters, approval payloads, error paths, recovery history and assistant screen-reader labels. Move remaining user-facing literals into phrases.ts, localize API status codes and date formats, and add regression checks without translating identifiers. Then check mobile keyboard focus, physical audio and a real Google callback on the presentation device. Do not enable live messaging, calling or payment providers without separate authorization.


The master request supersedes the previous phase stops. Use [README.md](README.md) and [the demo guide](docs/DEMO_GUIDE.md) for local rehearsals.

1. Run `.\Start-ArthOS.ps1` from the project root. The persistent workspace is separate from the original seed. Verify the target presentation machine's microphone permission, browser recognition and installed speech voices. Keep editable text available.
2. If Gemini credentials are supplied, test a synthetic question and receipt with both variables set. Confirm the returned mode and ledger evidence. Keep credential-free operation available.
3. Review the uncommitted changes and known limitations. No deployment, commit or push is authorized. Do not regenerate the dataset.
