---
name: experiment-reporting
description: Organize completed experiment results into concise, user-facing static HTML reports. Use when preparing an experiment handoff, reporting newly completed runs, reorganizing existing artifacts, visualizing comparisons, or consolidating reports across projects. Includes shared CSS, an HTML template, and a dependency-free link checker.
---

# Experiment Reporting

Turn experiment outputs into a clear, inspectable handoff, whether or not a report already exists. Prioritize convenient desktop reading and comparison for the user, and simple page organization for the agent. Organize around the experimental question, not execution order. Work directly unless the user requests delegation; reporting does not require rerunning experiments.

## 1. Establish the result set

Read project rules, the experiment plan, actual inputs, requests, and result records. Consult existing reports where available. Resolve conflicting conclusions or input versions against the relevant original conversation; archive the source of substantive corrections.

Identify the question, main comparisons, and findings before laying out the page. Count primary results, reused results, repeat controls, smoke tests, and retries separately.

## 2. Keep one copy of each artifact

Add the report to the experiment directory, or link from a separate report directory to the originals. **Do not duplicate images, videos, responses, or request records for presentation.** Cross-project inputs stay with their owner. Thumbnails, contact sheets, and annotated frames are useful derivatives, not replacements for originals.

Use one entry page per experiment and a linked overview for multiple experiments. Adapt this layout to existing structure; create only what is needed:

```text
<experiment>/
  index.html       User-facing entry
  README.md        Purpose, design, usage, navigation
  results.json     Conditions, measurements, artifact paths
  inputs/          Actual inputs, provenance, roles
  runs/            Original outputs, responses, requests, parameters
  review/          Contact sheets, keyframes, annotations
  assets/          CSS, page scripts, thumbnails
  tools/           Current builders and checks
  archive/         Logs, superseded scripts, attempts, operational notes
```

Move files rather than copying when reorganizing. Update references and preserve paths used by services or other experiments, using compatibility symlinks if necessary. Record bulk moves once. Preserve evidence supporting the conclusions; archive intermediate work. Remove locks only after confirming they are unused, and avoid extension-based cleanup of runtime directories or dependencies. Follow project rules for local data and version control.

## 3. Write findings, not an execution diary

Page order: **conclusion → purpose and design → key comparisons → full results → source links**. Write prose and UI labels in the user's language; preserve original inputs and responses verbatim.

- Answer the question in the opening sentence. Show meaningful counts or measurements, not a fixed quota of metric cards.
- Support findings with specific observations: metric changes, event frames, missed actions, or detected details. Distinguish quality, timing, and speed.
- State decision-relevant conditions once: input roles and versions, prompt differences, seeds, steps, precision, hardware, resolution, cold/warm state, and timing boundaries.
- Separate measurements from estimates. Mark missing data, truncated responses, output defects, and important untested conditions plainly.
- Archive resolved OOMs, interrupted downloads, restarts, and retries. Mention them in the report only when they affect the usable configuration or reported time.
- Derive numbers from the original records and keep summaries consistent across HTML and Markdown.

Replace defensive commentary with facts:

| Avoid | Prefer |
| --- | --- |
| These are only two cases and cannot prove overall capability… | Two cases, seed 42 each. |
| This is only a health check, not proof of capability… | Loading and health checks passed; capability comparison follows. |
| These timings cannot be treated as algorithmic speedups… | Two GPUs, 40 steps, includes startup; one GPU, 4 steps, request time. |
| Visual appeal was not mistaken for successful occlusion… | Frames 207–211: hidden in 5/5 frames; visible early in 2/5. |

## 4. Build the page

Resolve bundled paths relative to this skill directory. Copy `assets/report-template.html` to the experiment's `index.html` and `assets/report.css` to its `assets/report.css`, or apply the CSS to an existing page while preserving useful interactions.

- Replace `{{…}}` placeholders, remove unused sections, and set the page language. Use static HTML and add filters only when useful; do not build a reporting framework.
- Use relative links and support direct `file://` reading. Embed data at build time rather than fetching local JSON. Avoid CDNs, remote fonts, online services, browser storage, and `<base>`.
- Escape text, attributes, and embedded JSON appropriately; never interpret raw model responses as HTML.
- Keep active builders in `tools/`, with paths resolved from the script or an explicit experiment root. Archive obsolete builders so they cannot overwrite the current report.

### Presentation

Target desktop browsers only; mobile preview, mobile layouts, and mobile testing are out of scope. Use the bundled light style: white cards, pale gray background, dark text, blue links, system fonts. Adapt spacing, widths, and columns to make results easy to read and compare on desktop. Prefer simple layouts and reuse the shared CSS; do not add responsive breakpoints or other complexity for mobile compatibility. Do not add theme switching or extra testing matrices.

Use `.wrap`, `.lead`, `.stats`, `.grid.two` / `.grid.three`, `.panel`, `.video-card`, `.table-wrap`, `.prose`, and `details` as needed. Provide semantic headings, labeled controls, visible keyboard focus, and local scrolling for wide tables.

Compare matching cases side by side and label input roles. Collapse long inputs, parameters, and responses without dropping content. Keep images proportional, lazy-load them, and link to originals. Use video `controls preload="none"`; add posters as useful. Preserve or add playback, slow motion, seeking, frame stepping, and filtering only as the experiment needs. Derive frame/time conversions from actual metadata.

## 5. Check and deliver

Run the bundled Python 3 standard-library checker:

```bash
python3 <skill-dir>/scripts/check_report.py <experiment>/index.html
```

It follows local HTML links and checks declared resources, anchors, and duplicate IDs. Separately verify counts, conditions, table values, conclusions, and removal of placeholders against the original records; use existing checksums where available.

For interactive pages, use available browser tooling to check one desktop path: loading, key controls, console errors, and resource failures. No particular tool or skill is required; do not install or copy a browser framework for this task. If browser access is unavailable, complete static checks and briefly identify untested interactions in the handoff.

Keep verification artifacts in `archive/`. Deliver the entry link and important findings, not a validation transcript.
