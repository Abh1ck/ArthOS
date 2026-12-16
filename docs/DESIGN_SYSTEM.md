# Design system

## Phase 8 governing system

Use frontend/src/premium.css after App.css and index.css. The earlier values below describe the original prototype only.

- White surfaces on a #F5F7F5 canvas use #17211D text and #207651 actions. The forecast uses forest #123D32. In dark mode use #101715 for the canvas, #19221F for surfaces, #F3F7F4 for text and #74D7AA for accents. Support light, dark and system preferences.
- Set Manrope at 15px with 1.55 line height and tabular numerals. Use locally bundled Noto Sans Devanagari and Kannada, normal tracking and space for multi-line labels. Use 13px supporting labels, 14px controls, 18px section headings and fluid 28–36px page titles.
- Use 16px surface radii, 20px gaps, soft layered section shadows and a deeper overlay shadow. Reserve accent color for primary actions, selected navigation and the seven-day outlook. Keep warnings and approvals explicit in text.
- The 222px rail collapses to 76px. At 820px and below it opens as a drawer. At narrow widths keep scrolling inside tables, stack cards and keep the bottom-right Munshi launcher clear of the composer. Preserve keyboard focus rings and respect reduced motion. Keep numbers and authoritative identifiers unchanged.
- Public interactions use illustrative data and six original SVG marks. Authenticated figures come from the tenant API. Charts have supporting figures, responsive axes and textual context. Do not use animation to imply live delivery.
- Design guidance used for tokens, composition and implementation included interface-design, design-token, typography-scale, spacing-system, layout-grid, responsive-design, color-expert, color-system, theming-system, dark-mode-design, visual-design-foundations, visual-hierarchy, ui-ux-pro-max, frontend-design, design-taste-frontend, landing-page-design, web-design-engineer, illustration-style, icon-system and data-visualization. Review references included critique-composition, design-token-audit and improve-ui. No external design integrations were enabled.

## Historical prototype direction
Premium, minimalist fintech SaaS. Use compact information-dense layouts, professional typography, thin borders, restrained shadows and generous alignment. Do not imitate uninspectable image references: both supplied files are empty. This implementation follows the text specification pending visual approval.

## Tokens
- Light canvas: `#F7F8FA`; surface: `#FFFFFF`; primary text: `#18181B`; secondary text: `#71717A`; accent: `#169B62`; border: `#E4E4E7`.
- Dark canvas: `#121315`; surface: `#17181A`; raised surface: `#202124`; primary text: `#F4F4F5`; secondary text: `#B0B0B8`; border: `#38393E`.
- Shared CSS custom properties live in `frontend/src/index.css`. Semantic success, warning, danger and info colors remain distinct in both themes for financial clarity.
- Light section elevation uses `0 2px 8px rgba(0, 0, 0, 0.05), 0 1px 2px rgba(0, 0, 0, 0.04)`; dark mode uses subdued shadows and stronger borders. Elevation is reserved for meaningful sections, not every nested control.
- Theme selection initializes from `prefers-color-scheme` when no saved preference exists. The header Sun/Moon toggle persists explicit selection in localStorage.

## Layout and components
- Fixed compact left navigation on desktop; off-canvas drawer on small screens.
- Horizontal metric cards, compact header, bordered panels, side-by-side charts, and scrollable data tables.
- Assistant has a centered welcome state, suggested prompt chips, history, and a wide bottom composer with attachment, voice, and language controls.
- Use 4–6px corner radii for workspace surfaces. Avoid glows, gradients, glass, excessive rounding and decorative badges.
- Charts use emerald for income and neutral grey for expenses, with labels and legends.
- Chart labels, gridlines and tooltips use theme tokens and remain legible in both modes.
- Dialogs, forms, dropdowns, tables, notifications and workspace navigation inherit the global theme tokens.
- Status labels are text-bearing and semantic; do not rely on color alone.

## Accessibility and responsive behavior
- Visible focus states, labelled controls, semantic tables, tab roles, dialog labels, keyboard-operable buttons and reduced-motion support.
- Collapse financial columns into single-column flows on mobile. Tables scroll horizontally rather than hiding financial fields.
- The assistant composer and suggested prompts fit narrow widths; mobile navigation has an explicit close control.
- Assistant history becomes a mobile drawer with a backdrop; confirmation dialogs appear above the drawer and remain pointer-operable.

## Demo communication
Use “synthetic demo data”, “demo preview”, “not connected”, and “not verified” where relevant. Never make an illustrative mock result sound like a live operation.

## Theme implementation and review
The provider is `frontend/src/ThemeProvider.tsx`; reusable toggles are in `frontend/src/components/ThemeToggle.tsx`. Keep page styles on the shared CSS variables rather than page-specific light/dark overrides. Both original reference WebP files are zero bytes; direct reference matching remains pending valid images and developer review.
