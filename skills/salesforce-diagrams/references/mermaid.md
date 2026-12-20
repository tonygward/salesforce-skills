# Mermaid versions

Use Mermaid when the diagram has to live in Markdown (GitHub, GitLab, Confluence/Notion with
Mermaid support, docs sites). Mermaid can't draw the Salesforce header or card anatomy, so:
put the title and description in the Markdown above the diagram, keep the key as a short list
or legend subgraph, and tell the user it's a lightweight version of the full diagram. If
`mmdc` (Mermaid CLI) is installed, `mmdc -i diagram.mmd -o diagram.svg|png|pdf` exports it.

The same rules still apply: one level of detail, arrows only when direction matters, every
colour explained, left-to-right reading order.

## Shared styling

```
classDef sf fill:#FFFFFF,stroke:#000000,stroke-width:2px,color:#181818;
classDef ext fill:#D8DDE6,stroke:#000000,stroke-width:2px,color:#181818;
classDef group fill:#FFFFFF,stroke:#000000,stroke-width:2px;
```
Card attributes go on extra lines: `svc["<b>Service Cloud</b><br/>Cases<br/>Knowledge"]`.

## Capability map → `flowchart TB` with tier subgraphs

```mermaid
flowchart TB
  subgraph D[Business Drivers]
    direction LR
    d1[Revenue Growth] ~~~ d2[Customer Retention] ~~~ d3[Cost Reduction]
  end
  subgraph C[Business Capabilities]
    direction LR
    c1["<b>Lead Management</b><br/>Capture · Scoring · Routing"] ~~~ c2["<b>Case Management</b><br/>Routing · Knowledge"]
  end
  subgraph P[Salesforce Platform]
    direction LR
    p1["<b>Sales Cloud</b><br/>Leads, Opportunities"] ~~~ p2["<b>Service Cloud</b><br/>Cases, Knowledge"]
  end
  D ~~~ C ~~~ P
```
Use invisible links (`~~~`) to order tiers — capability maps don't need arrows.

## System landscape / solution architecture → `flowchart LR`

```mermaid
flowchart LR
  subgraph EXT[External Systems]
    erp["<b>ERP</b><br/>Inventory"]:::ext
  end
  mule["<b>MuleSoft</b><br/>System APIs"]:::sf
  subgraph SF[Salesforce Platform]
    svc["<b>Service Cloud</b><br/>Cases"]:::sf
  end
  erp <--> mule
  mule -- "Orders · REST" --> svc
  classDef sf fill:#FFFFFF,stroke:#000,stroke-width:2px;
  classDef ext fill:#D8DDE6,stroke:#000,stroke-width:2px;
```
Edge labels play the role of pills (solution architecture only). `<-->` for two-way, `---`
for a plain relationship, `-.->` for async/dashed (say so in the legend).

## Interaction / process flow → `sequenceDiagram` (or numbered flowchart)

```mermaid
sequenceDiagram
  autonumber
  participant ERP
  participant MS as MuleSoft
  participant Bus as Event Bus
  participant Flow as Event-Triggered Flow
  ERP->>MS: Order status changed
  MS->>Bus: Publish Order_Status__e
  Bus--)Flow: Deliver event (async)
  Flow-->>ERP: Acknowledge (REST)
```
`autonumber` gives the numbered steps; `--)` / `-->>` show async and responses.

## Roadmap → `gantt`

```mermaid
gantt
  dateFormat YYYY-MM-DD
  title Service Capability Roadmap
  section Service
  Omni-Channel Routing :omni, 2026-01-15, 2026-05-10
  Knowledge            :know, 2026-04-10, 2026-08-15
  section Self-Service
  Service Agent        :after know omni, 2026-12-15
```
Sections are swimlanes; `after` expresses dependencies.

## Data model → `erDiagram`

```mermaid
erDiagram
  ACCOUNT ||--o{ CONTACT : "employs / works for"
  ACCOUNT |o--o{ CASE : "raised by"
  CASE ||--o{ CASECOMMENT : "master-detail: part of"
  CASE |o--o{ CASE : "parent case"
  CASE {
    string CaseNumber PK
    string Status
  }
```
Crow's-foot marks map directly: `||` one and only one, `|o` zero or one, `o{` zero or many,
`|{` one or many. Mermaid has no master-detail diamond or entity colour/border variants —
mention master-detail in the relationship label, and note the missing licence colouring.
