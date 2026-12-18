---
version: 1
slug: "frontend-src"
primary_target: "frontend/src"
related_targets: []
---

# Linea app (all screens)

Scope: the whole SPA in frontend/src (home, project view with graph, node card and chat, onboarding, settings).
Mode: Operate. Users, purpose and constraints: PRODUCT.md and docs/wiki/11-user-interface.md.
Chosen: Transit Line Diagram (Impeccable's pick, chosen by the user). Memorable moment: the plan drawn as a transit
line, with a yellow "you are here" marker on the next stop. Undecided: none.

## Direction contract

THESIS: A goal is a line you ride: activities are stations, composites are interchanges, and the next stop is always marked. It refuses the grey kanban board with an indigo accent.

OWN-WORLD: Signage white ground (night-network blue-black in dark), ink near-black, one saturated line colour per level (line red for the top level, line blue inside composites), signal yellow only for "you are here", transit green for completed stations. Overpass (road-signage grotesk) for all text, tabular figures. Flat colour, no shadows or gradients; round station markers.

STORY: Open a project, see the goal as a line, find the yellow marker, do that step, tick it: the station fills green and the marker moves on.

FIRST VIEWPORT: Top bar: Linea roundel and wordmark, editable title, progress (fraction, percent, mini line), unsaved, Discard, Save. Breadcrumb as line › interchange. Canvas: main chain as a thick line through station cards on the centre row, branches thinner above and below. Chat column right.

FORM: Transit line diagram, position 1 on my list (pick); seed:2a23f87efec3d5ca.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
