---
name: experiment-reporting
description: Turn completed experiment results into concise, high-signal handoffs in Markdown or desktop static HTML. Use when reporting experiment runs, reorganizing existing artifacts, comparing visual outputs, building case atlases, or exporting portable offline HTML reports. Includes a single light desktop stylesheet, lightweight interaction script, adaptable HTML starters, and Python 3 helpers for link checking, Git-style diffs, and deduplicated single-file inline export.
---

# Experiment Reporting

Turn experiment outputs into a clear, inspectable handoff organized around the experimental question, not execution order. Prioritize effortless desktop reading and high signal-to-noise ratio for the user, and simple, repeatable assembly for the agent. Work directly unless the user requests delegation; reporting does not require rerunning experiments.

## 1. Choose the right format

Do not default every result to HTML. Match the format to what the user actually needs to inspect:

- **Markdown** (chat reply or `README.md`): Use when findings are mainly text, metrics, or tables without visual comparison. Do not wrap a simple table in HTML.
- **Static desktop HTML**: Use when side-by-side images, videos, prompt diffs, or batch browsing genuinely help judgment. Pick an adaptable starting pattern from `assets/` rather than forcing everything into one long vertical page:
  - *Comparison* (`assets/report-template.html`): side-by-side media rows, column toggles, in-card attempt switching (show output above input so tab clicks reveal results immediately), or overview matrices.
  - *Atlas* (`assets/templates/atlas.html`): larger case sets (roughly 15+ items) using a compact card grid plus a `<dialog>` detail modal with `Prev / Next` (`← / →`) switching.
  - *Sidebar deck* (`assets/templates/deck.html`): multi-chapter viewing books, stitched comparison boards, or stage-by-stage walkthroughs (discrete page switching via a narrow left sidebar and `← / →` keys; optionally using `.stage` for clean slide/caption pacing without heavy video-editing toolchains).
- Treat these patterns as flexible starting points—adapt, combine, or simplify them as the experiment requires. For broad exploratory runs where the user wants both conclusions and independent visual inspection, consider splitting into a concise **conclusions + evidence** page and a separate **neutral viewing book**.

## 2. Edit for human attention

Write prose and UI labels in the user's language; preserve original prompts and outputs verbatim.

- **Lead with the answer**: State the conclusion in the opening sentence. Include counts or metrics only when they aid decisions.
- **Keep agent artifacts out of human reports**: Frame extractions, contact sheets made for agent inspection, run queues, in-progress counters (`32/32`), raw file paths, job IDs, internal batch codes, and irrelevant hardware counts belong in logs or `archive/`, not on the page. Humans watch videos directly—do not pair an embedded video with redundant frame strips or an extra "original video" link.
- **Explain changes, not diary steps**: For iterative runs, state what changed relative to the previous version, the intent, and the observed effect. Delete confirmed-rejected cases instead of leaving them collapsed. Keep audience boundaries clean—do not mix agent-user meta-critique into a team-facing showcase.
- **Deduplicate shared context**: State shared setup, protocols, and identical prompts once (at top or bottom) rather than repeating boilerplate under every case.
- **State facts, not defensive caveats**: Separate measurements from estimates and mark missing/defective runs plainly, without apologetic disclaimers:

| Avoid | Prefer |
| --- | --- |
| These are only two cases and cannot prove overall capability… | Two cases, seed 42 each. |
| This is only a health check, not proof of capability… | Loading and health checks passed; capability comparison follows. |
| These timings cannot be treated as algorithmic speedups… | Two GPUs, 40 steps, includes startup; one GPU, 4 steps, request time. |
| Visual appeal was not mistaken for successful occlusion… | Frames 207–211: hidden in 5/5 frames; visible early in 2/5. |

## 3. Keep one copy of each artifact

Keep experiment outputs in the experiment's gitignored runtime directory (e.g., `runs/` or `local/`), not in tracked `docs/`. **Do not duplicate images, videos, or records for presentation**—link to originals via relative paths. Cross-project inputs stay with their owner. Adapt this layout to existing structure and create only what is needed:

```text
<experiment>/
  index.html       User-facing entry
  README.md        Purpose, setup, navigation (or standalone report when HTML is unnecessary)
  results.json     Conditions, measurements, artifact paths
  inputs/          Actual inputs and roles
  runs/            Original outputs, requests, parameters
  assets/          report.css, optional report.js, small derivatives
  tools/           Active builders
  archive/         Logs, retries, contact sheets, superseded drafts
```

Move rather than copy when reorganizing, preserve compatibility symlinks where needed, and keep pagination or multi-page hierarchies uniform (do not mix page 1 into the hub while splitting pages 2..N separately).

## 4. Build clean desktop pages

Target desktop browsers only; mobile layouts, responsive breakpoints, mobile testing, and theme switching are out of scope. Reuse the bundled single light stylesheet (`assets/report.css`) and optional zero-dependency script (`assets/report.js`) instead of writing custom themes from scratch.

- **Strict media alignment**: Keep the header above each `.media-slot` to a single concise line so top edges align cleanly across rows. Place timestamps, frame numbers, detailed parameters, and collapsible prompts *below* the media. Keep input references visually comparable in size to outputs, and deduplicate repeated reference images within a case.
- **Inline text and diffs**: Render long prompts, structured scripts, and JSON inside collapsible `<details>` blocks (using `.code-box` or formatted HTML) instead of linking to raw `.txt` / `.json` files that browsers display poorly. For prompt or text comparisons, generate Git-style HTML diffs with `scripts/render_diff.py` rather than hand-crafting diff markup.
- **Restrained video controls**: Trust native `<video controls>` for play/pause and fullscreen. Do not add redundant per-video play, fullscreen, `0s/1s` jump, frame-step, or playback-rate buttons unless the experiment explicitly needs frame-accurate inspection. For side-by-side video rows, use `data-sync-row` (one play button + optional shared scrubber; aligns on start/seek without drift-chasing loops). For large multi-variant sets, stitch comparison boards or paginate (~15 cases/page) to stay responsive.
- **No dead controls**: Populate filter selects and checkboxes strictly from values present in the data (never leave zero-count options).
- **Local portability**: Use relative paths that work under both direct `file://` and local HTTP / VSCode Live Preview. Embed structured data at build time; avoid CDNs, remote fonts, `<base>`, and browser storage. Escape all dynamic text and never render raw model outputs as HTML.

## 5. Check and export

Run the dependency-free Python 3 checker (resolve paths relative to this skill directory):

```bash
python3 <skill-dir>/scripts/check_report.py <experiment>/index.html
```

It validates local links, anchors, duplicate IDs, leftover placeholders, and root-escaping paths, and flags common clutter warnings (raw `.txt`/`.json` links, redundant video links, unpaginated heavy pages). Separately verify numbers and conclusions against original records. For interactive pages, do one quick desktop browser sanity check when tooling is available.

When the user asks for a **portable single-file offline HTML**, use the bundled exporter instead of writing a one-off script—estimate size first with `--dry-run`, then build the SHA-256 deduplicated output:

```bash
python3 <skill-dir>/scripts/inline_report.py <experiment>/index.html --dry-run
python3 <skill-dir>/scripts/inline_report.py <experiment>/index.html -o <out>.inline.html
```

For Git-style text/prompt diffs:

```bash
python3 <skill-dir>/scripts/render_diff.py old.txt new.txt --old-label "Baseline" --new-label "Revised"
```

Keep verification scratch artifacts in `archive/`. Deliver the entry link and key findings concisely, not a validation transcript.
