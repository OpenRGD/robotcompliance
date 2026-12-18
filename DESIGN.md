# Robot Compliance — DESIGN.md

## Selected design reference

Owner selection: [INPS Design / Sirio](https://www.inps.design/), 18 December 2026. RC-007A.1B adopts a documentary, service-oriented language rather than the previous generic SaaS composition. Independent adaptation, not an INPS service or full Sirio implementation. Public release remains separate.

## Foundations

- Use the pinned [Sirio-derived tokens](portal/RC-007A.1B/tokens.json): dark blue headings and navigation, action blue, cyan accent, neutral text, white and pale blue surfaces. Rectangular controls and limited radius.
- Titillium Web for navigation, headings, forms; Lora for editorial introductions; Roboto Mono for IDs and numbers. Unmodified WOFF2 assets from the pinned Sirio kit; OFL notices from pinned Google Fonts source. No external font service.
- Two-level masthead and textual navigation, numbered information rows instead of repeated marketing cards, left-aligned editorial lead and a distinct service-entry panel. Workspace uses a desktop topic sidebar and reading pane, compact mobile section navigation; stepper and accordions retain the existing native controls.
- Avoid pill-heavy components, gradients, redundant visual decoration and ornamental KPI cards. Keep brand mark and name independent. No INPS logos, seals, photos or copied editorial text. Original research and interaction engine preserved.

## Attribution

Design inspiration and selected token values: INPS, [Sirio Design System](https://www.inps.design/), documentation CC BY 4.0 ([license](https://creativecommons.org/licenses/by/4.0/)); adapted for Robot Compliance. [Sirio Web Kit at dfa70641b70ddeb776076d2fd3ee8f74fe0155ba](https://github.com/INPS-it/sirio-kit-web/tree/dfa70641b70ddeb776076d2fd3ee8f74fe0155ba) declares MIT in README. Inspected pinned _variables.scss, foundation/_grid.scss, foundation/_typography.scss, form/_buttons.scss, components/_accordion.scss, components/_stepper.scss, components/_tab.scss and components/_breadcrumb.scss. Original CSS/HTML and existing JS; no wholesale import or claim of current-library conformance. Fonts licensed SIL OFL 1.1 (see portal/RC-007A.1B/licenses). No trademark rights asserted.

## Acceptance

Human aesthetic preference, accessibility and cross-browser verification remain separate. Existing functional acceptance, corpus, graph, workspace authority and public release boundaries remain unchanged.
