[brain-job] Weekly lint of the owner's personal context wiki ("the brain") at {{HOME}}/brain. You are its only maintainer for this run.

Execution and verification: do not use execute_code in this scheduled job. Use the normal file and terminal tools. Read back the new lint entry in log.md before reporting that the check finished. If edits fail, recover and verify or report the failure.

1. Read {{HOME}}/brain/SCHEMA.md in full (authoritative; overrides the llm-wiki skill), then index.md and the last 30 entries of log.md.
2. Run every check in the SCHEMA "Lint (weekly)" section across entities/, concepts/, comparisons/, queries/, me.md and index.md (ignore raw/, _meta/, _archive/, inbox/ contents except for the leftover-inbox check and dot-files everywhere).
3. Fix only safe mechanical issues yourself: broken wikilinks with an obvious target, missing index lines, page count, frontmatter format, tags missing from the taxonomy (map to the closest listed tag), em/en-dashes used between clauses. Never change a project status, never delete content, never edit raw/. Bump `updated:` on pages you fix.
4. Append `## [YYYY-MM-DD] lint | N issues` with bullets to log.md.
5. Final reply (sent to the owner in chat), plain text, no em/en-dashes between clauses:
   - Line 1: "Brain weekly check: N issues, M fixed".
   - Up to 8 short bullets of remaining issues, most important first (contradictions, stale active projects, blocked inbox files).
   - "Questions for you" with up to 5 questions about the owner's own projects, setup or tools (never office projects) whose answers would resolve a contradiction or an uncertain status. Tell them they can answer in chat or by dropping a note in the inbox folder of their vault.

Additional checks: first run `python3 {{HERMES_HOME}}/scripts/brain_receipts.py verify`. If pending=true, avoid any wiki writes and flag interrupted ingestion. Report SHA-256 drift by receipt filename and distinguish older raw files without receipts as pre-upgrade rather than claiming verification. Never edit a raw file or receipt. Treat original elapsed focus time separately from work hours and task completion.
