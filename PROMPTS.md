# PROMPTS.md — AI Usage Log

This file is the record of AI use on this codebase. At the end of every
agent session, direct the agent to write the session log with this prompt:

> Append a session log to PROMPTS.md at the repo root, under today's date,
> newest entry at the top. Record every prompt I gave you this session, in
> order, including any corrections. End the entry with a short summary:
> the outcome, any places where I deviated from a recommended answer or
> asked follow-up questions, and anything that went sideways.

Two rules:

- Entries are added only by that prompt, never unprompted.
- New entries go at the top. Never rewrite or delete an old entry — the
  log is part of your work, and an honest log of a session that went
  sideways is worth more than a tidy one.

Each entry has this shape:

    ## YYYY-MM-DD — <one-line summary>

    ### Prompts
    1. ...

    ### Summary
    - **Outcome:** what was built and what was kept
    - **Deviations:** recommendations overridden, follow-up questions asked
    - **Sideways:** failures, wrong turns, and how they were caught

---

## 2026-12-07 — Implementation plan from the PRD

### Prompts
1. `/prd-to-plan`. Asked Claude to break `prd/buff-shop.md` into a phased
   implementation plan of vertical slices.
2. `I'd like to seed data as we go through the project. The bulk of it can be
   done in 14 if we need to, but I'll need some seeded data to test features
   as we go. We can use factory-boy if that will make it easier. Also, yes
   please combine phases 2-3 and 4-5.`
3. `That is fine`: accepted the two additions Claude flagged.
4. `Thank you, Claude! Please updates PROMPTS.md`

### Summary
- **Outcome:** Wrote `plans/buff-shop.md`. It has 12 phases covering all 71
  user stories, and a header of architectural decisions: five apps, URL
  layout, models, auth rules, and a seed command. No application code has
  been written yet. The next step is Phase 1, the project skeleton and
  accounts.
- **Deviations:** Claude first proposed 14 phases with all seed data in the
  last phase. I changed that so the seed command grows phase by phase, using
  factory_boy factories that the tests share, and is finished to the full PRD
  spec in the final phase. I also asked to merge catalog browse with
  search/filter, and the basic cart with HTMX quantity editing. Claude added
  two things the PRD doesn't spell out, and I accepted both: staff can't
  disable their own account, and the QR code is built in Phase 5 but can't be
  scanned until the pickup page exists in Phase 8.
- **Sideways:** Nothing major. The PRD wasn't in the conversation after
  `/clear`, so Claude found it in `prd/` without asking. The repo has no
  Django code yet, so Phase 1 includes setting up the project.

---

## 2026-12-07 — Design grilling session and PRD for Buff Shop

### Prompts
1. `/grill-me @project-idea.md`. Asked Claude to interview me about every
   part of the plan, one question at a time, assuming I'm a beginner, with
   options and a recommendation for each.
2. `a`: Q1, AI chatbot scope → leave it out for now; add it later if time allows.
3. `a`: Q2, admin dashboard → our own dashboard at `/admin/...`; Django's
   built-in admin moves to a hidden address.
4. `a`: Q3, roles → Django's `is_staff` flag, on a custom User model.
5. `a`: Q4, cart storage → a `CartItem` table linked straight to the user.
6. `a`: Q5, stock deduction → only at checkout, in one all-or-nothing
   transaction with conditional updates.
7. `a`: Q6, cancellation → admins only, before pickup; stock is restored
   automatically; a cancelled order is final.
8. `a`: Q7, status flow → forward only; `Picked Up` is reachable only through
   code verification while the order is `Ready for Pick Up`.
9. `a`: Q8, passcode → 8 characters from an easy-to-read alphabet, made with
   `secrets`, unique, and not sensitive to case or dashes.
10. `a`: Q9, QR scanning → the QR holds a link to the admin pickup page,
    scanned with the tablet's camera app.
11. `a`: Q10, categories → a `Category` table admins manage; a category that
    still has products can't be deleted.
12. `a`: Q11, product images → optional upload, with a placeholder when
    there's none.
13. `a`: Q12, reminders → an alert bar on every admin page, refreshed by HTMX
    every ~30s; "new" means still `Placed`.
14. `a`: Q13, stock display → three badges; sold-out items stay visible with
    "Add to cart" turned off.
15. `a`: Q14, product deletion → archive with `is_active`; a true delete only
    for products that were never ordered.
16. `Let's go with your rec`: Q15, user testing → an automated end-to-end
    journey test with Django's test client, plus a manual README checklist.
17. `a`: Q16, registration → username, unique email, first and last name, and
    password entered twice; no email verification.
18. `a, and your defaults are great`: Q17, deployment → local only but ready
    to deploy (`.env` + `.env.example`). Also accepted the defaults: search on
    name and description, `BS-0042` order numbers, Decimal USD prices, HTMX
    cart updates.
19. `/to-prd`. Asked Claude to turn the conversation into a PRD in `prd/`.
20. `Thank you, Claude! This is perfect. Please update PROMPTS.md`

### Summary
- **Outcome:** Settled 17 design decisions plus 4 defaults through a
  one-question-at-a-time interview. Wrote `prd/buff-shop.md` with the problem
  statement, solution, 71 user stories, implementation decisions, out-of-scope
  list and further notes. No application code has been written yet; the next
  step is `/prd-to-plan`.
- **Deviations:** None. I accepted Claude's recommended option on every
  question (Q15 included the suggested README checklist) and accepted the
  proposed defaults. Claude made two choices in the PRD on its own: the
  five-app layout (accounts, catalog, cart, orders, dashboard), marked as open
  to change during planning, and a management command for seed data.
- **Sideways:** Mostly smooth. The repo was nearly empty (CLAUDE.md and
  README.md were blank), so Claude checked the files first and then asked
  every question directly. The first attempt to write this log entry failed
  because PROMPTS.md uses Windows (CRLF) line endings; Claude appended it with
  matching line endings instead.
