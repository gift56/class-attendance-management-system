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

### Roster Import Preview

File: `attendance/templates/attendance/enrollment_import.html`
Last updated: 2026-12-07

| Property | Pattern |
| --- | --- |
| Panel background | `--surface` |
| Border | `1px solid var(--line)` |
| Border radius | `--radius` for the preview panel; `6px` for status labels |
| Primary text | `--ink` |
| Secondary text | `--muted` |
| Status colors | `--accent-soft`/`--accent-dark`, `--warning-bg`/`--warning`, muted neutral for excluded rows |
| Spacing | 8px rhythm; form and table use existing panel/table patterns |
| Interactive focus | Existing shared form-control focus treatment |
| Shadow | `--shadow` through the shared panel style |

**Pattern notes:** Keep the preview editable and clearly distinguish ready, existing, excluded, duplicate, conflict, and incomplete rows. The same preview serves global student registration and course enrollment; the heading and back link identify which flow is active. Status meaning must remain visible in text, not color alone. The table may scroll horizontally on narrow screens.

### Bulk Attendance Controls and SVG Icons

File: `attendance/templates/attendance/attendance_mark.html`
Last updated: 2026-12-07

| Property | Pattern |
| --- | --- |
| Background | `--surface` panel |
| Border | `1px solid var(--line)` divider below bulk controls |
| Border radius | Shared `--radius` panel; checkboxes use browser-native shape |
| Text | `--ink` labels, `--accent` text actions, `--accent-dark` hover/focus |
| Spacing | 8px button gap; 18px control separation |
| Interactive focus | Text actions underline and darken on focus; checkbox uses `--accent` |
| Shadow | `--shadow` through the shared panel style |
| Icon usage | Inline SVG `<use>` referencing symbols in `attendance/icons.html`; `currentColor` stroke |

**Pattern notes:** Bulk actions are secondary to the normal attendance form submission and must not submit automatically. Use the SVG sprite for interface icons rather than text arrow glyphs.

### Not Found Page

File: `attendance/templates/attendance/404.html`
Last updated: 2026-12-07

| Property | Pattern |
| --- | --- |
| Background | `--surface` |
| Border | `1px solid var(--line)` |
| Border radius | `--radius` |
| Primary text | `--ink` |
| Secondary text | `--muted` |
| Accent | `--accent` icon treatment and primary action |
| Spacing | 48px panel padding; reduced to 36px on narrow screens |
| Shadow | `--shadow` |

**Pattern notes:** Keep the missing-page message concise and provide a clear return-to-courses action. Django’s technical 404 remains enabled while `DEBUG=True`; the branded page is used when debug mode is disabled.

### Project Attribution Card

File: `attendance/templates/attendance/dashboard.html`
Last updated: 2026-12-07

| Property | Pattern |
| --- | --- |
| Background | `--surface` outer panel with `--canvas` detail cells |
| Border | `1px solid var(--line)` |
| Border radius | `--radius` panel; `8px` detail cells |
| Primary text | `--ink` |
| Secondary text | `--muted` labels |
| Spacing | 12px grid gap; 12px 14px detail-cell padding |
| Shadow | `--shadow` through the shared panel style |

**Pattern notes:** Keep project-author details grouped in a labeled definition list, visible from the lecturer dashboard, and responsive across viewport widths.
