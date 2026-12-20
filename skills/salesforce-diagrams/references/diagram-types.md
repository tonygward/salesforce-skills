# Diagram types in depth

Contents: [Capability map](#capability-map) · [System landscape](#system-landscape) ·
[Solution architecture](#solution-architecture) · [Interaction / process flow](#interaction--process-flow) ·
[Roadmap](#roadmap) · [Data model](#data-model-erd) · [Choosing between similar types](#choosing-between-similar-types)

Every type uses the same header (title + description + key) and the same card kit. What
changes is what the cards represent, how they are arranged, and what lines mean.

---

## Capability map

**Purpose.** Show what the organisation needs to be able to do, why, and which products are
positioned to deliver it. It connects business goals to the technology stack without any
integration detail, so it works as a strategic planning and pre-sales tool.

**Reader.** Executives, business owners, programme sponsors — people deciding *what* to buy
or fund, not *how* to build it.

**Anatomy (business capability map).** Three full-width container tiers, top to bottom:

1. **Business Drivers** — the goals or external pressures forcing change: revenue growth,
   customer retention, cost reduction, new product launch, customer satisfaction,
   regulatory pressure. Collapsed cards (title only), one row.
2. **Business Capabilities** — what the business must be able to do to meet those drivers:
   lead management, opportunity management, case management, customer engagement,
   pipeline analytics. Cards with 2–4 attributes listing sub-capabilities.
3. **Product positioning** — a container (e.g. "Salesforce Platform" or the company's
   target platform) holding product cards (Sales Cloud, Service Cloud, Data 360,
   Agentforce…) each listing the capabilities it provides. Shared platform qualities
   (single customer view, shared security, SSO) can sit as attributes on the left of the
   container, and shared platform services as footer icons along its bottom.

**Lines.** Usually none — vertical stacking implies "drivers are served by capabilities,
which are delivered by products". If you must show which capability maps to which product,
use matching footer icons (explained in the key) rather than a web of lines.

**Variants.**
- *Technical capability map* — capabilities of a platform (e.g. ingestion, harmonisation,
  identity resolution, segmentation, activation, governance) and the products/components
  behind each. Same tiers, technical vocabulary.
- *Industry / product capability map* — e.g. loyalty: administration, processing,
  analytics, with the products positioned under each.
- *Center of Excellence map* — the CoE as a bridge between executive stakeholders and IT:
  a top tier of business/executive roles, a central CoE container whose cards are
  functional and technical leadership capabilities (standards, governance, enablement,
  architecture, release management), and a bottom tier of delivery/IT teams.

**Avoid.** Integration arrows, object names, protocols, dates.

---

## System landscape

**Purpose.** Show the complete set of systems in scope — Salesforce clouds, external
systems, middleware, data platforms — and which ones are connected. It is the map you
hand to someone on day one of a programme.

**Reader.** Architects, programme and delivery leads, new team members.

**Anatomy.**
- Salesforce products as white cards with an icon and 2–4 attributes (main objects or
  capabilities used, e.g. "Leads, Accounts, Contacts").
- External systems (ERP, billing, HR, data warehouse, legacy) as grey-blue cards, usually
  stacked in a column on the left.
- Integration/middleware (MuleSoft, Informatica, ESB) and data platforms (Data 360) in the
  middle, often as containers whose child cards show sub-capabilities (API management, API
  governance) and whose footer names the role ("Integrate and Govern", "Data Ingestion").
- Salesforce clouds on the right, stacked, with adjacent ones linked where they share data.

**Lines.** One connector per real integration between two systems; double-headed when data
genuinely moves both ways, single-headed for one-way feeds, plain when you only claim a
relationship. No pills — protocol detail belongs in the solution architecture.

**Variants.**
- *Org strategy* — single org: a top container of business units (one collapsed card per
  BU) above a large "Salesforce Org" container listing shared assets (shared customer data,
  standardised processes, SSO, shared apps, BU-specific apps, data governance) and product
  cards with their features; platform services as footer icons. Multi-org: one container
  per org, with the integration between orgs shown explicitly.
- *Role hierarchy* — a top-down tree of role cards (CEO → VPs → managers → reps) showing a
  representative subset of roles to explain business structure, personas and data
  visibility. Not a classic landscape, but drawn with the same kit.
- *Partner/ecosystem landscape* — Salesforce platform plus a cloud provider (AWS, GCP,
  Azure) or agent ecosystem; group each provider's services in its own container.

**Avoid.** Numbered steps, payload detail, every minor system "for completeness".

---

## Solution architecture

**Purpose.** Show how a specific solution works: which components take part, how they
integrate, what passes between them and in which direction. It's the blueprint the
implementation team builds from.

**Reader.** Architects, developers, integration and security specialists.

**Anatomy.**
- A central container for the Salesforce platform (or org) holding the cloud/product cards
  involved, each listing the objects or features the solution uses.
- Surrounding cards/containers for external systems, channels, middleware and data
  sources, arranged so the main flow reads left → right or top → bottom.
- **Pills** on connectors stating what flows or how: "Orders, offers", "Preferences, email
  opens", "Platform Event", "REST / OAuth 2.0", "Bulk API 2.0 – nightly", "Zero-copy".
- A footer band on a container to name its role ("Personalized Communications") with footer
  icons for sub-capabilities (explained in the key).
- Variants per backend can be separate diagrams that keep everything else identical (e.g.
  the same Data 360 zero-copy architecture drawn once each for AWS, GCP, Databricks,
  Snowflake).

**Lines.** Direction matters here: arrowheads show which way data or requests travel.
Distinguish line styles in the key if mixing sync/async or real-time/batch. Every connector
that isn't self-explanatory gets a pill.

**Avoid.** Business drivers, timeline information, step-by-step sequencing (use a flow).

---

## Interaction / process flow

**Purpose.** Show the order in which things happen between systems, components or people
to complete a process — and make sync vs async, publish vs subscribe, request vs response
visible. Good for explaining an integration pattern or tracing a customer journey.

**Reader.** Developers, analysts, testers, support teams.

**Anatomy.**
- Participants as cards (systems, components, or actors), left to right in roughly the order
  they first act. Tall cards work well when many connectors land on one participant.
- Nested cards for inner structure that matters to the sequence (e.g. Event Bus › Message
  Queue › Event A header).
- **Numbered steps** on the connectors (1, 2, 3…) in time order; the reader should be able
  to follow the numbers without guessing. Combine a step number with a pill when you need to
  say what moves ("2 · Publish event").
- Key entries for line styles: e.g. solid = publish / request, dashed = subscribe / response.

**Common Salesforce integration patterns to draw this way:**
- *Asynchronous processing via platform events* — a record change or Apex/Flow publishes a
  platform event to the event bus; one or more subscribers (Flow, Apex trigger, external
  CometD/Pub/Sub API client) process it later, without blocking the original transaction.
- *Claim check* — the publisher stores the large message body in a separate store and
  publishes only a small header carrying a claim-check reference; the subscriber later uses
  the reference to fetch the body.
- *Queuing* — the published event is written to per-subscriber queues; each subscriber
  receives its copy in order and updates its own records.
- *Request–reply over HTTP* — Flow HTTP Callout or OmniStudio HTTP Action calls an external
  API and receives a response (two connectors: request, response).
- *Customer journey / personalisation flows* — a customer interaction on a channel (site,
  app) feeds real-time interaction management and Data 360, which drives journeys,
  back-office integrations (MuleSoft) and team notifications (Slack); number the hops.

**Avoid.** Showing every system in the landscape — only the participants in this process.

---

## Roadmap

**Purpose.** Plan and communicate the order of delivery over time: what lands when, what
depends on what, and why each item matters. Supports resource planning and budgeting.

**Reader.** Sponsors, PMO, delivery leads, business stakeholders.

**Anatomy.**
- **Time columns** across the top (quarters, months, sprints, or release stages such as
  Project Definition → Configure & Test → Pilot → Beta → GA), alternately shaded.
- **Swimlanes** down the left (business area, team, cloud, or workstream: Sales, Service,
  CoE, Developers).
- **Item cards** spanning the period they occupy, with attributes for dates and
  dependencies ("Aug 22 – Dec 15", "Dependencies: Field Sales, CPQ") and footer icons for
  the value or driver they support (explained in the key).

**The drill-down chain.**
- *Capability roadmap* — capabilities by business area; each capability can have…
- *Component roadmap* — the components/system functionality delivering one capability,
  with timeframes and stakeholder dependencies; each component can have…
- *Feature roadmap* — individual features of one component, their order and dependencies.
- *System roadmap* — systems implementation order with dependencies and feature priorities.
- *Release plan* — deliverables for one release grouped by stage (e.g. an initial
  Agentforce release: define use case, prepare data, configure and test, pilot, beta).
- *Programme roadmap with stages* — e.g. an AI rollout: create standards, model governance,
  prepare data, establish team, release & monitor, across CoE/Sales/Service/Developer lanes.

**Lines.** Usually none; write dependencies as an attribute. If you draw dependency
arrows, keep them few and say so in the key.

**Avoid.** Integration detail, product logos used as decoration.

---

## Data model (ERD)

**Purpose.** Show the entities (normally Salesforce objects), their key attributes and how
they relate — cardinality, optionality, and master-detail vs lookup — from the point of view
of one cloud or one solution.

**Reader.** Admins, developers, data and integration architects.

**Anatomy.** Entity cards with the logical name, the API name in italics, and a few
attributes (`#` key, `•` other). Colour by licence relative to the cloud in focus; border
style shows how subtypes are implemented. Relationship lines carry crow's-foot notation and
optional end names.

Read `data-model-notation.md` before drawing one.

---

## Choosing between similar types

- *"Show our architecture"* is ambiguous. For decision-makers, draw a **capability map** or a
  **system landscape**; for the build team, a **solution architecture**. Ask, or state which
  you chose and why.
- *Landscape vs solution architecture*: if the connectors need labels to be understood, it's
  a solution architecture.
- *Solution architecture vs flow*: if order matters, number it and make it a flow; if only
  structure matters, keep it an architecture.
- *Capability map vs roadmap*: same cards, different question — "what" vs "when". A capability
  map is a good source for the items of a capability roadmap.
- When a request needs two views, produce both with the same names, grouping and colours.
