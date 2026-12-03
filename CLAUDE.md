# Feature diagram rules

Every `features/<Name>/diagram.svg` follows the PluggableModuleIntegrationInCoupons board: same theme, same structure. Reference implementation: `scripts/diagrams/reward_type_scoped_custom_fields.py` (UC57). Start a new feature by copying it.

## Source of truth

- Pull the latest LLD / PRD (Confluence, Docs) before drawing. Draw only what it says; never invent flows.
- Diagram only. No open-question notes unless the user says they are open.

## Structure (top to bottom)

1. Title, centred.
2. Blue boxes top-left: **Aliasing** (every abbreviation used below) and, when useful, **Validations** (code + one-line meaning).
3. One container per service, stacked vertically: UI, then Node, then backend. Container = rounded outline in the service colour + full-width header bar with the service name and base URL.
   - UI `#2f9e44` / `#b2f2bb`, Node `#1971c2` / `#a5d8ff`, backend `#f08c00` / `#ffd8a8`, DB / relational `#f59f00` / `#fff3bf`, aliasing `#1971c2` / `#a5d8ff`.
4. **One column per request, E2E.** The same request sits in the same column in every container (UI step → Node route → backend API → DB). The header bar's trunk branches into each column with the request name as the label.
5. Between containers, per column: a `Fetch/Save (POST|PUT|GET)` arrow down and a `Success/Failure` arrow up, both with a bar tail.
6. Under each backend column: its own yellow DB bars (`DB (READ|WRITE)` / `db ->` / `TABLE`), fed by one straight arrow from the column's last step.
7. Last container: **Relational model**. Yellow table boxes (header + key columns; new table blue; mark new columns `(new)`), relationship arrows labelled with the join and cardinality, a dashed line for any derived rule, and a **How each request uses the tables** grid (rows = requests, columns = tables, cells = SQL action or `-`).

## Shapes

- Process: white rounded box, centred text, first line = title or endpoint.
- Decision: white diamond with a short question; branches leave from the left / right vertex (or bottom for one child), labelled `true` / `false` or the enum value.
- Error / early return: white ellipse (`Return 400 ...`), terminal.
- Merge: branches converge into one box below.
- Fonts: Excalifont 20px body, 24px table titles, 28px section labels, 36px header bars.

## Lines must not cross

- No shared DB stack fed by many columns: each column gets its own bars.
- Trunk branches: per side, the farther the column, the higher its horizontal segment.
- Relational model: grid layout (fields row, values / seed row, `TBL_REWARD`-style row); route every edge along free rows or columns; put labels on segments long enough to hold them.
- Only merges may share a line segment.

## Renderer limits (src/canvas/scene.js)

- Supported: `path`, `rect`, `text`, `image`, `use`, transforms, `@font-face`. Not supported: `polygon`, `line`, `circle`, `ellipse`, markers, `tspan`. Draw ellipses, diamonds and arrowheads as paths.
- One `<text>` per line; use `text-anchor`.
- Embed the Excalifont `@font-face` copied from the PluggableModule SVG (`mindmap_svg.py` does this).

## Workflow

1. Write or extend a script in `scripts/diagrams/` (stdlib Python; `exec`s `mindmap_svg.py`). Never put scripts or notes in `features/`: it is Vite's publicDir, so everything there is published.
2. `python3 scripts/diagrams/<feature>.py` writes `features/<Name>/diagram.svg`.
3. Check it before handing over: crop the SVG viewBox into squares and render each with `qlmanage -t -s 2400 -o <dir> <crop>.svg`. Look for overlapping boxes, crossing lines, labels on boxes, words split inside diamonds.
4. `feature.json` (title, subtitle, description, panels) and `tracker.json` (open items only if really open; release-note changes).
5. Don't commit or push unless asked: pushing to `main` publishes to GitHub Pages, which is public.
