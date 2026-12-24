> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/rules/rules_agent_channel.md`. Below is the old wording of the sections that changed; it is not a rule.

## 4. Sharing one working tree

- **Stage and commit by explicit file name:** `git add -- <files>` then `git commit -- <files>`. Never `git add -A`, `git add .`, `git add <directory>` or `git commit -a`: they take the other session's unfinished files.
- **Before every commit** run `git status --short` and compare with the claims. A modified file that is not yours is another session's: leave it.
- **Shared files** (`.claude/tasks/tasks.md`, `.claude/INDEX.md`, `.claude/logs/handoffs/handoff_active.md`, `CLAUDE.md`, the rule files, `.claude/design/` files of another session): claim before editing, make a small exact edit, commit it at once. Do not re-sort, reformat or rewrite a shared file without a message to the others first.
- **A file has one owner at a time.** The design files `home_*.md` and `spaces/HOME.md` belong to the HOME session; `recipe_format_spec.md` belongs to the recipe session. Others ask by message.
- A session that did not commit a file of another session, and sees it was swept into its own commit by mistake, says so in a message (what, which commit); nothing is rewritten.
