# UI Pattern Registry

## Baseline — Established 2026-12-07

| Property | Pattern |
| --- | --- |
| Page background | `--canvas` (`#f3f7f8`) |
| Panel/card background | `--surface` (`#ffffff`) |
| Border | `1px solid var(--line)` (`#dce5e9`) |
| Border radius | `--radius` (`12px`); controls use `7px`–`8px` |
| Primary text | `--ink` (`#172b3a`) |
| Secondary text | `--muted` (`#647583`) |
| Accent | `--accent` (`#176b63`), dark hover `--accent-dark` |
| Spacing | 8px rhythm; panels use `24px` padding |
| Interactive focus | Accent border with a subtle accent outline |
| Shadow | `--shadow` on cards and panels |

**Pattern notes:** Lecturer pages share the same page shell, headings, panels, tables, and primary/secondary button treatment. Keep statuses and feedback readable with text as well as color. The compact spacing and panel padding may reduce on narrow screens.

File: `attendance/static/attendance/styles.css`
Last updated: 2026-12-07
