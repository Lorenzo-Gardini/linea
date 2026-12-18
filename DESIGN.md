---
name: Linea
description: A personal goal drawn as a transit line; activities are stations, the next stop is always marked.
colors:
  ground: "light-dark(#f4f5f6, #0d1215)"
  surface: "light-dark(#ffffff, #161e23)"
  surface-2: "light-dark(#eceef0, #1e282e)"
  ink: "light-dark(#14171a, #eef1f3)"
  muted: "light-dark(#545c63, #a3afb7)"
  border: "light-dark(#c9ced2, #34424b)"
  border-strong: "light-dark(#14171a, #c9d2d8)"
  border-input: "light-dark(#7c858c, #6f7f89)"
  shell: "light-dark(#14171a, #070a0c)"
  shell-text: "#ffffff"
  shell-muted: "#b9c1c7"
  shell-hover: "#dfe4e7"
  shell-disabled: "#7d8a93"
  shell-rule: "#3a454d"
  shell-track: "#4a565e"
  shell-change: "#ff9b47"
  line-top: "light-dark(#d81e14, #ff5a4f)"
  line-inner: "light-dark(#0062ad, #4da3ff)"
  here: "#ffcd00"
  here-ink: "#14171a"
  done: "light-dark(#00804a, #3ddc84)"
  done-ink: "light-dark(#ffffff, #07130d)"
  change: "light-dark(#b54708, #ff9b47)"
  danger: "light-dark(#b42318, #ff8a80)"
  focus: "light-dark(#0062ad, #7dbcff)"
  effort-low: "light-dark(#00804a, #3ddc84)"
  effort-medium: "light-dark(#b7791f, #f5b942)"
  effort-high: "light-dark(#d81e14, #ff6b61)"
typography:
  display:
    fontFamily: "Overpass Variable, system-ui, sans-serif"
    fontSize: "2rem"
    fontWeight: 750
    lineHeight: 1.15
    letterSpacing: "-0.01em"
    fontFeature: "tnum"
  headline:
    fontFamily: "Overpass Variable, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "-0.01em"
    fontFeature: "tnum"
  title:
    fontFamily: "Overpass Variable, system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 700
    lineHeight: 1.25
    fontFeature: "tnum"
  body:
    fontFamily: "Overpass Variable, system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "tnum"
  label:
    fontFamily: "Overpass Variable, system-ui, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 650
    lineHeight: 1
    letterSpacing: "0.01em"
    fontFeature: "tnum"
  caption:
    fontFamily: "Overpass Variable, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 700
    letterSpacing: "0.02em"
    fontFeature: "tnum"
rounded:
  sm: "4px"
  md: "8px"
  pill: "999px"
spacing:
  unit: "8px"
  sm: "12px"
  md: "16px"
  lg: "20px"
  xl: "24px"
  xxl: "32px"
components:
  button:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "0 14px"
    height: "36px"
  button-hover:
    backgroundColor: "{colors.surface-2}"
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.surface}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "0 14px"
    height: "36px"
  button-quiet:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
  button-small:
    typography: "{typography.caption}"
    padding: "0 8px"
    height: "28px"
  button-on-shell:
    backgroundColor: "transparent"
    textColor: "{colors.shell-text}"
    rounded: "{rounded.sm}"
  button-primary-on-shell:
    backgroundColor: "{colors.shell-text}"
    textColor: "{colors.shell}"
    rounded: "{rounded.sm}"
  button-primary-on-shell-hover:
    backgroundColor: "{colors.shell-hover}"
  button-on-shell-disabled:
    backgroundColor: "transparent"
    textColor: "{colors.shell-disabled}"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.sm}"
    padding: "8px 10px"
    height: "38px"
  shell:
    backgroundColor: "{colors.shell}"
    textColor: "{colors.shell-text}"
    height: "56px"
    padding: "0 20px"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "20px"
  station-card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.md}"
    padding: "10px 12px 10px 22px"
    width: "228px"
  connection-handle:
    backgroundColor: "{colors.line-top}"
    rounded: "2px"
    width: "7px"
    height: "16px"
  station:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.pill}"
    size: "20px"
  station-here:
    backgroundColor: "{colors.here}"
  station-done:
    backgroundColor: "{colors.done}"
  status-ready:
    backgroundColor: "{colors.here}"
    textColor: "{colors.here-ink}"
    rounded: "{rounded.pill}"
    padding: "1px 8px 1px 6px"
  marker:
    textColor: "{colors.change}"
    typography: "{typography.caption}"
    rounded: "{rounded.pill}"
    padding: "0 6px"
  unsaved-indicator:
    textColor: "{colors.shell-change}"
    typography: "{typography.label}"
  chat-message-user:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "10px 12px"
  chat-message-assistant:
    backgroundColor: "{colors.surface-2}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "10px 12px"
  dialog:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "24px"
---

# Design System: Linea

## Overview

**Creative North Star: "The Line You Ride"**

A goal is a transit line. Activities are stations, composite activities are interchanges, and the next stop is always marked in signal yellow. The whole app is drawn in the grammar of a metro diagram and its station signage: a black signage band across the top, a white (by night, blue-black) ground, thick saturated lines, round station markers, and one grotesk for every word. It is an Operate tool: calm, dense enough to read a whole plan at once, with colour reserved for meaning.

Colour is semantic, never decorative. Each level of the plan owns one line colour (red for the top level, blue inside a composite); yellow means "you are here"; green means a station is done; orange means an unsaved change. Everything else is ink, grey and white. Depth is flat: surfaces are separated by 1.5px rules, tone and the signage band, never by shadows or gradients.

The system works in light and dark from the same tokens (`light-dark()` pairs), and every state carries a shape or a label next to its colour, to WCAG 2.2 AA: every text pair reaches 4.5:1 in both themes, field borders reach 3:1 against panel and ground, and reduced motion stops every animation and view transition.

**Key Characteristics:**

- Signage band shell (near-black, white text) on every screen.
- Progress drawn as a stretch of line with one station per activity.
- Graph edges as thick round-capped lines: main chain 7px, branches 4px.
- One line colour per level; signal yellow only for "you are here".
- Overpass for all text, tabular figures everywhere.
- Flat colour, 1.5px borders, no shadows, no gradients.
- Icons from Lucide at 13 to 16px, stroke 2 to 2.5, always beside a label.

## Colors

Signage white and ink, with a small set of saturated line and signal colours that each mean exactly one thing.

### Primary

- **Line Red** (`line-top`): the top-level line. Graph edges, station rings, connection handles and the progress line on the top level, the first breadcrumb segment and its link back to the top level (the link names that line, so it takes the line's colour rather than link blue), the brand mark's line.
- **Line Blue** (`line-inner`): the line inside a composite (interchange). Same roles as Line Red one level down; also ordinary links, caret, selection tint, native accent colour and the chat's thinking dot.

### Secondary

- **Signal Yellow** (`here`, ink text `here-ink`): "you are here". Fills the ready station, the "Ready" status pill (on station cards and as the ready count on home cards) and the middle station of the brand mark. Always a fill with ink text on it, never yellow text.
- **Transit Green** (`done`, `done-ink` for the check on it): completed stations, filled progress stops, the "Completed" status, the border of a completed composite.

### Tertiary

- **Change Orange** (`change`; `shell-change` on the band): unsaved and pending changes: change markers on station cards, the chat's change summary, "not verifiable yet" warnings, and on the band the unsaved dot and its label in the band's own value.
- **Danger Red** (`danger`): errors, destructive buttons, invalid fields, the ghost (removed) station's marker.
- **Focus Blue** (`focus`): focus rings, the open station's outline, the selected edge, a field's focused border.
- **Effort lights** (`effort-low`, `effort-medium`, `effort-high`): the effort dot, always followed by its word.

### Neutral

- **Signage Ground** (`ground`): page and canvas background.
- **Panel White** (`surface`), **Panel Grey** (`surface-2`): cards, panels, dialogs; hover and assistant-message tone.
- **Ink** (`ink`): text, primary button fill, interchange and ready-station rings.
- **Muted Ink** (`muted`): secondary text, waiting stations, placeholders.
- **Rule Grey** (`border`), **Rule Ink** (`border-strong`): 1.5px dividers and borders; strong for buttons, dialogs, menus, the ready station's card and hovered fields.
- **Input Rule** (`border-input`): the border of inputs, selects and textareas, dark enough for 3:1 against panel and ground (WCAG 1.4.11), where Rule Grey is only a divider.
- **Signage Band** (`shell`, `shell-text`, `shell-muted`): the top bar. Black in both themes, so its tokens are fixed values: white and grey text, `shell-hover` for the Save button's hover, `shell-disabled` for disabled text (5:1), `shell-rule` for disabled borders, `shell-track` for the progress track and title field hover.

### Named Rules

**The One Line Per Level Rule.** A level of the plan has one line colour: red at the top, blue inside a composite. The breadcrumb, edges, stations and progress of that level all take it; nothing else does.

**The You Are Here Rule.** Signal yellow marks the next stop and nothing else. It is a fill under ink, never text, never decoration.

**The Never Colour Alone Rule.** Every status, effort and change carries an icon, dot shape or word beside its colour (Check, MapPin, Hourglass for status; dot plus Low/Medium/High for effort; a labelled marker for changes).

**The Token Only Rule.** Every colour comes from a token in tokens.css, the band's fixed values included; the stylesheet carries no raw hex.

## Typography

**Display Font:** Overpass Variable (with system-ui, sans-serif), self-hosted through fontsource.
**Body Font:** the same.

**Character:** a road-signage grotesk used for everything, with tabular figures on the whole page so fractions, percentages and counts line up like a timetable. Hierarchy comes from weight (400 to 800) more than size.

### Hierarchy

- **Display** (750, 2rem, 1.15): page titles (`h1`), such as "Projects".
- **Headline** (700, 1.125rem, 1.15): section and dialog titles, home card titles, node card heading, the project title on the band (750).
- **Title** (700, 0.9375rem, 1.25): station card titles, chat heading.
- **Body** (400, 0.9375rem, 1.5): running text, inputs, chat messages; goal and onboarding text capped at 60ch.
- **Label** (600 to 650, 0.8125rem): buttons, field labels, status and effort, progress text, breadcrumb.
- **Caption** (700, 0.75rem, 0.02em): change markers and small buttons.
- **Wordmark** (800, 1.25rem, -0.01em): "Linea" in the band only.

### Named Rules

**The Timetable Rule.** Figures are always tabular; progress reads "2/5 · 40 %", with a spaced middle dot as separator.

**The One Typeface Rule.** Overpass is the only face. Emphasis is weight, never a second family or italics.

## Layout

The app is a full-height column: the 56px signage band, then the screen. Home is a page head (32px top, 24px sides) above an auto-fill grid of equal cards (`minmax(17rem, 1fr)`, 16px gap). Narrow screens (settings, onboarding) centre a 42rem column. The project view stacks band, breadcrumb strip and a row of canvas, node card column (`min(24rem, 40vw)`, a side column, not an overlay) and chat column (22rem, collapsible).

Spacing runs on an 8px unit, in steps of 1, 1.5, 2, 2.5, 3 and 4 units; component insides use 4, 6 and 10px for tight label rows. On the canvas the main chain runs along the centre row with branches above and below.

### Named Rules

**The Straight Line Rule.** Stations sit at a fixed 21px from the top of their card, not at 50%: cards differ in height, the line must not bend because of it. Graph handles share the same offset.

## Elevation & Depth

Flat. There are no box shadows and no gradients anywhere. Depth is tone and rule: the black signage band above white panels, panels (`surface`) on the ground, 1.5px borders, and a strong ink border for the element that matters (ready station, buttons, dialogs). Waiting stations recede by mixing their fill toward the ground; the modal backdrop is a flat 55% night tint. Hover on a home card lifts it 2px and inks its border; buttons press down 1px.

### Named Rules

**The Flat Signage Rule.** If an element needs to stand out, give it a stronger border, the ink fill or the band, never a shadow.

## Shapes

Gently rounded rectangles (4px for controls, inputs, menus and alerts; 8px for cards, station cards, dialogs and chat bubbles) against perfectly round stations. Lines have round caps and 2 to 3px radii. The connection handle is a 7 by 16px tab with 2px corners, never a dot. Interchanges are a capsule (20 by 30px, ink ring) rather than a circle. All borders are 1.5px (2px for a changed station card, 4px for station rings). Dashed borders mean "not yet": the new project tile and a removed (ghost) station. Chat bubbles cut one corner to 4px on the speaker's side.

### Named Rules

**The Only Stations Are Round Rule.** On the canvas a circle means a station. Handles, markers and controls take tabs, pills or rectangles, so nothing else reads as a stop.

## Components

### Buttons

One family, signage-plain.

- **Shape:** 4px radius, 1.5px ink border, 36px tall, 14px side padding, label type.
- **Default:** white panel fill, ink text; hover to Panel Grey; press moves down 1px (120ms, ease-out).
- **Primary:** ink fill with white text; hover mixes 15% toward white.
- **Quiet:** no border, no fill until hover.
- **Small:** 28px tall, caption size.
- **Danger:** danger text and a 55% danger border.
- **On the band:** transparent with grey outline and white text, hover a 10% white wash; the band's primary (Save) inverts to a white fill with black text, hover Band Hover. Disabled on the band keeps full opacity and switches to Band Disabled text on a Band Rule border, so it stays legible.
- **Link button:** the breadcrumb's link back to the top level is an underlined Line Red text button, because it names that line.
- **Disabled:** 45% opacity, not-allowed cursor.

### Inputs / Fields

- **Style:** white fill, 1.5px Input Rule border, 4px radius, 38px tall, 8px by 10px padding.
- **Hover:** border turns Rule Ink.
- **Focus:** border turns Focus Blue, ring sits flush.
- **Error:** border turns danger on `:user-invalid`, and the field's error line appears beneath.
- **Labels:** 650 weight label type above the control, muted notes below.

### Cards / Containers

- **Home card:** 8px radius, white panel, 1.5px rule, 20px padding; title, two-line goal, the progress line, then a meta row (ready count pill, time). The whole card is the link; hover lifts 2px.
- **New project tile:** dashed ink border on transparent, centred plus icon and label.
- **Dialogs:** 8px radius, 1.5px ink border, 24px padding, max 30rem.
- **Menus:** anchored popovers, 4px radius, ink border, full-width quiet items.

### Navigation

- **Signage band:** near-black, 56px, 20px sides. Brand at the start (the three-station mark plus the wordmark), actions pushed to the end. In a project it holds back arrow, editable title, Goal and context, the progress line, unsaved marker (an 8px dot plus label in band orange), Discard and Save.
- **Breadcrumb:** a white strip under the band; each level is a 22 by 6px line segment in its level colour followed by its name.

### Station card (signature)

A 228px card hung on the line by its station: a 20px ring in the level colour at the left edge, 21px from the top. Ready: yellow station with ink ring, strong card border. Completed: green station with a check. Waiting: faded card, muted title. Composite: capsule interchange plus its own mini progress line and Open / Details buttons. A changed card gets a 2px orange border and a labelled pill marker; a removed one turns dashed, struck through, with a danger marker. The open station (its card shown in the side column) and a focused one get a 2px Focus Blue outline, 3px out.

The connection handle, where a new dependency is dragged from, is a 7 by 16px filled tab in the level's line colour at the station's height. It is hidden at rest and appears only on hover or while connecting (120ms fade).

### Progress line (signature)

Progress is never a bar: a 4px line with one 14px station per activity (up to 12; beyond that, the line only), filled in the level colour up to the last completed station, completed stops filled green, followed by "done/total · percent". It appears on the band, on home cards and on composite station cards.

### Status and effort

- **Status:** Lucide icon plus word. Ready is a yellow pill with ink text and a MapPin; Completed is green with a Check; Waiting is muted with an Hourglass.
- **Effort:** a 9px traffic-light dot plus Low / Medium / High.

### Chat

A 22rem white column. User messages: ink bubbles, right-aligned; assistant: Panel Grey bubbles, left-aligned; both 8px with the speaker's corner at 4px. The change summary under a message is orange label type. While the assistant works, a 10px Line Blue dot pulses (1.2s) beside a muted status line.

## Do's and Don'ts

### Do:

- **Do** colour each level with its own line: red at the top, blue inside a composite.
- **Do** keep signal yellow for the ready station and the Ready pill, as a fill under ink text.
- **Do** pair every status, effort and change colour with an icon, dot or word.
- **Do** hang stations at 21px from the card top so lines run straight.
- **Do** draw progress as a line with stations and the "2/5 · 40 %" text.
- **Do** separate surfaces with 1.5px rules and tone; use the ink border to mark what matters.
- **Do** take every colour from the `light-dark()` tokens so both themes stay in step, and add a token rather than a raw value, on the band too.
- **Do** border fields with the input rule, never the divider grey.
- **Do** honour reduced motion: all animation, transitions and view transitions drop to zero.

### Don't:

- **Don't** use shadows or gradients; depth is flat tone and rule.
- **Don't** use yellow as text, decoration, a loading signal or a generic highlight.
- **Don't** draw anything round on the canvas except a station.
- **Don't** introduce a second line colour on the same level, or a decorative accent outside the line, signal and state colours.
- **Don't** show a state by colour alone.
- **Don't** add a second typeface or load fonts from a CDN: Overpass is bundled because the app runs locally.
- **Don't** draw progress as a generic thick rounded bar; it is a 4px line, with stations whenever there are 12 activities or fewer.
