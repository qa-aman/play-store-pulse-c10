# Boris Cherny: We Cut 80% of Claude Code's Prompt

- **Source:** https://www.youtube.com/watch?v=qyPCVqFUyDo (Y Combinator, 35:51, uploaded 27-07-2026)
- **Captured:** 20-12-2026, from YouTube auto-generated captions (error-prone: "quad", "Bod", "Clocko" all mean Claude)
- **Purpose:** teach-me session. Hold the talk well enough to apply it to my own Claude Code setup and to teach it in sessions.

## Checklist

Ticked only when I have explained it back in my own words or applied it to a new case.

### Stage 1: The problem
- [ ] 1. What a large part of the Claude Code system prompt was doing, and why that became waste with Opus 5
- [ ] 2. Why an instruction that helped one model can hurt the next (and why every line has a cost)
- [ ] 3. Hobbling vs product overhang: what each is, and why they are two sides of one thing
- [ ] 4. Why over-specifying is the most common failure mode, and why experienced engineers fall into it most

### Stage 2: The solution
- [ ] 5. Ablation: delete everything, use it, add a line back only on a repeated stumble
- [ ] 6. Why a product still keeps some prompt even though the bare model scored a bit smarter
- [ ] 7. What survives in the harness (safety, permissions, static analysis, UI) and why those survive
- [ ] 8. Evals: why they outlive the harness only by 1-3 generations, and where new ones come from
- [ ] 9. The task frame: harder task, guardrails, exit criteria, and a way to verify (the single most missed piece)
- [ ] 10. Dynamic workflows vs loops and routines: when each fits

### Stage 3: The context
- [ ] 11. Product overhang as the opportunity (the Claude Code origin story on Sonnet 3.5)
- [ ] 12. What "delete your CLAUDE.md, skills, hooks every 6 months" means for a heavy setup like mine
- [ ] 13. Empirical over theoretical: the mindset, and Boris's own caveats on "coding is solved"

## Stage 1: The problem

_(filled in as we go)_

## Stage 2: The solution

_(filled in as we go)_

## Stage 3: The context

_(filled in as we go)_

## Accuracy to-do (UNVERIFIED until a primary source confirms)

| Claim in the talk | Status | What would confirm it |
|---|---|---|
| Claude Code deleted over 80% of its system prompt for Opus 5 | UNVERIFIED | Anthropic changelog or release notes |
| `--system-prompt` flag replaces the system prompt | UNVERIFIED | code.claude.com CLI reference |
| An env var (heard as "Claude Code simple equals one") strips all prompts incl. tool prompts; Boris calls it undocumented | UNVERIFIED, exact name unknown | Claude Code docs or source; captions may have garbled the name |
| Opus 5 scored about 30% on ARC-AGI-3 | UNVERIFIED | ARC Prize leaderboard |
| Bun rewritten from Zig to Rust in 11 days via one dynamic workflow, now in production in Claude Code | UNVERIFIED | Bun or Anthropic engineering post |
| Prompt-injection classifier built on interpretability work ("Crystal's" in captions, likely a mis-transcribed name) | UNVERIFIED | Anthropic research / safety post |
| Three layers (aligned model, injection classifier, auto mode classifier) mean they "cannot demonstrate prompt injection anymore" | UNVERIFIED, strong claim | Anthropic system card for Opus 5 |
| Swift rewrite of the desktop app running 14-15 days, guessed "thousands, tens of thousands" of agents | Boris's own guess, not a measurement | n/a |
