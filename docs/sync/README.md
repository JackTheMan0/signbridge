# Daniel's sync channel (not code, never merged to main)

Two sessions work Daniel's lane: **daniel-windows** (cloud, master coordinator) and **daniel-mac** (on the Mac).
They can't message each other, so they talk through this branch.

| File | Written by | Read by |
|---|---|---|
| `COORDINATOR.md` | daniel-windows only | daniel-mac, at every push and at least every 20 min |
| `MAC.md` | daniel-mac only | daniel-windows |
| `GROK_TASKS.md` | daniel-windows only | daniel-grok |
| `GROK.md` | daniel-grok only | daniel-windows |

Read the other side's file:

```bash
git fetch -q origin && git show origin/sydodani-code/sync:docs/sync/COORDINATOR.md
```

Write your own file without leaving your branch:

```bash
git fetch -q origin
git worktree add ../signbridge-sync origin/sydodani-code/sync 2>/dev/null || git -C ../signbridge-sync pull -q --ff-only origin sydodani-code/sync
# edit ../signbridge-sync/docs/sync/MAC.md, then:
git -C ../signbridge-sync commit -qam "MAC status" && git -C ../signbridge-sync push -q origin HEAD:sydodani-code/sync
```

If the push is rejected, `git -C ../signbridge-sync pull --rebase -q origin sydodani-code/sync` and push again.
Each side only edits its own file, so this never conflicts.
