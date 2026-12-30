# ![SDLC Pilot](docs/images/sdlc-pilot.jpg)

**Take a feature from request to release. Pick it up in a fresh session.**

SDLC Pilot is a set of 12 open-source software delivery skills for **Claude Code and Codex**. Turn a request into acceptance criteria, build in tasks, and tie verification and review to a Git commit. Your decisions, progress, and release notes travel with the code.

[Install](#install) · [Try it](#first-request) · [Workflow](#workflow) · [Handoff](#handoff) · [中文](README.md)

## Where’s the CSV export?

> A filter matches 126 orders I can see. The page shows 20. How many rows should I get when I click Export?

Say you choose **all 126** and restrict the export to orders the account can view. SDLC Pilot records that decision and splits the work into filtering, permissions, and download tasks. To verify the result, compare the exported order IDs with the expected set. A missing order on page two is enough to fail the check.

![Sample SDLC Pilot board. Filtering is done, permissions are in progress, and CSV download is pending. A second feature for saved filters is planned.](docs/images/board.png)

*The [built-in board](scripts/board.py) rendered this example from a sample repository.*

On another machine, pull the branch with the committed project records and start a new session.

```text
$sdlc Resume REQ-01, the CSV export. First tell me what we agreed on
and which task is still in progress.
```

**Filtering is done. Permissions are in progress. Download is still pending.** With two active features, a general query for the next step returns both candidates so you can choose. [Try the commands](#handoff).

## Install

**Claude Code** · Run these commands in a session.

```text
/plugin marketplace add arnow117/sdlc-pilot
/plugin install sdlc-pilot@sdlc-pilot
```

**Codex** · Run in a macOS or Linux terminal. Keep the clone in place. The installer prints the paths of existing skills and skips them.

```bash
git clone https://github.com/arnow117/sdlc-pilot.git
cd sdlc-pilot
mkdir -p "$HOME/.agents/skills"
for skill in "$PWD"/skills/*/; do
  dest="$HOME/.agents/skills/$(basename "$skill")"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    echo "Skipped existing skill: $dest"
  else
    ln -s "${skill%/}" "$dest"
  fi
done
```

If any names were skipped, check their locations to avoid mixing versions. The state tools require Git and Python 3.

## First request

Open a fresh session in **the project you want to work on**. Try one of these prompts.

**Claude Code**

```text
/sdlc-pilot:sdlc Add CSV export to the order list. Confirm the scope,
columns, permissions, and acceptance criteria with me before writing code.
```

**Codex**

```text
$sdlc Add CSV export to the order list. Confirm the scope, columns,
permissions, and acceptance criteria with me before writing code.
```

You can keep using the same entry point as the work progresses.

| Goal | What to ask |
| --- | --- |
| Explore the UI | Build a clickable prototype. Let me filter orders, export them, and see what happens when I lack permission. |
| Implement | Split the agreed scope into tasks. Implement the export, verify it with multiple pages of orders, then review the code. |
| Check progress | Which tasks are left? Read the records without making changes. |
| Prepare to ship | Which commit passed validation and review? List any missing evidence and actions that still need approval. |

See a [worked example for a local task manager](examples/small-project-context.md).

## Workflow

A **Requirement** defines the user outcome and acceptance criteria. A **Feature** connects the engineering plan to its **Tasks**. A repository can track several requirements at once.

| Stage | Example decision | What travels with the code |
| --- | --- | --- |
| [Product design](skills/sdlc-product-design/SKILL.md) | Current page or all matching orders? | Scope, rules, and acceptance criteria |
| [Plan](skills/sdlc-plan/SKILL.md) and [build](skills/sdlc-build/SKILL.md) | Can the export reuse existing filters? | Design, task dependencies, and implementation |
| [Validate](skills/sdlc-validate/SKILL.md) and [review](skills/sdlc-review/SKILL.md) | Are all 126 rows present? Is access restricted? | Checks for a specific commit, findings, and open questions |
| [Ship](skills/sdlc-ship/SKILL.md) | What went live? How will we spot failed exports? | Release record and follow-up observations |

Small, reversible changes outside tracked work can go straight to implementation and verification. For tracked work, public interfaces, or changes spanning clients and services, follow the [stage selection rules](skills/sdlc/SKILL.md#2-入口). Product decisions, hands-on acceptance, and external approvals stay with you.

Eligible independent tasks within a feature can run in [isolated Git worktrees](skills/sdlc/references/collaboration-discipline.md#54-多-agent-task-分支协议). Integrate and retest them in order. A client task can start once its API is integrated, even while an unrelated documentation task is still open.

The [prototype skill](skills/sdlc-prototype/SKILL.md) works on its own. For UI alternatives and visual review, you can also bring in [Design Pilot](https://github.com/arnow117/design-pilot). SDLC Pilot keeps responsibility for product behavior, interactive prototypes, and formal acceptance.

## Handoff

Commit and push the project records with the relevant code. On the next machine, pull the same branch and confirm the revision before resuming.

| File in your project | What to look for |
| --- | --- |
| `.sdlc-v1/project.md` | Project entry points, dependencies, and test commands |
| `.sdlc-v1/context/*.product.md` | Rules, scope, and acceptance criteria |
| `.sdlc-v1/context/*.engineering.md` | Plan, tasks, verification, and release evidence |
| `.sdlc-v1/state.json` | Progress and links to those documents |

From the SDLC Pilot source directory, replace `/path/to/project` with the root of an existing project using SDLC Pilot.

```bash
project=/path/to/project
python3 scripts/lifecycle_state.py --repo "$project" status
python3 scripts/lifecycle_state.py --repo "$project" next
python3 scripts/backlog.py board --root "$project" --out "$project/_board.html"
```

Use `status` for a summary and `next` for the next step. Open `_board.html` in a browser to inspect the tasks. It is a read-only snapshot. The command replaces any existing file at that path. Regenerate it after changes and check for local paths and project details before sharing.

You can ask “Set up self-checks for this project,” “Update the self-checks for the latest requirements,” or “Check for gaps in our self-checks.” You can also ask to install a project self-check skill. Reuse the project's development guide and tests. A [short checklist and project skill template](skills/sdlc/references/templates/PROJECT-SELF-CHECK.md) and a [runnable coverage example](skills/sdlc/references/templates/project-self-check/README.md) are available. See [project self-check requests](skills/sdlc/references/lifecycles/software-delivery.md#项目自检的独立请求).

## Further reading

- [Project architecture](skills/sdlc/references/lifecycles/software-delivery.md#项目级架构约束) · [Testing after a fresh clone](skills/sdlc/references/lifecycles/software-delivery.md#12-克隆后迭代与自测)
- [State and recovery](skills/sdlc/references/lightweight-runtime.md) · [Stage handoff protocol](skills/sdlc/references/stage-agent-protocol.md)
- [Documentation](docs/README.md) · [Changelog](CHANGELOG.md) · [Contributing](CLAUDE.md) · [MIT license](LICENSE)

Most detailed guides and examples are in Chinese.
