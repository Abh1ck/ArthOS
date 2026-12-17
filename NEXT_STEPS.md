# Next steps

## After Phase 9B.1

Restart the existing launcher and rehearse the approved demo on the presentation machine. Check the synthetic image confirmation, microphone permission and speech playback in each language. Keep provider configuration private. Await approval for further integrations.

## Earlier Phase 9B · developer configuration

1. Restart the existing launcher and rehearse [the local sequence](docs/DEMO_READINESS.md) without credentials. Preserve the seeded database and edited workspace.
2. Follow [the configuration matrix](docs/EXTERNAL_CONFIGURATION.md) for Gemini routing, image extraction and optional Google sign-in. Test one integration at a time using synthetic data. Do not commit configuration.
3. Verify real microphone permissions and playback on the presentation machine. Sarvam and outbound channels require code and explicit provider selection first. The local schedule does not dispatch.
4. Continue native-language and accessibility review, especially raw evidence and failure states. Keep demo and provider status distinct.

## Earlier Phase 8 checklist

First open the seeded workspace in Hindi and Kannada. Exercise transaction filters, approval payloads, error paths, recovery history and assistant screen-reader labels. Move remaining user-facing literals into phrases.ts, localize API status codes and date formats, and add regression checks without translating identifiers. Then check mobile keyboard focus, physical audio and a real Google callback on the presentation device. Do not enable live messaging, calling or payment providers without separate authorization.


The master request supersedes the previous phase stops. Use [README.md](README.md) and [the demo guide](docs/DEMO_GUIDE.md) for local rehearsals.

1. Run `.\Start-ArthOS.ps1` from the project root. The persistent workspace is separate from the original seed. Verify the target presentation machine's microphone permission, browser recognition and installed speech voices. Keep editable text available.
2. If Gemini credentials are supplied, test a synthetic question and receipt with both variables set. Confirm the returned mode and ledger evidence. Keep credential-free operation available.
3. Review the uncommitted changes and known limitations. No deployment, commit or push is authorized. Do not regenerate the dataset.
