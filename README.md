# Experiment Reporting

An Agent Skill for organizing completed experiments into user-facing HTML reports: one copy of each artifact, a shared light desktop style, and lightweight verification. Reports use the user's language. The goal is convenient result browsing and comparison for users, with simple page organization for agents. Only desktop browsers are in scope; mobile preview, adaptation, and testing are not required.

## Contents

- `SKILL.md` — agent workflow and editorial rules.
- `assets/report-template.html` — starting page; copy to the experiment as `index.html`.
- `assets/report.css` — standalone shared stylesheet.
- `scripts/check_report.py` — Python 3 standard-library checker for local HTML links, anchors, duplicate IDs, and declared resources.

## Use

Load `SKILL.md` through an Agent Skills-compatible tool. Where skill commands are supported:

```text
/skill:experiment-reporting Prepare a report for <experiment-directory>
```

Check a generated report:

```bash
python3 scripts/check_report.py /path/to/experiment/index.html
```

The checker does not execute JavaScript, fetch external URLs, or inspect CSS resource references. Use existing browser tooling for interactive checks; no specific browser skill is required.

## Maintenance

This directory is an independent Git repository. Keep instructions, template, and style consistent; check only the behavior affected by a change. Store test outputs outside the skill.
