# ArthOS portfolio

![ArthOS with Munshi and six financial specialists](01-cover.png)

## Suggested LinkedIn sequence

| Image | What it shows |
| --- | --- |
| [Cover](01-cover.png) | ArthOS identity and the real dashboard |
| [Dashboard](02-dashboard.png) | The synthetic shop’s seven-day cash outlook |
| [Munshi](03-munshi.png) | A cash question with a Finance Manager result and supporting figures |
| [Team](04-team.png) | Interactive relationship map above recorded activity |
| [AI and MCP](05-architecture.png) | Architecture illustration showing both API entry points |
| [Multilingual voice workspace](06-multilingual-voice.png) | A Hindi question typed into the editable transcript and answered locally |
| [Dark dashboard](07-dashboard-dark.png) | The same financial outlook in dark mode |
| [Responsive comparison](08-responsive.png) · [Mobile original](08-mobile.png) | Desktop and phone layouts |
| [Roadmap](09-roadmap.png) | Completed capabilities and paused telephone work |
| [Approvals](10-approvals.png) | Seeded pending requests. No approval action taken |
| [Floating Munshi](11-floating-munshi.png) | Chat beside the dashboard |

Desktop PNGs are 1920 × 1080. The phone capture uses a 390 × 844 CSS viewport at 2× density. The cover and responsive comparison use captured screens. The architecture and roadmap are explanatory graphics rendered from [the board template](../../backend/scripts/portfolio.html). The screenshots contain only synthetic records. No recording, speech synthesis, Gemini request or call is needed to make these images.

## Reproduce on Windows

Use the existing backend virtual environment, installed frontend packages, Microsoft Edge and free loopback ports 8019 and 5187. Run from the project root.

```powershell
Set-Location .\backend
.\.venv\Scripts\python.exe -m scripts.portfolio
```

[The capture script](../../backend/scripts/portfolio.py) runs local Vite and FastAPI through the isolated browser harness. It reads a copy of the original fixture, applies migrations to the copy and signs in with an ephemeral demo key. It disables Gemini and Sarvam in the child process, opens a fresh browser profile and uses reduced motion for consistent captures. The script replaces the named PNGs here and writes a review sheet to the Windows temporary directory. Review before publishing.

## Before and after

| Earlier interface | Current interface |
| --- | --- |
| [Dashboard](../screenshots/dashboard.jpg) with generic navigation symbols | [Dashboard](02-dashboard.png) with the same specialist marks used in reports and answers |
| [Floating chat](../screenshots/munshi.jpg) over the page | [Wide-screen chat](11-floating-munshi.png) with reserved space, agent attribution and expandable evidence |
| Generic animation while listening | Metered microphone and playback samples when available. Browser-native speech retains text status |
| Run history after completion | Request-scoped activity while running, followed by stored outcomes |

The earlier screenshots are historical QA references. The interactive map is an illustration. Running indicators require observed backend activity. Fast runs can finish between polls and appear only as completed outcomes. The voice image documents the interface and local answer, without implying that a provider was called.
