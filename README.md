# ScopeCheck

**When someone changes roles, can their AI assistant still read the next update?**

A volunteer moves from intake to events. A coordinator removes their direct share. The volunteer still belongs to the intake group. ScopeCheck shows how that second route can keep new assignments visible, then checks that the shift schedule still works when the group membership is removed.

[Watch the 90-second walkthrough](docs/walkthrough.mp4) · [Read the walkthrough](WALKTHROUGH.md) · [Inspect the observations](examples/observations.json)

![The direct share has ended. A new intake revision still arrives through the remaining group. The private record remains denied and event shifts remain available.](docs/preview.png)

## Try it in a minute

Download the ZIP, extract it and open **docs/index.html** in any modern browser. No setup, account or API key is needed. The page replays measured local results. It never connects to a workspace.

1. Choose **Direct share removed**. A new intake revision appears in the middle column. The team's access rule has been violated.
2. Choose **Group removed too**. The next intake revision is denied while a new shift list arrives. The private record stays denied throughout.
3. Expand the comparison to inspect both local implementations. **Export evidence** saves the result categories without the original records.
4. In **Scenarios**, choose **Earlier copy returns**. Seeing an old copy leaves the question of new access open. Try **Service interrupted** to see why a failed request cannot substitute for a denial.

Use **Manual review** only for fictional exercises you are authorized to conduct. It accepts categorical observations and cannot verify those inputs. Switching organization clears the worksheet. The four settings (nonprofit, legal aid, small business and newsroom) describe one policy with different labels.

## What was measured

The **v0.3 local prototype** compares a rule specified before the handover with the access observed afterward. On 16 December 2026, a bundled MCP reader backed by SQLite and a separate PostgreSQL 17.5 exercise each made 15 synthetic reads. Both produced the same observations in all three comparisons. Five other scenarios are labeled illustrations. No production workspace, outside user or language model was involved.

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

The first command writes `results/observations.json` and `results/ScopeCheck_Demo.html` for the SQLite exercise alone. The 21 tests include a comparison of a fresh SQLite run against the saved PostgreSQL evidence.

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
- `render.py` embeds the measured data and the same Python decision table into `template.html`. The standalone page replays those results and scores manual selections. Only the Python runner contacts the bundled server.
- `tests/test_scopecheck.py` covers transport, decision logic, export and reporting, including enumeration of 46,656 observation sequences under fixed conditions. That count describes combinations in a small model. It says nothing about field accuracy.

## Limits

These runs check only the temporary test system. The administrator, connector and client share a trusted development environment. They do not establish whether a deployed assistant honors a real revocation, what a model remembers, how other data flows operate or whether old content was deleted. A match is limited to sampled records. A missing response cannot establish safety. Both implementations were built within this project. They share a decision rule and have had no external audit. The experiment includes no real clients, partner commitments or deployment claims.

See [FIELD_GUIDE.md](FIELD_GUIDE.md) for a privacy-preserving review with a potential user. Code and example materials are available under [Apache 2.0](LICENSE). ScopeCheck is a working title, unrelated to [mcp-scopecheck](https://pypi.org/project/mcp-scopecheck/). AI assistance was used to develop the prototype and supporting materials.
