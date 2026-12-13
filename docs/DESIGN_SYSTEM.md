# Design system

## Direction
Premium, minimalist fintech SaaS. Use compact information-dense layouts, professional typography, thin borders, restrained shadows and generous alignment. Do not imitate uninspectable image references: both supplied files are empty. This implementation follows the text specification pending visual approval.

## Tokens
- Canvas: `#F7F8FA`; surface: `#FFFFFF`
- Primary text: `#18181B`; secondary text: `#71717A`
- Accent: `#169B62`; border: `#E4E4E7`
- Status colors are restrained and semantic (emerald, amber, red, blue-grey).

## Layout and components
- Fixed compact left navigation on desktop; off-canvas drawer on small screens.
- Horizontal metric cards, compact header, bordered panels, side-by-side charts, and scrollable data tables.
- Assistant has a centered welcome state, suggested prompt chips, history, and a wide bottom composer with attachment, voice, and language controls.
- Use 4–6px corner radii for workspace surfaces. Avoid glows, gradients, glass, excessive rounding and decorative badges.
- Charts use emerald for income and neutral grey for expenses, with labels and legends.
- Status labels are text-bearing and semantic; do not rely on color alone.

## Accessibility and responsive behavior
- Visible focus states, labelled controls, semantic tables, tab roles, dialog labels, keyboard-operable buttons and reduced-motion support.
- Collapse financial columns into single-column flows on mobile. Tables scroll horizontally rather than hiding financial fields.
- The assistant composer and suggested prompts fit narrow widths; mobile navigation has an explicit close control.

## Demo communication
Use “synthetic demo data”, “demo preview”, “not connected”, and “not verified” where relevant. Never make an illustrative mock result sound like a live operation.
