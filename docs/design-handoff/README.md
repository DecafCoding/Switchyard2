# Switchyard pages: design handoff

## 1. Title and metadata

- Product: Switchyard (the plan docs call it "Robot Hub Network").
- Bundle date: 2026-11-23
- Bundle version: 1
- Designer: Claude, in a design session directed by Decaf.
- Source canvas: https://claude.ai/artifact/JX4yE5usPFtmJcYg8SPny8
- Scope: the three browser pages (Briefing, Status, Configuration). The map is not in this bundle.

## 2. Fidelity and precedence

Fidelity: not stated. See open question 1.

Where a mockup and this README disagree, this README wins.

All item titles, summaries, times, dollar values, weather values, channel names, feed names, and repository names in the mockups are sample text.

## 3. Supersedes

None.

## 4. Base system and deviations

Base system: none. The look was made for this app in the design session.

Deviations: None.

## 5. Artboards

The frame ID is the file name without `.dc.html`. All files are in `mockups/`. Frame sizes are in `mockups/canvas.json`.

| File | Frame ID | Screen | What it shows | States drawn |
|---|---|---|---|---|
| Main.dc.html | Main | Briefing | The full digest page | Video station red, notice shown, 11 AM update done |
| Briefing-AllGreen.dc.html | Briefing-AllGreen | Briefing | The page with no notice | All stations green |
| Briefing-EarlyMorning.dc.html | Briefing-EarlyMorning | Briefing | "Since this morning" with no items | Before the 11 AM update |
| Briefing-SkippedUpdate.dc.html | Briefing-SkippedUpdate | Briefing | "Since this morning" with the skip text | 11 AM update skipped |
| Briefing-Fallback.dc.html | Briefing-Fallback | Briefing | The page that plain code builds | Digest station red, no report text |
| Briefing-Phone.dc.html | Briefing-Phone | Briefing | Main at 390 px wide | Same as Main |
| Status-Blueprint.dc.html | Status-Blueprint | Status | The full status page | 1 configuration error, Video red, 1 feed failed, backup badge, 1 provider at its limit |
| Status-Daylight.dc.html | Status-Daylight | Status | Blueprint theme, light mode | Same as Status-Blueprint |
| Status-Graphite.dc.html | Status-Graphite | Status | Graphite theme, dark mode | Same as Status-Blueprint |
| Status-GraphiteLight.dc.html | Status-GraphiteLight | Status | Graphite theme, light mode | Same as Status-Blueprint |
| Status-Phone.dc.html | Status-Phone | Status | Status-Blueprint at 390 px wide | Same as Status-Blueprint |
| Configuration.dc.html | Configuration | Configuration, Video station | The station form | 2 changes not saved, 2 changed fields |
| Configuration-CheckFailed.dc.html | Configuration-CheckFailed | Configuration, Video station | The failed check | Error panel, 1 field error, error mark in the side menu |
| Configuration-Weather.dc.html | Configuration-Weather | Configuration, Weather station | The station form | No changes |
| Configuration-GitHub.dc.html | Configuration-GitHub | Configuration, GitHub station | The station form | No changes |
| Configuration-News.dc.html | Configuration-News | Configuration, News room | The station form | No changes |
| Configuration-Digest.dc.html | Configuration-Digest | Configuration, Digest station | The station form | No changes |
| Configuration-Providers.dc.html | Configuration-Providers | Configuration, Model providers | Provider table and price table | No changes, 1 key missing |
| Configuration-Transcripts.dc.html | Configuration-Transcripts | Configuration, Transcripts | The Apify form | No changes |
| Configuration-Phone.dc.html | Configuration-Phone | Configuration, Video station | Configuration at 390 px wide | Same as Configuration |

Total: 20 frames, 3 screens.

## 6. Tokens

The authoritative token file is `tokens.json`. It has two themes, and each theme has a dark and a light mode.

| Theme | Mode | Name on the canvas |
|---|---|---|
| blueprint | dark | Blueprint |
| blueprint | light | Daylight |
| graphite | dark | Graphite |
| graphite | light | Graphite Light |

Usage rules:

- `bg.page` is the page ground. It is also the fill of an input that is inside a table.
- `bg.bar` is the top bar. `bg.panel` is the fill of cards, tables, lists, and inputs that are not in a table.
- `border.default` divides rows and outlines panels. `border.strong` outlines inputs and buttons, and it is the rule below a section heading.
- `text.default` is body text and headings. `text.secondary` is summary text. `text.muted` is labels, captions, and metadata.
- `link.default` and `link.hover` are for links. `accent` is for the logo mark, the current page underline, the primary button fill, the small uppercase label on the Briefing page, and the fill of a dollar bar.
- `status.green`, `status.amber`, and `status.red` fill status marks. A status mark always has a text label next to it.
- `status.amber` is also the color of "changed" and "at the limit" text and borders.
- `status.redText` is error text on `bg.page` and `bg.panel`. `status.redTextStrong` is error text and links on `status.redBg`.
- `status.redBg` with a `status.red` border is a page-level error panel. `status.redBg` with a `status.redBorder` border is the error box inside a station row.

Roles with missing values:

Four roles are drawn only in Blueprint. They have no value in the other three modes. In `tokens.json` a missing value is `null`. Do not derive a value. See section 13, item 3, and open question 6.

| Role | What it colors | Blueprint | Daylight | Graphite | Graphite Light |
|---|---|---|---|---|---|
| `bg.selected` | The current entry in the Configuration side menu, and the selected provider row | #1A2647 | missing | missing | missing |
| `text.onAccent` | The text on a filled button: "Check and save", and a chosen Keep or Pass | #06142E | missing | missing | missing |
| `text.disabled` | A disabled button, such as "next day" on the current day | #7482A8 | missing | missing | missing |
| `link.quiet` | The title links in the "Filtered out" list | #BCC6E0 | missing | missing | missing |

## 7. Typography and icons

Fonts:

| Family | Weights used | Fallback |
|---|---|---|
| Space Grotesk | 500, 600 | system-ui, sans-serif |
| Inter | 400, 500, 600 | system-ui, sans-serif |
| JetBrains Mono | 400 | ui-monospace, monospace |

Roles:

| Role | Font, size / weight | Usage |
|---|---|---|
| Wordmark | Space Grotesk 20 / 600, letter spacing 0.02em | "Switchyard" in the top bar |
| Report date | Space Grotesk 40 / 600, line height 1.1 | The h1 of the Briefing page |
| Page title | Space Grotesk 36 / 600, line height 1.1 | The h1 of Status and Configuration |
| Weather value | Space Grotesk 56 / 500, line height 1 | The temperature |
| Section heading | Space Grotesk 24 / 600 | Station sections, "Stations", "Dollars this month" |
| Card heading | Space Grotesk 22 / 600 | "Since this morning" |
| Minor heading | Space Grotesk 18 / 600 and 16 / 600 | "Filtered out", "Weather" |
| Report text | Inter 18 / 400, line height 1.55 | The morning report paragraph |
| Item title | Inter 17 / 600 | Item links, station names on Status |
| Sub heading | Inter 16 / 600 | h3 in forms, error panel headings, "Since this morning" item titles |
| Body | Inter 15 / 400, line height 1.5 | Default text |
| Value | JetBrains Mono 14 / 400 | Times, counts, model IDs, dollar values |
| Caption | Inter 13 / 400 | Metadata, field labels, help text |
| Small | Inter 12 / 400 | Definition labels, badges, field notes |
| Code label | JetBrains Mono 12 / 400 | Section keys such as `[stations.video]`, time stamps |
| Uppercase label | JetBrains Mono 12 / 400, letter spacing 0.12em, uppercase | "Morning report · built 7:00 AM", side menu group names |

Icons: no icon library. The mockups have three inline SVG icons with a 2 px stroke and round caps.

- Logo mark, 26 px, in `accent`. It is two rails with one switch line and two nodes.
- Chevron left, 16 px. The "previous day" button.
- Chevron right, 16 px. The "next day" button.

Reserved icons: None.

## 8. Shell

The three pages share one shell. Each page is fluid and scrolls. The desktop frames are 1360 px wide. The phone frames are 390 px wide.

- Page ground: `bg.page`, minimum height of the full window.
- Top bar: fill `bg.bar`, bottom border 1 px `border.default`, padding 12 px top and bottom and 32 px left and right. Its content wraps on a narrow window.
- Top bar content, left to right: logo mark and wordmark with a 10 px gap, then the page links, with a 32 px gap between the groups.
- Page links: Briefing, Status, Configuration. Each link is 44 px high with 14 px left and right padding, and the gap between links is 4 px. The current page has `text.default` at weight 600 and a 2 px bottom border in `accent`. The other links have `text.muted`.
- Content column: maximum width 1120 px, centered, padding 32 px top, 24 px left and right, 64 px bottom.
- No footer bar, no side rail, and no status bar.

## 9. Per-screen specs

### Briefing (frames Main, Briefing-AllGreen, Briefing-EarlyMorning, Briefing-SkippedUpdate, Briefing-Fallback, Briefing-Phone)

The content column is a vertical stack with a 36 px gap. The parts are in this order.

1. Date control, at the right end of the top bar. It has a "previous day" button (44 x 44 px), a date input (44 px high, JetBrains Mono 14), and a "next day" button (44 x 44 px), with 8 px gaps. Buttons and input have fill `bg.panel`, border 1 px `border.strong`, radius 6 px. On the current day the "next day" button is disabled: text `text.disabled`, border `border.default`.
2. Notice, only when a station is red. Fill `status.redBg`, border 1 px `status.red`, radius 8 px, padding 14 px by 18 px. It holds a 12 px round `status.red` dot, one sentence with the station name in bold, and the link "Open the status page" in `status.redTextStrong` at weight 600.
3. Top row. Two parts with a 24 px gap that wrap on a narrow window.
   - Morning report, the wide part (minimum 560 px). A vertical stack with a 16 px gap: the uppercase label in `accent`, the report date, the report paragraph (maximum 62 characters wide), the top items list, and a count line in Caption `text.muted`.
   - Top items list: one row for each item, 12 px padding top and bottom, 1 px `border.default` between rows. Each row has the station name (Code label, `text.muted`, 64 px wide) and the item link at weight 500.
   - Weather card, the narrow part (minimum 260 px). Fill `bg.panel`, border 1 px `border.default`, radius 8 px, padding 20 px, 12 px gap. It holds the heading and the location, the temperature with the condition, a row of three values (High, Low, Rain) above a 1 px rule, and a pull time line.
4. "Since this morning" card. Fill `bg.panel`, border 1 px `border.default`, radius 8 px, padding 20 px by 24 px. The header has the heading at the left and a time stamp at the right. Each item has 14 px padding and a 1 px top rule, and it holds a title link (16 / 600), a metadata line (Caption, `text.muted`), and a summary (`text.secondary`, maximum 78 characters wide).
5. One section for each station: GitHub, News room, Video.
   - Section header: heading, a status mark with its label (Caption), an optional badge, and a count with the last run time at the right (Code label). The header has 12 px bottom padding and a 1 px `border.strong` rule.
   - Item row: a grid with a 36 px rank column and a content column, 12 px column gap, 18 px padding top and bottom, 1 px `border.default` rule below. The rank is two digits in JetBrains Mono 14 `text.muted`. The content is a title link (Item title), a metadata line (Caption, `text.muted`), and a summary (`text.secondary`, maximum 78 characters wide).
   - Badge: Small text, padding 2 px by 8 px, radius 999 px, 1 px border. "Pre-release", "Backup model did the last run", and "From title and description" use `status.amber` for text and border. "From transcript" uses `border.strong` and `text.secondary`.
   - Video item, in addition: a control row with a 12 px gap that wraps. It has the Keep and Pass buttons, a "Reason (optional)" text input (minimum 240 px), and a "Channel rating" select (200 px) with the options Exclude, Medium, High.
   - Keep and Pass buttons: 44 px high, 18 px left and right padding, radius 6 px, weight 600. Not chosen: no fill, border 1 px `border.strong`, text `text.default`. Chosen: fill `accent`, border `accent`, text `text.onAccent`.
6. "Filtered out" list. Heading (Minor heading 18) with a caption. Each row is 44 px high with a 1 px `border.default` rule, the station name (Code label, 64 px wide), and the title link in `link.quiet`.
7. Footer line in Caption `text.muted`.

States drawn:

- Main: notice for the Video station. The Video section header has a `status.red` square mark and the label "Red · 4 videos wait" in `status.redText`.
- Briefing-AllGreen: no notice. The Video section header has the green mark.
- Briefing-EarlyMorning: the card has the stamp "First update 11:00 AM" and one paragraph in `text.muted`: "No new items yet. Items that arrive after 7:00 AM show here at 11:00 AM."
- Briefing-SkippedUpdate: the card has the stamp "11:00 AM update skipped · next update 3:00 PM" and one paragraph that gives the reason.
- Briefing-Fallback: the notice names the digest station. The uppercase label reads "Morning list · built 7:00 AM by plain code" in `status.amber`. There is no report paragraph from a robot and no top items list. The station sections do not change.
- Briefing-Phone: the top bar wraps to three rows. The top row, the control row of each video, and all header rows stack.

### Status (frames Status-Blueprint, Status-Daylight, Status-Graphite, Status-GraphiteLight, Status-Phone)

The content column is a vertical stack with a 36 px gap.

1. Title row. Page title with one caption line at the left. At the right, a legend with the count of green, amber, and red stations and the time the state was written (Code label). Legend marks are 10 px: green is a circle, amber is a square turned 45 degrees, red is a square with a 2 px radius.
2. Configuration error panel, only when the configuration has an error. Fill `status.redBg`, border 1 px `status.red`, radius 8 px, padding 16 px by 20 px. It has a heading with the error count (16 / 600), the link "Open the configuration page", and one line for each error in JetBrains Mono 13: the file and line in `status.redTextStrong`, then the message.
3. "Stations" section. Section heading with a 1 px `border.strong` rule. One row for each of the five stations, with 18 px padding top and bottom and a 1 px `border.default` rule below.
   - Row, left part (minimum 200 px): the station name (Item title), a status mark with the status and the work state (Caption), and an optional backup badge.
   - Row, right part (minimum 480 px): five values in a grid with columns of at least 130 px and gaps of 8 px by 16 px. Each value has a Small label in `text.muted` and a Value. The five values are Last run, Next run, Waiting items, Sources, and Model. The Digest row uses Last build, Next build, and New items for the update.
   - A failed value uses `status.redText`.
   - Detail box, when a source or a model failed: padding 10 px by 14 px, radius 6 px, JetBrains Mono 13, 4 px gap between lines. A box for a station that is not red has fill `bg.panel` and border `border.default`. The box of a red station has fill `status.redBg` and border `status.redBorder`.
   - Waiting list, on a red station: a Small label, then one row for each waiting item. Each row is 44 px high with a 1 px rule, the title link, and the source with the time (Caption, `text.muted`).
4. "Dollars this month" section. Section heading with a caption.
   - Table in a box that scrolls sideways on a narrow window: fill `bg.panel`, border 1 px `border.default`, radius 8 px, minimum table width 720 px. Columns: Service, Used, Of the limit (34 percent of the width), Robot, Price date. Header cells are Small `text.muted` with padding 12 px by 16 px. Body cells have padding 14 px by 16 px and a 1 px rule.
   - Dollar bar: 8 px high, radius 4 px, track `border.default`, fill `accent`, with the limit after it in `text.muted`.
   - A service at its limit: the used value and the full bar are `status.amber`. A Small line in `status.amber` below the bar says which model does the work and until which date.
   - Quota row below the table: fill `bg.panel`, border, radius 8 px, padding 14 px by 16 px. It has a label at weight 600, the used units, a bar, the total, and a caption.

States drawn: one state, in four theme modes and at phone width. See section 13 for the states that are not drawn.

### Configuration (frames Configuration, Configuration-CheckFailed, Configuration-Weather, Configuration-GitHub, Configuration-News, Configuration-Digest, Configuration-Providers, Configuration-Transcripts, Configuration-Phone)

The content column is a vertical stack with a 28 px gap.

1. Title row. Page title with one caption line at the left. At the right, with a 12 px gap: the save state, the "Discard" button, and the "Check and save" button.
   - Save state, three forms: "No changes" in Caption `text.muted`. "2 changes not saved" in `status.amber` with a 10 px round dot. "Check failed. Nothing was saved." in `status.redText` with a 10 px `status.red` square.
   - "Discard": 44 px high, 18 px padding, no fill, border 1 px `border.strong`, radius 6 px, weight 600.
   - "Check and save": the same size, fill and border `accent`, text `text.onAccent`.
2. Body row. A side menu and a content area with a 32 px gap. On a narrow window the menu is above the content.
   - Side menu, minimum 200 px wide. Two groups with an uppercase label each: "Stations" (Weather, GitHub, News room, Video, Digest) and "Services" (Model providers, Transcripts). Each entry is 44 px high with 12 px left and right padding, radius 6 px, and a 2 px gap between entries. The current entry has fill `bg.selected`, `text.default`, and weight 600. The other entries have `text.secondary`.
   - Menu marks at the right end of an entry: an 8 px round `status.amber` dot for changes that are not saved, and an 8 px `status.red` square (radius 2 px) for an error.
   - Each menu entry opens a page that shows only its own section.
3. Section, in the content area (minimum 560 px wide). A vertical stack with a 20 px gap.
   - Section header: Section heading and the TOML key in Code label `text.muted`, with a 1 px `border.strong` rule and 12 px bottom padding.
   - Field grid: columns of at least 240 px, gaps of 16 px by 20 px. A field is a Caption label in `text.muted`, 4 px above an input.
   - Input and select: 44 px high, 12 px left and right padding, fill `bg.panel`, border 1 px `border.strong`, radius 6 px. A text area has 10 px by 12 px padding and 3 rows.
   - Changed field: border `status.amber` and a Small line in `status.amber` with the saved value.
   - Field with an error: border `status.red` and a Small line in `status.redText` with the message.
   - List (channels, repositories, feeds): a heading (16 / 600) with a count at the right (Code label). The list box has fill `bg.panel`, border 1 px `border.default`, and radius 8 px. Each row has padding 6 px 8 px 6 px 16 px, a name at weight 500, an ID or address in JetBrains Mono 13 `text.muted`, and a "Remove" text button (44 px high, `status.redText`). Below the list are one input and an "Add" button in the style of "Discard".
   - Note: one paragraph in Caption `text.muted`, maximum 70 characters wide.

Sections:

- Video station `[stations.video]`: Schedule, Provider, Model, Backup provider, Interest note, Channels list.
- Weather station `[stations.weather]`: Schedule, Latitude, Longitude, and a note. No model fields.
- GitHub station `[stations.github]`: Schedule, Provider, Model, Backup provider, Interest note, Repositories list, and a note about the token.
- News room `[stations.news]`: Schedule, Provider, Model, Backup provider, Interest note, Feeds list, and a note.
- Digest station `[stations.digest]`: Provider, Model, Backup provider. A read-only box shows the build times, the update skip rule, and the days that digests stay. The box has fill `bg.panel`, border, radius 8 px, and padding 14 px by 16 px.
- Model providers `[providers]`: a note, then a table in a box that scrolls sideways (minimum table width 620 px). Columns: Provider, Key, Limit for each month, Models. The Key cell shows "Found" with a green dot, "Not in .env" with a red square, or "No key". The limit is a number input, 96 px wide, with a "$" before it. The selected provider row has fill `bg.selected`. Below is the price table for the selected provider with the columns Model ID, Input price, Output price, and Price date, then an "Add model" button.
- Transcripts `[apify]`: Apify actor, Limit for each month, and a note.

States drawn:

- Configuration: two changed fields (Backup provider and Interest note) and the amber mark on the Video menu entry.
- Configuration-CheckFailed: an error panel above the body row. The panel has fill `status.redBg`, border 1 px `status.red`, radius 8 px, and padding 16 px by 20 px. It has a heading (16 / 600) and one line for each error in JetBrains Mono 13. Each line has a link in `status.redTextStrong` with the TOML key and the line number, then the message. The Schedule field shows the error form. The "Model providers" menu entry has the red mark.
- Configuration-Phone: the menu stacks above the section, and the field grid has one column.

## 10. Interaction contracts

The mockups are static. These rules are the ones that the session agreed or that the plan states.

1. The Briefing page accepts video ratings and channel ratings. No other page in the plan accepts input. (mvp-plan section 5.)
2. The Status page takes no input. (mvp-plan section 5.)
3. A change on the Configuration page is not saved until the user selects "Check and save". The app checks all values before it writes the file.
4. When the check fails, the app saves nothing.
5. Each entry in the Configuration side menu shows only its own section.
6. No page shows a provider key or the GitHub token. (mvp-plan section 8.)

Timings, keyboard map, and drag and drop: None stated.

## 11. Decisions

1. The app has a Configuration page in the browser. This changes mvp-plan section 3, "Deferred: Settings page in the browser", and mvp-plan section 5, "Configuration file: the user edits it by hand".
2. The Configuration page shows one section for each side menu entry. Model providers and Transcripts have their own pages. This adds to mvp-plan section 5.
3. The pages have two themes, Blueprint and Graphite. Each theme has a dark and a light mode. This adds to mvp-plan section 5. The plan states no page colors.
4. The top bar has three page links: Briefing, Status, Configuration. This adds to mvp-plan section 5.

## 12. Details the plan does not state

Confirm or remove each item.

1. The digest page has the name "Briefing" in the top bar. The plan calls it the "digest page".
2. The Status page has a "Robot" column that shows if each robot is free or at work.
3. The Status page has an "Apify transcripts" row and a "YouTube API quota today" row. architecture.html gives both limits. The plan does not put them on this page.
4. The Status page shows the time that the state was written and a count of green, amber, and red stations.
5. The Status page shows a failed source and a failed main model in a detail box on a station that is green.
6. Status marks have three shapes: a circle for green, a turned square for amber, and a square for red.
7. The Briefing page opens past digests with a date input and "previous day" and "next day" buttons. The plan says only "opened by date".
8. Each station section on the Briefing page shows the station status and the last run time. A section shows the backup badge when the backup model did the last run.
9. A GitHub item shows a "Pre-release" badge. A video item shows its length in minutes. The data model in the plan holds neither value.
10. In the fallback digest, the station sections keep their summaries and their order. The plan says only "a grouped list".
11. The skipped-update state shows a text that gives the reason. The plan states the rule and no text.
12. The Configuration page shows changed fields with the saved value, a count of changes, and a "Discard" button.
13. The Configuration page shows a name next to each channel ID. `config.toml` holds only the ID.
14. The Configuration page accepts a channel link in place of a channel ID.
15. The lists show a count against the size limit, for example "2 of 100".
16. The Model providers page shows if each key is in `.env`.
17. The Digest section shows the build times, the skip rule, and the 90 days as read-only values.
18. The error panel on the Configuration page links each error to its field or page.
19. A page that edits `config.toml` can remove the comments in the file. architecture.html section 9 says that TOML was chosen for sections and comments.

## 13. Not mocked up

1. The map. `docs/robot-hub-network.html` holds its design. (Corrected on 2026-11-23. The file moved from the repo root into `docs/`.)
2. The Briefing page and the Configuration page in Daylight, Graphite, and Graphite Light. Only the Status page is drawn in those three modes.
3. Token values for `bg.selected`, `text.onAccent`, `text.disabled`, and `link.quiet` in Daylight, Graphite, and Graphite Light.
4. A control that changes the theme or the mode.
5. A past digest (the Briefing page for an earlier date) and the state after the 90 days.
6. The Briefing page with no items in a station section, and with a station that is amber.
7. The Status page with no configuration error, with all stations green, and with an amber station. An amber mark is drawn only in the legend.
8. The Status page when the local model server is unavailable.
9. Model providers and Transcripts with changes or errors. The Anthropic limit error is named in the error panel and is not drawn on the Model providers page.
10. Price tables for OpenAI, OpenRouter, and DeepSeek. Only the Anthropic table is drawn.
11. The state after a good save.
12. Hover, focus, and pressed states for all controls.
13. Loading states.
14. The state pages at phone width. Only the three base pages are drawn at 390 px.

## 14. Open questions

1. What is the fidelity of this bundle: final, almost final, or exploratory? Decaf decides.
2. Which theme and mode is the default, and where does the user change them? Decaf decides.
3. Does the app bundle the three fonts, or does it load them from Google Fonts? architecture.html stores the map library in the project so the map page needs no network. Decaf decides.
4. Does the Configuration page keep the comments in `config.toml` when it saves? The architecture interview decides.
5. Does the Configuration page move into the MVP, or does it stay deferred with this design on file? Decaf decides, and `dev-ui-update` records it.
6. Which values do the four blueprint-dark-only roles get in the other three modes? The designer decides.

## 15. Accessibility

- Contrast, measured from the token values. All text roles are at 4.5 to 1 or more on `bg.page` and `bg.panel` in all four modes. The lowest text pair is `status.amber` in the light modes, at 4.9 to 1 on `bg.page`.
- `text.muted` is 9.2 to 1 in Blueprint, 5.9 to 1 in Daylight, 8.2 to 1 in Graphite, and 5.9 to 1 in Graphite Light, on `bg.page`.
- `status.green` in the light modes is 3.8 to 1 on `bg.page`. It is used only as the fill of a mark, and the label next to it is in a text color.
- `text.disabled` is 4.5 to 1 on `bg.panel` in Blueprint.
- A status is never shown by color alone. Each mark has a text label, and the three marks have different shapes.
- Minimum hit size: 44 px for all buttons, links in bars and menus, inputs, and list rows.
- Controls are real `button`, `a`, `input`, `select`, and `textarea` elements. Each input has a label. Icon buttons have an `aria-label`.
- Focus style: not drawn. See section 13.
- Reduced motion: the pages have no motion.

## 16. Assets and licensing

- Fonts: Space Grotesk, Inter, and JetBrains Mono. All three are on Google Fonts under the SIL Open Font License 1.1. The mockups load them from Google Fonts. The bundling rule for the app is open question 3.
- Icons: three inline SVG icons that were drawn for these mockups. No icon library.
- Images: None.
- `support.js`: the mockups name this file. It is the runtime of the canvas tool, and it is not in the bundle. Each mockup has a default for its one placeholder, `accent`, so each of the 20 files renders with no runtime. (Corrected on 2026-11-23. The render script `scripts/render_mockups.py` is not in this repository.)

## 17. Consolidation note

This bundle was consolidated into `docs/design-system.html` on 2026-11-23 by `dev-ui-update`.

- `docs/design-system.html` is now the authority for the page design. It wins over this bundle.
- The copies in `reference/` are historical. The files in `docs/` win over them.
- Three user decisions differ from the mockups: the station sections come before "Since this morning", the "Pre-release" badge and its concept are removed, and the channels list shows the name with no ID.
- Open question 5 is closed. The Configuration page is in the MVP.
