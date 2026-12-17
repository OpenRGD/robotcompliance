# RC-004A — Regulatory Monitoring Engine & Source Change Detection

Baseline: `c49323872476c37b50e6e21bb4b7573cd31333e6`. Research candidate; no automatic editorial, legal or operational authority.

## Scope

Read-only pilot for 10 curated public sources. EUR-Lex OJ L public RSS, Commission Machinery Regulation and Directive standards indexes, current Machinery and AI texts, CRA and PLD reference pages including the known corrigendum, ISO 13482 edition 2 metadata, and the EN 50742 issuer announcement. The initial reference list is intentionally non-exhaustive. Original act/reference pages are not guaranteed current consolidated views: watch their metadata and links, then verify amendments and authentic OJ separately. No registration, paid standards, crawling, arbitrary URLs or authentication. RSS endpoint identified via the [EUR-Lex predefined alerts help](https://eur-lex.europa.eu/content/help/search/predefined-rss.html?locale=en). Source IDs, URLs, markers, scope and links to the frozen corpus are in [sources.json](sources.json).

## Design

1. Bounded GET, HTTPS host allowlist, same-host redirects only, explicit MIME and expected markers, response limit 4 MiB, socket timeout 15s, no automatic retry, no credential forwarding. Unexpected response, blocked access, empty feed or malformed data is SOURCE_ERROR. Never follow extracted document links automatically or bypass access controls.
2. Keep raw SHA-256 and normalized visible HTML/content-reference fingerprint separately; ignore common chrome/script tags. RSS item identity/digest is stable across item ordering. Keep only hashes, lengths, official identifier signals and bounded item metadata. No full legal pages, raw feeds, ISO/IEC text or browser screenshots are stored. No claim that normalization captures every legal change. HTML noise/false positives and silent publisher changes are possible.
3. Per-source last good observation retained across failed requests. Initial observation is BASELINE_OBSERVED; identical bytes/normalized fingerprint UNCHANGED_OBSERVATION; same fingerprint with changed raw bytes REPRESENTATION_CHANGED; changed fingerprint CONTENT_CHANGE_CANDIDATE or FEED_CHANGE_CANDIDATE. A disappearing RSS item is a rolling-window exit, not legal withdrawal. Targeted keywords are discovery hints, not exhaustive legal retrieval.
4. Human review queue links source to existing claim/standard IDs; candidate changes and availability issues remain HOLD. No actual legal conclusion, autonomous rewrite, publication, database write or runtime dependency. Expected OJ event (31 December 2026) becomes a due-review item on/after its announced date, never proof of publication. RC-003B.1 still requires authentic OJ intake.

## Execution

Existing research custody CI runs offline unit tests. Separate [monitor workflow](../../../.github/workflows/regulatory-monitor.yml) is read-only and runs only on repository main: push affecting this component, manual dispatch, or daily at 06:17 UTC (GitHub scheduling may be delayed or disabled on inactive public repositories). No live network on pull requests. A job uploads state.json and report.json as an Actions artifact, retention 30 days. It selects the previous successful main run of this workflow and retrieves its exact named artifact; origin, run ID, profile digest and observation times are checked. If prior state retrieval fails or the config has changed, fail rather than silently overwrite the baseline. First run without prior successful runs is explicitly initialization. GitHub artifacts are temporary research observations, not the canonical legal record or an indefinite ledger. Repeated total outage fails the workflow after retaining the report; partial access is clearly reported. Review durable findings via a separate PR. No issue, email, CMS publish, automatic commit or human review is fabricated.

## Tests

`python3 -m unittest discover -s research/monitoring/RC-004A -p 'test_*.py' -v`

Tests are synthetic, use a supplied fetch function, and do not establish live access, official source completeness, cryptographic authenticity of publisher material, legal accuracy or product conformity. The first live workflow is a separate acceptance. Runtime execution and existing legal/standards baselines remain unchanged. No external deployment or database changes.
