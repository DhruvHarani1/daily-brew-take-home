# Agents working on this repo

One owner (Dhruv) and the AI sessions he starts. Read at the start of every session, in this order:
1. `CLAUDE.md`: map, how to run, hard rules.
2. `.agents/HANDOVER.md`: what is done, in progress, waiting.
3. `.agents/decisions/`: why things are the way they are. Don't undo a decision without a new one.

## Working rules
1. **Understand before changing.** Read the file and its test first. Cite file and line for facts; label guesses as guesses.
2. **One agent, one job.** The agent that builds a change never reviews it. Reviews are read-only and independent.
3. **Plan, then build.** Anything that changes what customers or support staff see (answers, replies, flags) is written as a short plan first.
4. **Red then green.** See CLAUDE.md rule 2.
5. **Handoff.** After every piece of work, the main session updates `.agents/HANDOVER.md` (done, next, waiting, decisions). Subagents don't.

## Subagents (`.claude/agents/`)
| Agent | Job | Writes code? |
|---|---|---|
| `builder` | Makes one change with its tests | Yes |
| `code-reviewer` | Independent review of a change: bugs, rule breaks, untested branches | No (read-only) |
| `eval-grader` | Suggests good/bad for each eval answer against `eval/expected.md`, with a reason | No: writes a suggestion file; the owner makes the final grade |

## Skills (`.claude/skills/`)
| Skill | When |
|---|---|
| `run-eval` | Run Part B end to end and build the results table honestly |
| `add-kb-entry` | Add a fact to the knowledge base, with an eval question if needed |
| `add-reply-template` | Add or change a Part C suggested reply, with its test |
