---
name: salesforce-diagrams
description: Design and draw Salesforce architecture diagrams the way Salesforce Architects recommend — capability maps, system landscapes, solution architectures, roadmaps, interaction/process flows and data models (ERDs) — with a proper header, key, cards, containers and connectors, and export them as editable draw.io, SVG, PNG, JPG, PDF or Mermaid. Use this skill whenever the user wants to diagram, visualise, sketch or map anything in a Salesforce solution (orgs, clouds, integrations, MuleSoft/Data 360/Agentforce architecture, event flows, object models, rollout plans), asks for definitions of architecture diagram types or which kind of architecture diagram to draw, wants an existing diagram reviewed or cleaned up, or needs a picture of a Salesforce design for a stakeholder, workshop, solution document or pre-sales deck — even if they don't say "diagram".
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

## Definitions of the six diagram types

These definitions are self-contained: use them when explaining architecture, preparing
for a workshop, advising on which artefact to produce, or reviewing a diagram. A diagram
type is determined by the question it answers, not by the software used to draw it.

### 1. Capability map — what and why

A capability map is a strategic view of what an organisation must be able to do, why
those capabilities matter, and which products or services enable them. It connects
business drivers to business capabilities and then to technology/product positioning.
A business capability describes an ability (for example, managing customer enquiries),
not the steps of a process or a specific software component. A technical capability
map describes platform abilities instead, such as ingestion, identity resolution,
integration or governance.

- **Audience:** executives, business owners, programme sponsors and pre-sales.
- **Include:** business drivers, grouped capabilities, sub-capabilities and enabling products.
- **Exclude:** integration arrows, APIs, payloads, object relationships and delivery dates.
- **Example:** connect improved customer service to case management and self-service,
  and show the Salesforce products that support those capabilities.

### 2. System landscape — which systems

A system landscape is a structural, high-level view of the systems within an agreed
enterprise or programme scope and their relationships. It establishes the system
boundary, identifies Salesforce orgs/clouds, external applications, middleware and
data platforms, and shows which systems have meaningful connections. Direction may
be shown where known, but the landscape does not specify the mechanics or sequence
of integration.

- **Audience:** enterprise and solution architects, programme leads and newcomers.
- **Include:** systems, ownership or boundaries where relevant, high-level connections
  and significant external dependencies.
- **Exclude:** detailed protocols, authentication flows, payloads and ordered steps.
- **Example:** show Salesforce, an external operational system, middleware and a
  data platform such as Microsoft Fabric, with their high-level relationships.

### 3. Solution architecture — how it works

A solution architecture is a structural blueprint for a specific solution within its
wider landscape. It explains the responsibilities of the participating components
and the mechanisms by which they collaborate to meet requirements. It makes the
relevant interfaces, integration patterns, direction of requests and data, data
ownership, timing, authentication and significant security/trust boundaries explicit
at the appropriate level of detail. It describes the design rather than a chronological
execution trace.

- **Audience:** architects, developers, integration specialists and security reviewers.
- **Include:** in-scope components, responsibilities, integration mechanisms, interface
  labels, data exchanged, direction and relevant constraints.
- **Exclude:** unrelated systems, business-driver tiers, detailed step ordering and
  delivery timelines.
- **Example:** show a data platform performing a scheduled, authenticated Salesforce
  extraction using a supported connector, with the integration boundary and data flow.
- **Variants:** integration architecture, data-flow architecture and security architecture
  are focused views within solution architecture; use a separate view where necessary
  to preserve clarity.

### 4. Interaction / process flow — in what order

An interaction or process flow is a behavioural view of how people, systems or
components participate in a specific scenario over time. It describes the ordered
actions, messages, decisions and relevant outcomes that turn a trigger into a
result. A business process flow concentrates on activities, roles and decisions;
a system interaction flow or sequence diagram concentrates on messages, calls,
events and responses. Distinguish synchronous request/response from asynchronous
processing and show exception, retry or reconciliation paths when they are important
to the scenario.

- **Audience:** functional consultants, analysts, developers, testers and support teams.
- **Include:** participants, trigger, numbered steps or sequence, message direction,
  decisions and meaningful alternative outcomes.
- **Exclude:** unrelated systems, static product catalogues and delivery priorities.
- **Example:** trace a scheduled extraction from authentication through the Salesforce
  query, retrieval, loading, validation and failure handling.

### 5. Roadmap — what happens when

A roadmap is a planning view of the intended evolution of a capability, solution or
programme over time. It communicates delivery order, broad milestones, dependencies,
priorities and expected business value, rather than technical implementation mechanics.
A roadmap can be refined from capability to component to feature level, with each
view retaining an appropriate planning horizon. Distinguish indicative plans from
committed dates.

- **Audience:** sponsors, business stakeholders, programme and delivery leads.
- **Include:** time horizons or stages, workstreams, deliverables, milestones, dependencies
  and value where relevant.
- **Exclude:** detailed API design, message flows and object-level implementation.
- **Example:** sequence discovery, data access and governance, initial data ingestion,
  reconciliation and monitoring, then expansion to additional datasets.

### 6. Data model (ERD) — what data exists and how it relates

A data model, commonly represented as an entity-relationship diagram (ERD), is a
structural view of the information a solution manages and the relationships between
its entities. A conceptual model identifies domain entities and their meaning; a
logical model refines attributes, keys and relationships independently of detailed
implementation; a physical Salesforce-oriented model identifies actual objects,
API names, lookup or master-detail relationships, cardinality and optionality.
Keep models at a consistent level of detail and distinguish standard from custom
objects as appropriate.

- **Audience:** data architects, functional consultants, administrators and developers.
- **Include:** entities or objects, significant attributes and identifiers, relationships,
  cardinality and optionality; include ownership/mastership where an enterprise data
  view needs it.
- **Exclude:** business process steps, UI layouts, integration protocols and delivery dates.
- **Example:** show Account, Contact and Case and their relationships; a separate
  cross-system data view can map Salesforce identifiers to downstream datasets.

### How the views fit together

- **Capability map:** establishes why and what the business needs.
- **System landscape:** establishes where the capabilities are supported.
- **Solution architecture:** explains how the in-scope solution is designed.
- **Interaction / process flow:** explains what happens dynamically in a scenario.
- **Data model:** explains the information structure supporting the solution.
- **Roadmap:** explains how the intended solution is delivered over time.

Conceptual, logical and physical are levels of abstraction, not additional diagram
types. Choose the appropriate abstraction for the reader and purpose; do not mix
them indiscriminately. A system landscape is not a detailed integration design,
a solution architecture is not a sequence diagram, and an ERD is not a data-flow
diagram. Related views should use consistent terminology, identifiers and boundaries.

When asked to explain or compare the types, answer directly from these definitions
without rendering a diagram unless a diagram is requested. When asked to draw one,
use the relevant detailed reference and rendering workflow.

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
