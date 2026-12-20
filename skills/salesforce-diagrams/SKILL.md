---
name: salesforce-diagrams
description: Design and draw Salesforce architecture diagrams the way Salesforce Architects recommend — capability maps, system landscapes, solution architectures, roadmaps, interaction/process flows and data models (ERDs) — with a proper header, key, cards, containers and connectors, and export them as editable draw.io, SVG, PNG, JPG, PDF or Mermaid. Use this skill whenever the user wants to diagram, visualise, sketch or map anything in a Salesforce solution (orgs, clouds, integrations, MuleSoft/Data 360/Agentforce architecture, event flows, object models, rollout plans), asks which kind of architecture diagram to draw, wants an existing diagram reviewed or cleaned up, or needs a picture of a Salesforce design for a stakeholder, workshop, solution document or pre-sales deck — even if they don't say "diagram".
---

# Salesforce Diagrams

Salesforce Architects publish a diagramming standard: six diagram types, each built for a
particular reader, drawn with a small kit of standard components (header, key, cards,
containers, connectors, pills). This skill applies that standard. The knowledge of **which
diagram answers which question, at which level of detail** matters more than the drawing
itself — a beautifully rendered diagram of the wrong type, or one that mixes levels, fails
its reader.

## Workflow

1. **Find the reader and the message.** Who will look at this, and what should they
   understand or decide afterwards? An executive choosing products, a delivery lead planning
   work, an integration developer, and a security reviewer each need a different picture.
   If the request doesn't say, infer it from context and state your assumption in one line.
2. **Pick the diagram type** from the table below. If the request spans two types (e.g.
   "show our products and how the integration works"), draw two diagrams that share names
   and grouping rather than one overloaded diagram.
3. **Scope it.** List what must appear to carry the message and leave everything else out.
   Keep one level of detail per diagram: products with products, capabilities with
   capabilities, objects with objects.
4. **Draft the content as cards** — titles, a few attributes, groupings (containers),
   connectors with a stated meaning, and the key entries those choices require.
5. **Render** with `scripts/render.py` (see Output), then **look at the PNG** and fix
   layout problems before handing it over. Run the checklist at the end.

## Choosing the diagram type

| Type | Answers | Typical reader | Shows | Leaves out |
|---|---|---|---|---|
| **Capability map** | What can the business do, why, and which products support it? | Executives, business owners, pre-sales | Business drivers → capabilities → product positioning, in stacked tiers | Integrations, data flows, technical detail |
| **System landscape** | Which systems exist and which ones talk to each other? | Architects, programme leads | Salesforce clouds, external systems, middleware, high-level connections | Protocols, payloads, step order |
| **Solution architecture** | How exactly does this solution work across systems? | Architects, developers, integration specialists | Products/components, integration patterns, what flows on each connection (pills), auth, direction | Business drivers, timelines |
| **Interaction / process flow** | In what order do things happen? | Developers, analysts, testers | Numbered, time-ordered steps between systems or actors; sync vs async; publish/subscribe | Static product mix, capability tiers |
| **Roadmap** | What gets delivered when, in what order, with what dependencies? | Sponsors, PMO, delivery leads | Time columns × swimlanes, items with dates, dependencies and value icons | How the systems integrate |
| **Data model (ERD)** | What objects exist and how are they related? | Admins, developers, data architects | Entities (objects), key attributes, cardinality, optionality, master-detail vs lookup | Processes, UI, integrations |

Variants worth knowing: a **technical capability map** (platform capabilities rather than
business ones), a **Center of Excellence** map, an **org strategy** landscape (single org /
multi-org, business units on top of a shared org), a **role hierarchy** (landscape-like
tree of roles), and the roadmap drill-down chain **capability → component → feature
roadmap**, where each box at one level can get its own diagram at the next.

Read `references/diagram-types.md` for the anatomy, layout and worked structure of each
type before drawing one you haven't drawn in this session.
For ERDs also read `references/data-model-notation.md` — the notation is precise and
easy to get wrong.

## Rules that make a diagram work

- **Header on every diagram**: a title the reader understands at a glance, and a one- or
  two-sentence description of purpose, scope and message. Put the key in the header.
- **Read left to right, top to bottom.** Put the starting point (user, channel, source
  system) on the left or top.
- **Everything is a card.** A system, product, capability or entity is a card; a group of
  them is a container card. Cards nest to show hierarchy.
- **Arrowheads are claims.** Only add one when direction is part of the message, and say in
  the key what direction means (data flows, request starts here, depends on, step follows).
  Use a plain line for "related", and a double-headed arrow only for genuinely two-way flow.
- **Line style carries meaning only if the key says so** (e.g. solid = synchronous/publish,
  dashed = asynchronous/subscribe).
- **Connectors are elbowed and as straight as possible.** Align connected cards on the same
  row or column so lines run straight; move cards rather than accept a tangle.
- **Pills label connections** in solution architectures and flows: what moves (records,
  events, files) or how (REST, Bulk API, CDC). Number steps in flows.
- **Never rely on colour or icons alone.** Every colour and icon used appears in the key with
  a label; text must keep at least 4.5:1 contrast with its background.
- **Don't draw everything.** If an element doesn't support the message, remove it or move it
  to a second diagram. Ten well-chosen cards beat forty.
- **Same names everywhere.** A set of diagrams for one solution uses identical card names,
  groupings and colours so readers can move between views.
- **Distinguish Salesforce from non-Salesforce.** Convention: white cards for Salesforce,
  light grey-blue (`external: true`) for external systems — and put both in the key.

`references/standard-components.md` has the full component kit: card anatomy and variants,
containers, icons, connectors, pills, colours and accessibility.

## Output

Default deliverable: an **editable `.drawio`** plus **PNG** (for slides/docs) and **PDF**
(best for screen readers), all from one JSON spec. Offer SVG/JPG when useful, and Mermaid
when the diagram must live inside Markdown (README, Confluence, GitHub).

```bash
python3 <skill-dir>/scripts/render.py spec.json --out <dir> --formats drawio,svg,png,pdf
# formats: any of svg, drawio, png, jpg, pdf  ·  --scale 2 for retina PNG/JPG (default)
```

- SVG and draw.io need only Python 3. PNG/JPG/PDF use a local headless Chrome, Chromium or
  Edge (set `CHROME=/path` if it isn't found). If none is available, deliver SVG + draw.io
  and say that draw.io (File ▸ Export as) can produce the image/PDF.
- The spec format — cards, containers with auto-layout, entities, timelines, connectors,
  pills, steps and key items — is in `references/spec-format.md`. Start from the closest
  example in `assets/examples/` (one per diagram type) rather than from scratch.
- Icons are coloured circles with a short label (e.g. `AF`, `D`, `MS`), always explained in
  the key. Official Salesforce product logos aren't bundled; if the user needs them, tell
  them to swap the circles for the Salesforce shape library in Lucid/draw.io afterwards.
- For Mermaid, follow `references/mermaid.md`; Mermaid can't draw the header or card
  anatomy, so say that it's a lightweight version.

Save the spec next to the outputs so the diagram can be edited and re-rendered later.

## Before you hand it over

Look at the rendered PNG (read the image file) and check:

- [ ] The type fits the reader and message; one level of detail throughout
- [ ] Header has a clear title and a description stating purpose and scope
- [ ] Every icon, colour, line style and arrow meaning is in the key
- [ ] Arrowheads only where direction matters; no false one-way arrows
- [ ] Lines don't cross cards, pills don't overlap, text isn't clipped
- [ ] Flows have numbered steps in time order, starting left/top
- [ ] Nothing on the diagram that doesn't serve the message
- [ ] ERDs: crow's feet, optionality and master-detail diamonds are correct and consistently oriented

Then tell the user what you drew, the assumptions you made (reader, scope), and the files
produced. If the solution needs another view (e.g. a landscape plus a flow), offer it.
