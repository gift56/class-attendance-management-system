# UI Pattern Registry

## Baseline — Established 2026-12-07

| Property | Pattern |
| --- | --- |
| Page background | `--canvas` (`#f7f6fc`) |
| Panel/card background | `--surface` (`#ffffff`) |
| Border | `1px solid var(--line)` (`#e7e4f2`) |
| Border radius | `--radius` (`14px`); controls use `8px`–`10px` |
| Primary text | `--ink` (`#242046`) |
| Secondary text | `--muted` (`#77738f`) |
| Accent | `--accent` (`#6048d7`), dark hover `--accent-dark` (`#4932b2`) |
| Spacing | 8px rhythm; panels use `24px` padding |
| Interactive focus | Accent border with a subtle accent outline |
| Shadow | Soft indigo-tinted `--shadow` on cards and panels |
| Typography | Georgia headings and brand; Segoe UI body text |

**Pattern notes:** Pages use the dark indigo sidebar, soft off-white canvas, violet actions, and local system fonts. Keep statuses and feedback readable with text as well as color. Sidebar navigation becomes horizontal on smaller screens.

File: `attendance/static/attendance/styles.css`
Last updated: 2026-12-07

### Sidebar Navigation

File: `attendance/templates/attendance/base.html`
Last updated: 2026-12-07

| Property | Pattern |
| --- | --- |
| Background | `--sidebar` (`#221c3c`) |
| Border | Subtle white divider for the signed-in account area |
| Border radius | `10px` links; `12px` brand mark |
| Text | `--sidebar-ink` labels and `--sidebar-muted` secondary text |
| Accent | `--accent` brand mark; translucent white hover state |
| Spacing | 7px navigation gap; 12px link padding |
| Interactive focus | Visible light-on-dark focused link and sign-out button |
| Icon usage | Inline SVG symbols using the current text color |

**Pattern notes:** Keep primary course and student-registration navigation in the sidebar. At tablet and mobile widths, convert it to a compact horizontal navigation.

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

### Project Credit Footer

File: `attendance/templates/attendance/base.html`
Last updated: 2026-12-07

| Property | Pattern |
| --- | --- |
| Background | Transparent on `--canvas` |
| Border | `1px solid var(--line)` top divider |
| Primary text | `--ink` author name |
| Secondary text | `--muted` academic details |
| Typography | Georgia author name; Segoe UI labels and details |
| Spacing | 22px top padding; 24px between detail groups |

**Pattern notes:** Keep the author's name and academic identifiers together in the shared footer across authenticated and sign-in pages. Let details wrap on narrow screens.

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
