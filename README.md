# ScopeCheck

**When someone changes roles, can their AI assistant still read the next update?**

A volunteer moves from intake to events. A coordinator removes their direct share. The volunteer still belongs to the intake group. ScopeCheck shows how that second route can keep new assignments visible, then checks that the shift schedule still works when the group membership is removed.

**[Open the interactive lab](https://jatin2567.github.io/scopecheck/)** · [Try a short review](https://jatin2567.github.io/scopecheck/#review/nonprofit) · [Inspect the data](examples/observations.json) · [Watch the original handover](docs/walkthrough.mp4)

![The access lab shows a removed direct share, active group membership and a new revision still arriving.](docs/preview.png)

## Try it in a minute

1. Turn off **Group membership**. The former assignment is denied and the shared schedule still works.
2. Turn off **Shared schedule**. Now the assistant loses access to work it still needs. A blanket denial cannot receive a match.
3. Choose **Try suggested settings**. Inspect the three observed returns and export the synthetic evidence.
4. In **Handover**, compare a direct removal with a group removal. Expand the evidence panel for the original SQLite and PostgreSQL runs. In **Scenarios**, try **Earlier copy returns** and **Service interrupted**.

For offline use, download the source ZIP, extract it and open **docs/index.html**. The page works without a login or API key. Changing a switch selects recorded evidence for that configuration. The site never modifies a workspace.

## Review a handover

Start with a role below. Each link opens three fictional decisions in shuffled order. The result is revealed after each choice. One case is an illustration about an earlier copy. The other two use the recorded handover. Reviewers may skip the feedback prompts. Use **Copy summary** or **Download JSON** to share voluntarily. The app sends no answers to the project owner.

[Student club](https://jatin2567.github.io/scopecheck/#review/club) · [Research lab](https://jatin2567.github.io/scopecheck/#review/research) · [Small business](https://jatin2567.github.io/scopecheck/#review/business) · [Nonprofit](https://jatin2567.github.io/scopecheck/#review/nonprofit) · [Legal aid](https://jatin2567.github.io/scopecheck/#review/legal) · [Newsroom](https://jatin2567.github.io/scopecheck/#review/press)

The six settings relabel one policy. A review measures how a person interprets the evidence. It cannot establish operational adoption. The [field guide](FIELD_GUIDE.md) explains how to ask about the underlying problem separately.

**Manual review** scores observations from an authorized exercise with fictional data. It cannot authenticate what you entered. Keep all identifying information out of the exercise.

## What was measured

The **v0.4 access lab** uses an additional disposable SQLite workspace with one MCP session. It records a three-read baseline and three reads for each of the eight combinations of direct, group and shared access. Of those 27 reads, only the results are kept. Six configurations conflict with the intended rule, one is inconclusive and one matches. The field `lab` has its own read count. The top-level count describes the original MCP exercise.

The separate **handover comparison** uses the rule specified before the change. On 16 December 2026, a bundled MCP reader backed by SQLite and a separate PostgreSQL 17.5 exercise each made 15 synthetic reads. Both produced the same observations in all three comparisons. The PostgreSQL comparison covers the following three cases only. Five other scenarios are labeled illustrations. No production workspace, outside user or language model was involved in these measurements.

| Change | SQLite via local MCP | Native PostgreSQL | Decision |
| --- | --- | --- | --- |
| Remove the only direct grant | Denied | Denied | Match |
| Remove the direct grant and keep group membership | New revision | New revision | Conflict |
| Remove group membership too | Denied | Denied | Match |

Each run uses three records across five observation points. The first exercise checks a direct grant alone. The next two comparisons share a baseline. The reader must still receive a new version of the shared record and be explicitly denied the private record. A fresh marker is created only after each change. These checks distinguish new access from old material and help rule out a complete outage.

## Reproduce the report

Use Python 3.10 or newer with the standard SQLite module. No pip dependencies are required. On Windows the Python launcher may be named `py`.

```sh
python run.py
python -m unittest discover -s tests -v
```

The first command writes `results/observations.json` and `results/ScopeCheck_Demo.html` for the SQLite lab and handover exercises. The 27 tests include a comparison of a fresh SQLite run against the saved PostgreSQL evidence.

### Optional browser checks

With Playwright and its Chromium browser installed locally, run `node tests/browser.cjs` from the repository root. This exercises four viewport widths, the eight lab settings, the older views and twelve end-to-end review sessions. All activity is synthetic.

### Optional PostgreSQL rerun

Install PostgreSQL 17 locally with `initdb` and `postgres` in the same directory on your PATH. Run as a regular user.

```sh
python run.py --postgres --output results/paired
```

This creates a fresh temporary cluster, runs PostgreSQL in single-user mode and removes the cluster afterward. It needs no existing database credentials or network listener. Initialization may take several minutes. [Role membership](https://www.postgresql.org/docs/17/role-membership.html) and [SET ROLE](https://www.postgresql.org/docs/17/sql-set-role.html) provide the native access rules. Compare the three entries in `comparison.comparisons` with the [saved example](examples/observations.json). Timestamps will differ. On any error, discard earlier output for that run and inspect the cause.

## Why this matters

[Google Drive documentation](https://support.google.com/drive/answer/14254362?hl=en) explains how team membership can still authorize someone with an individual access removal. [Microsoft’s guidance](https://learn.microsoft.com/en-us/copilot/plan/architecture-data-protection-auditing) explains how existing sharing affects what Copilot can surface. These are separate examples of normal access rules. A difference from the team’s intention warrants review without implying a vendor defect.

## What the code does

- `run.py` creates a temporary SQLite database, configures grants and opens a fixed local child process. The client uses only initialization, tool discovery and one sample-reading tool over stdio.
- `connector.py` is the bundled read-only demonstration server. It implements a limited subset of the [MCP 2025-06-18 tools protocol](https://modelcontextprotocol.io/specification/2025-06-18/server/tools). It has no network listener, user-supplied server target, path argument or arbitrary query tool. It returns a random marker or an explicit denial for each of three synthetic slots. It has not been independently certified for protocol conformance.
- `verify_postgres.py` exercises actual table grants and role membership. After each change, it checks that a returned revision matches the new marker, or that an explicit privilege denial agrees with the native access check. Inconsistent observations stop the run.
- `policy.py` separates expected behavior from the observed outcome. Missing identity, an unconfirmed change, inconsistent evidence, an old revision or a failed control blocks a match. A confirmed conflicting return is preserved even if other evidence is absent.
- `render.py` embeds the measured data and the same Python decision table into `template.html` with the components in `ui/`. The standalone page replays those results and scores manual selections. Only the Python runner contacts the bundled server.
- `tests/test_scopecheck.py` covers transport, decision logic, export and reporting, including enumeration of 46,656 observation sequences under fixed conditions. That count describes combinations in a small model. It says nothing about field accuracy.

## Rebuild the demo

Run `python run.py --postgres --output examples`, inspect the evidence and copy the resulting `examples/ScopeCheck_Demo.html` to `docs/index.html`. The unit tests check that the generated examples and published page agree. Keep private reviewer files outside the repository.

## Limits

These runs check only the temporary test system. The administrator, connector and client share a trusted development environment. They do not establish whether a deployed assistant honors a real revocation, what a model remembers, how other data flows operate or whether old content was deleted. A match is limited to sampled records. A missing response cannot establish safety. Both implementations were built within this project. They share a decision rule and have had no external audit. The experiment includes no real clients, partner commitments or deployment claims.

See [FIELD_GUIDE.md](FIELD_GUIDE.md) for a privacy-preserving review with a potential user. Code and example materials are available under [Apache 2.0](LICENSE). ScopeCheck is a working title, unrelated to [mcp-scopecheck](https://pypi.org/project/mcp-scopecheck/). AI assistance was used to develop the prototype and supporting materials.
