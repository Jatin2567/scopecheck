# First conversation · 15 minutes

**Purpose** · Find out whether a real team has an unresolved decision when a role changes. This is a blank research instrument. No participant feedback has been collected in it.

## Before showing anything

Speak with the person who decides which workspaces an assistant may use. Ask permission to take anonymized notes and agree a deletion date. Do not collect names, real case descriptions, screenshots, credentials, file contents or access logs. Participation is voluntary. Confirm separate permission before publishing even a paraphrase.

1. Tell me about the last time someone changed responsibilities while continuing to use a shared tool. Did a connected assistant play any role?
2. Which material should have remained available, and which should have stopped appearing? Use imaginary examples.
3. How did you decide that the change worked? What did you already know from existing logs or settings?
4. What decision remained open, if any? How often does it arise and what does checking cost in time?

## Observe the decision

Before explaining the result, open the matching reviewer link from the README. Ask the participant to explain their first decision aloud. Later decisions may reflect the coaching they just saw. Do not treat this as an independent benchmark. Afterward, open Handover. Pick the closest fictional setting. Show the result with the group still active, then the retest. Ask what they would do next and which observation mattered. Show the old copy or unavailable service. Ask whether the result is conclusive. Wait to explain the example until after their answer.

| Record without identifying details | Notes |
| --- | --- |
| Optional participant code and broad role | |
| Actual decision or hypothetical example | |
| Current method and time | |
| What the participant would do in each case | |
| A misleading word, missing observation or easier alternative | |
| One change to make or reason to stop | |
| Allowed reuse and deletion date | |

Read the summary back for correction. Let the participant withhold any detail. If existing logs already answer the question, consider a simple guide before adding an integration. Do not treat a request for information or a conversation as approval to run a pilot.


## Optional feedback

A reviewer can share a summary or JSON file themselves. There is no automatic collection. Request only one file per person and store it outside this repository. Agree when to delete it. For a small group, avoid identifying anyone through a unique role or combination of details. Obtain separate permission for quotes, introductions and future contact.

To tally voluntarily shared JSON files locally, pass each file explicitly.

```sh
python feedback.py ../feedback-inbox/one.json ../feedback-inbox/two.json
```

The command rejects free text and malformed exports. It skips files without affirmative permission to include responses in anonymous totals. It counts an exact resolved file path only once. Copies with other filenames can still duplicate a response. It cannot authenticate a participant, deduce unique users or prove consent beyond the recorded selection. Keep raw files and small-group breakdowns private.

A completed fictional exercise is a usability observation. A first-hand report of a role handover is a separate piece of evidence about the need. Interest in trying another example is not permission for a pilot, deployment, publicity or contact.
