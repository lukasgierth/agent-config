# pi-extensions

Source for pi extensions referenced by this repo's rules.

- `ask-user.ts` — registers the `ask_user` tool: `options` render as a select card,
  otherwise free-text input; falls back to a text answer when `ctx.hasUI` is false.
  Referenced by `AGENTS.md` §4 as pi's structured-question mechanism.
- Imports `@mariozechner/pi-coding-agent` and `@sinclair/typebox`; no package manifest
  or tests live in this repo.
