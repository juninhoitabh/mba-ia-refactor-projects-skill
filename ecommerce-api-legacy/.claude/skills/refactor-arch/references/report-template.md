# Report template (Phases 2 and 3)

## Audit report

Print it in this order. Do not drop fields and do not add sections. The opening banner and the closing total go inside fenced code blocks, as shown; everything between them is plain Markdown, not fenced.

````
```
================================
ARCHITECTURE AUDIT REPORT
================================
Project:  <directory name>
Stack:    <language> + <framework>
Files:    <n> analyzed | <lines> lines of code
Date:     <YYYY-MM-DD>
Snapshot: <checksum from Phase 1>
================================
```

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [<SEVERITY>] <n>. <title> (<catalog id>)
- **File:** <path>:<line or range>[, <path>:<line or range>]
- **Description:** <what the code does, with the concrete evidence>
- **Impact:** <what goes wrong because of it, for whom>
- **Recommendation:** <the change, naming the target file or layer>
- **Contract change:** <None | what changes, before and after | Deferred: decision needed>

## Deprecated APIs
<a table with one row per API: | API | Where | Since | Replacement |
 or, without a table, the sentence "None found: checked <what was checked>.">

## Target structure
<directory tree proposed for Phase 3, one short comment per file>

## Contract changes to approve
<one line per finding with a contract change, or "None.">

## Deferred
<one line per deferred finding with the decision needed and the remaining risk, or "None.">

```
================================
Total: <n> findings
================================
```
````

Rules:

- Order findings by severity: CRITICAL, HIGH, MEDIUM, LOW. Number them in sequence across the whole report.
- The summary counts, the number of finding headings and the total must match. Count them before printing.
- `File` uses paths relative to the project and exact lines. For repeated occurrences, list each location. "Several files" is not a location.
- A deprecated API is also a finding, with its own number and severity. The table gives the technical detail.
- Findings without a catalog entry use `(outside catalog)`.
- Mask secrets: `SECRET_KEY = "minh…"`.

After the report, print the confirmation line defined in `SKILL.md` and end the turn.

## Phase 3 summary

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<real directory tree after the change>

## Findings
Fixed: <n> of <total>
Deferred: <numbers and the reason, or "none">

## Validation
  <✓|✗> Application boots without errors (<command>)
  <✓|✗> Endpoints respond as before: <identical>/<replayed> identical, <n> approved changes
  <✓|✗> Approved contract changes behave as described
  <✓|✗> Data from the original version still works
  <✓|✗> No remaining signals of the fixed findings

## Contract changes applied
<request, before, after, finding number; or "None.">

## Report
<path of the saved audit report>
================================
```

If any check fails, use the title `PHASE 3: REFACTORING INCOMPLETE` and explain the failure.
