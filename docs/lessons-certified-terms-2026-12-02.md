# Lessons-Learned Codification — Certified Terms (2026-12-02)

**Dual form.** This document is the human-readable rendering of `src/ontos/data/lessons-terms.json`; the JSON is the source of truth and this rendering is generated from it — the pair is verified consistent (65/65 terms, names matching) at commit time. In Ontos terms: these are CERTIFIED terms (certifier David, 2026-12-02), served with their provenance preserved.

**Certification.** Certified by David, 2026-12-02 — *"i certify the terms, no push back."* All 62 terms certified: no disputes, no drops. This certification is the `certify` step of the organizational-cognition loop (collect → certify → analyze → improve → measure): the LLM proposed the terms in the source draft; David certified them; only certified terms are served.

**Source draft:** `~/workspace/tablex/lessons-codification-2026-12-02.md` (proposal artifact, sha256 `4a54d060588a9fea5ec35f6506f921169844eeb2f58f79a54830e61489a83877`).

**Governing principle.** *A lesson isn't codified until there's a check that fails without it.*

**Certification notes.** Certification resolves term 58's CLAIMED provenance into policy, and certifies terms 15, 17 and 40 with their read-only production-surface check flags in front of him. Each term below keeps its *original* provenance and its codification status (CODIFIED / PROSE-ONLY / FOLKLORE): certification records David's ruling, it does not rewrite the evidence. Building each term's mechanical check is follow-on work (top 5 first: terms 9, 24, 21, 25, 19).

**Provenance key** (per `tablex-new-direction-2026-11-09.md`): **CERTIFIED** = David stated it as a rule himself. **OBSERVED** = a single recorded incident taught it. **INFERRED** = the agent generalized from incidents. **CLAIMED** = proposed by the agent, never ruled — superseded for term 58 by the 2026-12-02 certification.

---

## The certified terms

### 1. file-verification-manifest
- **Definition:** Every job that creates or edits files ends by re-reading each file from its final location and reporting path + bytes + sha256; a completion claim without the manifest is not a completion.
- **Provenance:** CERTIFIED — David's ruling 2026-11-09 ("we cant have ghost or missing files in a build"), after the Phillip-demo lane reported files "staged" that were never written; AGENTS.md + MEMORY.md.
- **Status:** CODIFIED — rule in AGENTS.md; mechanism: the manifest is a required section of every completion report, and a claim lacking it is rejected as incomplete.
- **Check:** (existing) manifest presence + spot re-read at coordinator intake.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 2. lane-exit-contract
- **Definition:** A lane is not done while its worktree is dirty or its HEAD is unreachable from origin; the only other exit is an explicit DISCARD with reason, recorded.
- **Provenance:** CERTIFIED — David approved 2026-11-16 (issue #932 in dmaynor/tablex, the flagged-worktree class); AGENTS.md.
- **Status:** CODIFIED — rule in AGENTS.md; mechanism: `lanebox finish` PASS/FAIL on build-1, plus the daily `build1-retention.py` audit flagging dirty/unpushed trees by name.
- **Check:** (existing) lanebox finish gate + retention cron.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 3. github-reality-rule
- **Definition:** If it is not committed AND pushed to its project's GitHub home, it is not real; a dirty or unpushed worktree is a defect, and work is deployed/consumed from the checked-in state, never from a live edit that bypasses git.
- **Provenance:** CERTIFIED — David 2026-12-02, after the Dreamland Scope Game Center wiring lived only in a Mac working tree from 2026-11-15 to 2026-12-02; MEMORY.md + AGENTS.md enforcement entry.
- **Status:** CODIFIED — mechanism: standing cross-project divergence check (this VM, build-1, rax-1-clean) + the lane-exit contract generalized to all projects.
- **Check:** (existing) divergence sweep alarms on uncommitted/unpushed/load-bearing-untracked state.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 4. git-home-for-relied-on-things
- **Definition:** Everything relied on gets exactly one GitHub home; the trigger is integral-ness (a doc/config/note that becomes load-bearing gets checked in), tracking is transitive across references, and closure is re-checked as versions move. Secret values never enter git.
- **Provenance:** CERTIFIED — David's ruling 2026-11-22 with POC amendment, integral clause and reference-closure clause 2026-11-26, currency clause 2026-11-26; AGENTS.md.
- **Status:** PROSE-ONLY — written in full in AGENTS.md; no scanner yet walks tracked artifacts' references for untracked targets.
- **Proposed check:** a reference-closure scanner in the divergence sweep: extract file/path references from tracked docs and build journals, fail on any target that is untracked and load-bearing.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 5. substantive-stinky-clock
- **Definition:** Issue staleness is measured from last *substantive* activity (comments, cross-references, linked PRs, title/body edits); label-only changes — including bulk label passes — never reset the clock, and `updatedAt` is never the staleness source.
- **Provenance:** CERTIFIED — Cheddar refinement (a), David approved 2026-11-09; the old rule had masked the Oct 20 cluster by 5 days via the 2026-11-03 bulk label pass; AGENTS.md Cheddar entry.
- **Status:** CODIFIED — mechanism: pre-staged `~/workspace/cheddar-stinky.py`, wired into the daily standup cron.
- **Check:** (existing) cheddar-stinky.py output in every standup brief.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 6. orphan-prevention-at-creation
- **Definition:** Every dmaynor/tablex issue carries exactly one parent label (`parent/platform-finishout`, `parent/ux-program`, `parent/design-backlog`) from the moment it is filed; a parentless issue is a defect in the record, flagged `cheddar/orphan`, not a backlog category.
- **Provenance:** CERTIFIED — Cheddar Option A (David 2026-11-03) + refinement (c) (David 2026-11-09); AGENTS.md.
- **Status:** CODIFIED — mechanism: repo issue templates with a required parent choice + `.github/workflows/cheddar-parent-check.yml` (PR #743 in dmaynor/tablex) + the standup Orphans section as backstop (NONE every day checked, Days 24–29).
- **Check:** (existing) parent-check workflow on issue open + standup backstop.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 7. parked-requires-reason-and-revisit
- **Definition:** A `cheddar/parked` issue is deliberately frozen, never forgotten: it must carry a comment stating the reason and a revisit date, is excluded from stinky, and parking an individual issue is David's call.
- **Provenance:** CERTIFIED — Cheddar refinement (b), David 2026-11-09; AGENTS.md. Live instance: issue #600 (self-service signup), parked 2026-11-18 with reason + 2026-12-31 backstop, re-verified in every standup since.
- **Status:** CODIFIED — mechanism: the label + the standup Parked section, which re-reads the parking comment each run and flags a missing reason/revisit as a record defect.
- **Check:** (existing) standup Parked section verification.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 8. prod-ready-counts-are-mechanical
- **Definition:** Prod-ready Cheddar counts (resolved / active / stinky) are computed from checklist.json at standup time and reconciled against the HTML data-cheddar attributes and the your_files mirror hash — never hand-carried from a previous brief.
- **Provenance:** CERTIFIED — Cheddar refinement (e), David 2026-11-09; AGENTS.md. Counts have held at 114/72/4 of 190, sources agreeing, through Day 29.
- **Status:** CODIFIED — mechanism: pre-staged `~/workspace/cheddar-prodready-count.py --mirror`.
- **Check:** (existing) the count script's three-way reconciliation.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 9. brief-fields-live-on-the-board-entry
- **Definition:** A Cheddar field that lives only in dispatch prose is lost; `supports_upper_layer` and `upward_feedback` must be carried on the status-board entry itself, where the lint reads them, or the brief is non-compliant by construction.
- **Provenance:** INFERRED — from 29 days of standup brief-compliance sections: non-compliance has sat between 46/46 and 65/66 active entries since the lint began (only `sprint-796` compliant), and the recorded cause is that the fields live in dispatch texts, not board phase lines (memory 2026-11-09). The lint exists (Cheddar refinement (d), David 2026-11-09); the *lesson* — fields must live where the check reads — was never written as a rule.
- **Status:** FOLKLORE — practiced by exactly one entry; the failure is reported daily and backfilled never.
- **Proposed check:** `status.py set` refuses to create/activate an entry lacking both fields (or the dispatch path writes them onto the entry at spawn), so `cheddar-brief-lint.py --board` can only pass. Plus a one-time mechanical backfill of the ~60 active entries from their dispatch texts. **(Escalated — see closing notes: this changes the board writer's contract.)**
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: INFERRED).

### 10. stale-board-refresh-on-sight
- **Definition:** Whoever notices a stale board entry refreshes it from current live evidence at that moment; anything genuinely unverifiable is written as the specific unknown with its reason. "Stale = unknown" is a report about the entry, never a resting state.
- **Provenance:** CERTIFIED — David 2026-11-09 20:56 ET ("Why do you report stale boards and not just refresh them when you come across them"), after the phillip-demo entry sat stale ~1h across six status reports; AGENTS.md + MEMORY.md.
- **Status:** CODIFIED — mechanism: `status.py show` STALE flag as detector + the refresh protocol in `~/workspace/status/README.md`; standup briefs carry the stale list daily.
- **Check:** (existing) STALE flagging + standup Stinky section (b).
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 11. two-generation-build-retention
- **Definition:** On build machines, per project, keep exactly two tree generations — the one running and the one building; older trees are cleared only through the standing gates (clean tree, HEAD reachable from origin), and failures are flagged by name, never forced.
- **Provenance:** CERTIFIED — David 2026-11-02; blind spot found and fixed 2026-11-27 (antislop per-round gate images, ~9.8 GB, invisible to the audit); AGENTS.md.
- **Status:** CODIFIED — mechanism: `~/workspace/build1-retention.py` + daily cron `build-1-retention-check` in enforce mode.
- **Check:** (existing) retention audit/enforce run.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 12. tmpdir-on-disk
- **Definition:** This VM's /tmp is a 512 MB tmpfs that sits at 100%; test lanes run with TMPDIR pointed at disk, scratch lives outside the worktree, and a lane's TMPDIR is never deleted while its run may be in flight.
- **Provenance:** OBSERVED — 2026-10-27 remedy Slice 3 run: default-TMPDIR lanes failed with `sqlite3: database or disk is full` that looked like mass test breakage; deleting a live lane's TMPDIR produced a phantom "6 failed / 156 errors" for a lane that was actually 282 passed; AGENTS.md.
- **Status:** CODIFIED — mechanism: `lanebox run` pins TMPDIR to the lane's scratch dir outside the tree (build-1); AGENTS.md carries the rule for VM lanes.
- **Check:** (existing) lanebox scratch pinning.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 13. proof-artifacts-not-only-in-tmp
- **Definition:** Session artifacts for in-flight proof work (browser storage states, captured evidence) never live only in /tmp; a /tmp wipe mid-run destroys the proof, not just scratch.
- **Provenance:** OBSERVED — 2026-11-02: a /tmp wipe destroyed the dmaynor Playwright storage state and blocked checklist steps 4–5 of the 0.2.0 gate; daily note 2026-11-02. Generalizes term 12 from test lanes to proof artifacts; never written into AGENTS.md.
- **Status:** FOLKLORE.
- **Proposed check:** proof/gate runbooks name a disk-backed artifact dir; a pre-flight step in gate briefs asserts the session-state path is outside /tmp.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 14. version-is-identity
- **Definition:** A version number is an artifact's identity; a respin gets a NEW version number, never a replaced payload under the same tag.
- **Provenance:** OBSERVED — 2026-10-20 TableX: the 0.1.10-13 respin swapped the .deb under the same tag; the target sat in dpkg failed-config with the original payload unpacked, and the fix only landed as 0.1.10-14; AGENTS.md.
- **Status:** PROSE-ONLY — rule in AGENTS.md; nothing mechanically prevents publishing different bytes under an existing version.
- **Proposed check:** the release lane records sha256 per version in the release record and the build gate fails if a version string is reused with different bytes.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 15. served-bytes-verification
- **Definition:** After any deploy or upgrade, verify the served surface and the running process — process start time and served bytes — not package state, dpkg status, or a health 200.
- **Provenance:** OBSERVED — 2026-11-02 comms-practice 1.0.0-3: postinst ran only `systemctl start`, new code sat on disk while the old process kept serving; the theme acceptance walk caught it by checking served bytes; AGENTS.md.
- **Status:** PROSE-ONLY — rule in AGENTS.md; acceptance walks apply it by discipline.
- **Proposed check:** a post-upgrade acceptance script asserting (a) service process start time is after package install time and (b) a served-surface hash matches the shipped artifact. **(Escalated — see closing notes: this check reads production surfaces.)**
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 16. postinst-restarts-active-unit
- **Definition:** A satellite package's postinst must restart an already-active unit on configure; `systemctl start` alone silently keeps the old process serving.
- **Provenance:** OBSERVED — same 2026-11-02 incident as term 15; fixed in comms-practice 1.0.0-4 and talk-capture 2.0.0-2; AGENTS.md.
- **Status:** PROSE-ONLY — fixed in the known packages; no lint stops the next package from repeating it.
- **Proposed check:** a package-build lint that fails any satellite .deb whose postinst lacks a restart-if-active path.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 17. restart-requires-release-sha-change
- **Definition:** A restart lever's 202 + a healthy poll is not proof a container was replaced; a restart is only proven when `/ready`'s release_sha actually changes to the expected build.
- **Provenance:** OBSERVED — 2026-10-18 CrisisSim: restart run #3 answered 202 and polled healthy against the still-running OLD instance; run #4 flipped it, observed live via the release_sha transition; AGENTS.md. Corollary in AGENTS.md: Cloudflare Containers expose no dashboard/wrangler restart for a running instance at all (verified 2026-10-17).
- **Status:** PROSE-ONLY — rule in AGENTS.md; the before/after sha comparison is done by hand.
- **Proposed check:** the restart runbook captures release_sha before dispatch and fails the run unless the after-value equals the expected build's sha. **(Escalated — reads a production-adjacent surface; see closing notes.)**
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 18. no-build-skew
- **Definition:** Versioning means alignment: a release is not done when production flips but when EVERY install reads the new release_sha; drift is a defect alarmed by name, not discovered by accident.
- **Provenance:** CERTIFIED — David 2026-10-27 ("part of the use of versioning was to keep everything aligned and no version drift"); MEMORY.md. Live practice: fleet alignment 5/5 PASS recorded for 0.2.1-1 (2026-11-09).
- **Status:** CODIFIED — mechanism: the standing drift check against `~/workspace/status/fleet-release-reference.json`.
- **Check:** (existing) fleet drift check.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 19. transfer-never-via-wrapper-stdin
- **Definition:** Never pipe file contents through the tunnel wrappers' stdin — the host-key probe consumes it and files arrive empty or mangled; transfer via the scp twins (txscp.sh / bscp.sh) or base64-in-argument chunks, and verify byte counts/hashes before testing.
- **Provenance:** OBSERVED — found independently by two workers 2026-10-29; verified again 2026-10-30 (0-byte files on tablex-1, caught by the staged-hash gate); txscp.sh created 2026-11-10 after the What's New lane burned ~50 min; bscp.sh created 2026-11-10 after a hand-pasted base64 transfer arrived mangled; AGENTS.md (three entries).
- **Status:** PROSE-ONLY — the scp twins exist as the sanctioned path, but nothing blocks the stdin path; it is re-learned by new lanes.
- **Proposed check:** lane briefs name the transfer tool; the staged-hash gate (assemble → sha256 → compare) is a required step in any transfer runbook, as it was when it caught the 0-byte files.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 20. fingerprint-mismatch-is-not-a-key-change
- **Definition:** A wrapper "HOST KEY FINGERPRINT MISMATCH" with an empty fingerprint means the probe never connected (tunnel setup failure), not that a key changed; consumers retry whole calls, and no key-change conclusion is drawn without a manual probe.
- **Provenance:** OBSERVED — RCA 2026-11-04 (Talk Capture pickup stall): wrappers probe with a throwaway known-hosts file and swallow probe errors; ~2 of 12 tunnel attempts failed setup; AGENTS.md. Reinforced by repeated build-1 repin-abort notes in the November daily logs.
- **Status:** PROSE-ONLY — rule in AGENTS.md; wrappers still emit the misleading error text.
- **Proposed check:** patch the wrappers to distinguish "probe never connected" (no kh file / no fingerprint) from "fingerprint differs," and print the two cases differently.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 21. transcribed-value-unverified-until-accepted
- **Definition:** A value transcribed from a UI field, screenshot, or console is unverified until the destination system accepts it; length + sha256 cross-checks at each hop localize transcription breaks, and the destination's own differential response is the ground-truth test.
- **Provenance:** OBSERVED — three instances of one class: the Authentik client secret silently truncated to exactly 100 of 128 chars (2026-10-28, grid SSO, AGENTS.md); the Google Workspace TXT token with 3 wrong look-alike glyphs transcribed from a screenshot (2026-11-02, daily note); the DKIM TXT typo "kl" vs "IK" at char ~103 (2026-11-03). Checking that a record *exists* is not checking that it is *right*.
- **Status:** PROSE-ONLY — the credential instance is in AGENTS.md; the general form (any transcribed value: tokens, DNS records, codes) lives across daily notes.
- **Proposed check:** any hand-off of a transcribed value carries its length + sha256 computed at the source; the receiving step compares before use, and "verified" is only recorded after destination acceptance.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 22. rendered-page-is-the-verdict
- **Definition:** For a visual surface, byte-identity of the served HTML is not live proof; the rendered page (or at minimum a check of the headers/policies governing its assets) is the verdict.
- **Provenance:** OBSERVED — 2026-11-03: tablex.tech was confirmed "live" on served-byte identity + title + 200s while rendering completely unstyled, because the vhost CSP (`default-src 'none'; style-src 'unsafe-inline'`) refused the stylesheet that itself served 200; fixed via PR #603 in dmaynor/tablex; daily note 2026-11-03. Same proxy-verification class as term 15, distinct surface.
- **Status:** FOLKLORE — recorded as a "durable lesson" in the daily note; not in AGENTS.md as a rule.
- **Proposed check:** site/visual acceptance steps require a rendered screenshot (or CSP-vs-asset audit) in the evidence set; byte-identity alone cannot close a visual acceptance.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 23. verify-the-exact-seat
- **Definition:** Verify the exact artifact, seat, and surface the user will touch — the participant seat in the user's own org, the served page at the user's width, the build the user will open — not a neighbor of it.
- **Provenance:** INFERRED — practiced across the program: the participant seat built and walked as the seat itself (2026-11-05, verified live through SSO with 6 clean admin 403 spot-checks); David's phone-width walks filing #962/#1039 from the exact device class he uses; the self-refinement loop (capture the ask, check the exact artifact and seat, verdict SAME/NOT SAME) exists as a custom skill, and live-state verification as another — but no standing rule states the general form.
- **Status:** PROSE-ONLY — housed in custom skills (`self_refinement`, `verify_live_state_before_status`), not in AGENTS.md, and no gate requires naming the seat in an acceptance step.
- **Proposed check:** every acceptance step in a brief names the seat + surface + artifact it will verify; a brief whose acceptance names a neighbor surface fails brief review.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: INFERRED).

### 24. fix-is-not-acceptance
- **Definition:** A merged fix does not close a user-facing issue; the issue closes on the user's walk verdict. A fix on staging with the issue held open is the correct intermediate state, not a delay.
- **Provenance:** INFERRED — practiced consistently: #1039's fix merged to staging via PR #1042 (2026-12-02) and the issue deliberately stayed open pending David's staging walk; #962 stayed open through the 2026-11-30 walk because no explicit stop-6 pass was given; David's own correction 2026-11-15 that the "less overwhelming" judge is David himself, settled by his daily walk (MEMORY.md). Never stated as a general rule.
- **Status:** FOLKLORE.
- **Proposed check:** user-facing issues carry an AWAITING-WALK state in the standup until a walk verdict comment lands; the standup's Yesterday section may not list a fix as "closed" on merge evidence alone.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: INFERRED).

### 25. completion-claim-is-a-claim
- **Definition:** A completion claim — a lane's, a verifier's, or the coordinator's own — is a claim, not a result: before anything closes, re-derive the load-bearing numbers from a clean state and check the evidence against the acceptance bar, including the lived-session bar.
- **Provenance:** CERTIFIED — David 2026-11-27 20:33 ET ("If you hit a point where it seems done, don't accept that"), generalizing the antislop pattern to all work including the coordinator's own merges; MEMORY.md + daily note 2026-11-27.
- **Status:** PROSE-ONLY — stated as a standing rule in MEMORY.md; applied by dispatching independent verification lanes (e.g. lane 20 re-derivation, 2026-11-28) by judgment, not by gate.
- **Proposed check:** closures above a named weight (merges to testing/main, release flips, gate verdicts) require an independent re-derivation step in the closing report — fresh clone / clean state named, numbers recomputed, not quoted.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 26. never-state-a-verdict-before-the-result
- **Definition:** Never state a suite or run verdict before the completion result has been read; an in-flight run has no verdict.
- **Provenance:** OBSERVED — 2026-11-03: a "137-test regression subset OK" claim was stated before the result landed and was wrong (136/137, one pre-existing environmental failure, proven on unmodified main); correction recorded on the PR and in the daily note.
- **Status:** FOLKLORE.
- **Proposed check:** reports quote the run's terminal line (pass/fail counts + run id) for any verdict; a verdict without a terminal-line citation is returned for evidence.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 27. primary-data-over-hand-tallies
- **Definition:** Hand-written tallies and summary headlines are not primary data; the manifest/grid/record are. A discrepancy is resolved by recounting against the primary artifact, never by editing the artifact to match the headline.
- **Provenance:** OBSERVED — 2026-11-05: a coordinator-flagged "error" in a results book was refuted by recount against the bundle manifest; the one-cell error lived in the hand-written ANALYSIS.md headlines and in the re-derivation that had trusted them; daily note 2026-11-05.
- **Status:** FOLKLORE.
- **Proposed check:** any number quoted in a report names its primary source (manifest, grid, sealed record); corrections flow from the primary source outward, and the correction records which artifact was wrong.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 28. gates-verdict-requires-head-sha
- **Definition:** Never trust a train/gate verdict without its HEAD_SHA line matching the claimed head; prefer fresh clones for load-bearing gates, because a shared gates-runner clone can silently gate a stale tree and return all-PASS against it.
- **Provenance:** OBSERVED — 2026-11-28, #47 close-out in dmaynor/rax: rax-1's gates-runner clone was stuck at an ancient head (d8ea8ca) by a .pyc collision and returned all-PASS verdicts against the stale tree; the HEAD_SHA check caught it; AGENTS.md.
- **Status:** CODIFIED — mechanism: the HEAD_SHA comparison at verdict intake; verdicts from that runner between the .pyc regeneration and 2026-11-28 are recorded as suspect in AGENTS.md.
- **Check:** (existing) HEAD_SHA match required before a verdict is reported.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 29. review-before-merge-detection-layer
- **Definition:** Read every review on the current head — Copilot's and humans' — and disposition each comment before merge or gate dispatch; re-read after any push. Bugs are caught BEFORE CI, at review, while the work is small; a defect first surfaced by a red CI run is a detection-layer miss and is noted as such.
- **Provenance:** CERTIFIED — David's ruling 2026-11-10, out of the Copilot review trial (PR #836's comments caught the fix's own defect before any CI cycle; PR #834's caught a substring-match status check); AGENTS.md, including the review-effort policy (Balanced ordinarily, Max for major revisions).
- **Status:** PROSE-ONLY — standing lane-brief boilerplate; nothing mechanically blocks a merge on an undispositioned review.
- **Proposed check:** the merge step in lane briefs requires a review-disposition line per comment on the current head; the coordinator's merge intake rejects a PR whose latest head has unread reviews.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 30. staging-autoflow-promotion-by-conversation
- **Definition:** Finished work flows to staging automatically once green and review-dispositioned; staging → main is never automatic — it requires a direct conversation with David, and before that conversation the candidate simmers on the rig under the test tools.
- **Provenance:** CERTIFIED — David's ruling 2026-11-17; AGENTS.md merge rules. (Protected staging+main branches — PR, strict up-to-date, green required checks, enforce_admins — are David's order applied 2026-11-02, MEMORY.md.)
- **Status:** PROSE-ONLY — branch protection mechanically enforces the PR/green half; the simmer + conversation half is discipline.
- **Proposed check:** promotion briefs must cite the simmer evidence (rig run against the staging candidate) before the promotion conversation is opened.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 31. dont-hold-fixes
- **Definition:** A merged fix ships; holding a completed fix as an open decision is the failure. Default is build the release and deploy it, verified live; a fix waits only when David explicitly says to hold it.
- **Provenance:** CERTIFIED — David 2026-11-07 ("Ship fix. In future don't hold fixes. Unless told."); MEMORY.md. Companion: PUSH-IMMEDIATELY (David 2026-10-28) — finished work never sits in a local worktree; fix → push → PR as one motion.
- **Status:** PROSE-ONLY — no mechanism distinguishes a held fix from a queued one.
- **Proposed check:** the standup lists any merged-to-staging fix older than one cycle that has not shipped, by name, as a hold requiring David's explicit word or release.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 32. pre-staged-generic-tools
- **Definition:** Recurring and unattended jobs use pre-staged generic parameterized tools, never per-run generated executables; per-run values are recorded as DATA in the run's sealed record, and a genuinely new access shape becomes a new generic tool.
- **Provenance:** CERTIFIED — David's ruling 2026-11-07 ("constant improving means one-off will be rule of day"), after Card 3's per-run pod helpers drew an approval card mid-run and parked an H100 pod ~3h at ~$12 idle; AGENTS.md.
- **Status:** PROSE-ONLY — the pattern and the staged wrappers exist; a job author can still write a heredoc executable and only learns at the card.
- **Proposed check:** a lint over cron job bodies for heredoc-generated executables (write + chmod + run of a fresh script) run when a job is created or amended.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 33. approval-card-hygiene
- **Definition:** Approval cards key on the exact composite command shape and, separately, on destination: one command per exec call in unattended jobs, reuse shapes the job has already run, and never improvise around a card — name the shape that drew it so it can be pre-staged before the next run.
- **Provenance:** OBSERVED — Card 4's fatal card (2026-11-08) was two individually-approved commands batched into one exec; David 2026-11-08: "We can't have this happen every day." AGENTS.md; written into the brawl job's body as APPROVAL-CARD HYGIENE.
- **Status:** PROSE-ONLY — carried in job bodies; no checker.
- **Proposed check:** fold into term 32's job-body lint: flag multi-command execs and novel shapes in unattended job definitions.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 34. pod-access-constant-identity
- **Definition:** Unattended pod access goes only through a constant identity — pods reverse-tunnel to park-1 at a fixed slot, reached via the pre-staged relay wrappers; there is no fallback to the pod's public IP, because a fresh destination address draws an egress card every run while the pod bills.
- **Provenance:** OBSERVED — Card 4 re-run (2026-11-08) followed the hygiene rules exactly and still drew a destination-keyed card; resolved same morning by the park-1 relay, validated end-to-end twice with zero cards; AGENTS.md. Companion: the GPU dead-man rule (David 2026-11-07) — a pod never bills idle behind an unanswered card; `gpu-pod-card-deadman` cron terminates at >10 min.
- **Status:** CODIFIED — mechanism: `podrelay.sh`/`podrelay-scp.sh` as the only path (podssh/podscp retired for pod access), tunnel-not-up-in-10-min = terminate + report, plus the dead-man cron.
- **Check:** (existing) relay-only path + dead-man cron.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 35. permissions-list-is-sole-authority
- **Definition:** The permissions system is the only authority on what is pending; an empty pending list means nothing is blocking, whatever any other surface suggests.
- **Provenance:** OBSERVED — the 2026-11-07 false-positive dead-man kill, where a pod was terminated on a stale belief that a card was pending; MEMORY.md.
- **Status:** PROSE-ONLY.
- **Proposed check:** any automation that acts on "a card is pending" must cite a same-cycle `list_pending` read in its run record.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 36. automation-needs-no-per-run-approval
- **Definition:** A design whose run needs David's approval tap is invalid, however small the tap; one-time provisioning at setup is setup, not a run dependency. Unattended automation is cloud-only — nothing unattended may depend on his home machines being awake.
- **Provenance:** CERTIFIED — David 2026-11-08 ("We can't have the process rest on me approving it, that invalidates the whole automated run concept"; "It's gotta all be in cloud."); MEMORY.md.
- **Status:** PROSE-ONLY.
- **Proposed check:** new cron/hook proposals carry a "run dependencies" line; any per-run human action listed there fails design review.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 37. constant-improvement-doctrine
- **Definition:** A fix becomes the standing rule, not a one-off: when a recurring job's friction gets fixed, the fix is generalized into the job's instructions and AGENTS.md the same day.
- **Provenance:** CERTIFIED — David 2026-11-07 ("You are tasked with constant improving which means one off will be rule of day"); MEMORY.md + AGENTS.md.
- **Status:** PROSE-ONLY — this draft is itself an application of the doctrine; compliance is by habit.
- **Proposed check:** fix-lane completion reports name where the generalized rule was written (file + section); a fix with no generalization target named is incomplete.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 38. runner-verification-must-execute
- **Definition:** Provisioning verification must EXECUTE each toolchain — start the interpreter, load its library, import stdlib — because a file-existence verify certifies hollow installs; and a pre-job integrity check runs before every job, with one self-heal attempt, else the runner leaves service and the job fails with the distinct infrastructure signature.
- **Provenance:** OBSERVED — 2026-11-09: build-2 passed `--verify` 19/19 while carrying a hollow Python toolcache that failed jobs at setup-python (issue #716/#750 reds were runner-caused); corrected the same evening by the repair-lane sweep (at-rest caches were never statically broken — the loader error is a job-time transient), and David's pre-job check addition; AGENTS.md.
- **Status:** CODIFIED — mechanism: execution-based verify in `setup-build-server.sh`, hash-pinned golden toolcache seed at /opt/toolcache-seed/, pre-job integrity checker as a pre-staged fleet tool, proven by a planted hollow-cache variant.
- **Check:** (existing) execution verify + pre-job hook.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 39. gh-on-every-build-machine
- **Definition:** The GitHub CLI is base provisioning for any machine brought up for test/build/runner duty, on the default PATH, and baked into the blueprint — a bring-up checklist item, never an afterthought.
- **Provenance:** CERTIFIED — David's ruling 2026-11-07, after the staging sentinel's report job failed twice with `gh: command not found` on a build-1 runner; AGENTS.md.
- **Status:** CODIFIED — mechanism: `~/workspace/build-1-ondemand/setup-build-server.sh` provisions to parity and self-verifies (`--verify` all-pass before snapshot).
- **Check:** (existing) setup script verify.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 40. cert-san-verification-per-hostname
- **Definition:** After any certificate issuance, verify the served SANs per hostname (`openssl s_client -servername`), not just HTTPS 200; keep app vhosts split per certificate lineage, because certbot --nginx rewrites a shared block's ssl_certificate to the newest lineage; never write backup files into sites-enabled/.
- **Provenance:** OBSERVED — 2026-10-19, tablex-1: one shared block left the crisissim names presenting the wrong certificate (valid chain, wrong SANs — pages "worked" in checks that didn't validate the name); AGENTS.md.
- **Status:** PROSE-ONLY — applied by hand in cert work (e.g. the 2026-11-03 per-hostname SAN sweep that cleared the Ron cert question).
- **Proposed check:** a post-issuance script that sweeps every served hostname and diffs presented SANs against the expected set. **(Escalated — reads production TLS surfaces; see closing notes.)**
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 41. zone-existence-is-not-delegation
- **Definition:** A DNS zone existing at a provider does not mean the domain delegates there; check NS delegation before reading any zone as truth.
- **Provenance:** OBSERVED — 2026-11-04: erratasec.com was reported as having no MX from its stale DigitalOcean shadow zone while its live GoDaddy delegation carried full M365 records; live NS check across 93 names found 32 DO / 58 GoDaddy / 2 Cloudflare; daily note 2026-11-04.
- **Status:** FOLKLORE.
- **Proposed check:** any DNS finding in a report cites the delegation (NS) lookup it rests on; zone reads without a delegation check are returned as unverified.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 42. sso-walk-vantage
- **Definition:** A client-side walk failure from this VM is a vantage defect until the server-side record says otherwise — this VM's egress has a convicted response-dropping address family; check the on-box flow logs before suspecting SSO. Corollary: a curl flow-executor POST with no Referer producing a Django CSRF 500 is a client artifact, not an SSO failure.
- **Provenance:** OBSERVED — proven 2026-11-15 (What's New signed-in walk completed end-to-end server-side while the VM client died with IncompleteRead); AGENTS.md.
- **Status:** PROSE-ONLY.
- **Proposed check:** walk-failure reports must cite the server-side flow record (or state it was unreachable) before an SSO defect may be claimed.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 43. required-contexts-bind-to-reporting-app
- **Definition:** Required check contexts bind to the app that has always reported them (GitHub Actions); applicability statuses posted by a user token show green in the rollup but do not satisfy merge policy, and check runs cannot be created by a user token at all.
- **Provenance:** OBSERVED — 2026-11-03, issue #585 in dmaynor/tablex (branch-protection deadlock), closed via PR #592's in-workflow applicability gate; recorded on the issue and in the daily note.
- **Status:** FOLKLORE — lives on the issue; not in AGENTS.md.
- **Proposed check:** none mechanical; certifying as prose in AGENTS.md is the codification (CI-design reference for any future required-context work).
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 44. every-bug-gets-an-issue
- **Definition:** Every bug found and every feature implemented gets a GitHub issue in the repo that owns the work, opened when the work starts, carrying the repro/evidence; the PR references and closes it, and testing evidence lands on the issue/PR before merge.
- **Provenance:** CERTIFIED — David 2026-10-28; MEMORY.md.
- **Status:** PROSE-ONLY — practiced heavily (the Ron program's #608–#617 and every walk finding since), unenforced.
- **Proposed check:** PR template line requiring a linked issue; coordinator merge intake flags a PR with no issue reference.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 45. citations-carry-subject
- **Definition:** Whenever a report names an issue or PR number, it states the subject in the same breath and labels the repo when numbers collide across repos; a bare number is a lookup errand for the reader.
- **Provenance:** CERTIFIED — David 2026-11-02; AGENTS.md + MEMORY.md.
- **Status:** PROSE-ONLY.
- **Proposed check:** a report lint (same family as cheddar-brief-lint) flagging bare `#NNN` citations without a following subject in standup/status drafts.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 46. proof-on-par-with-code
- **Definition:** Proof steps are as important as new code: a feature is not done at merge or green tests but at proof — live verification, acceptance recording, read-back, clean-install run — and proof artifacts carry the same weight and care as the code.
- **Provenance:** CERTIFIED — David 2026-11-02 ("proof steps are just as important as new code… Proof is par with code."); MEMORY.md.
- **Status:** PROSE-ONLY — the program's culture (rig proofs, acceptance walks) embodies it; no gate.
- **Proposed check:** feature-lane completion reports carry a proof section naming the live verification performed; absence returns the report as incomplete (pairs with term 1's manifest rule).
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 47. runnable-demo-end-state
- **Definition:** A day of work is done when there is a demo that actually runs end to end and can be shown — not when the machinery is correct, merged, or green; when heavy process threatens the day, cut to the simplest runnable path and treat the heavy path as resumable.
- **Provenance:** CERTIFIED — David 2026-10-17; AGENTS.md delivery rules.
- **Status:** PROSE-ONLY.
- **Proposed check:** day-plan briefs name the runnable artifact the day ends in; a day that ends in machinery alone is reported as such, not as done.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 48. human-walk-is-a-different-instrument
- **Definition:** Human QA cannot be replaced by pipeline checks — "things just hit different when compiled"; the running artifact seen by a human user surfaces what pipeline-internal checks structurally cannot, which is why the daily user-walk is the acceptance instrument for user-facing work.
- **Provenance:** CERTIFIED — David's own words 2026-11-16; MEMORY.md. Foundation of the standup program and of term 24.
- **Status:** PROSE-ONLY — embodied in the standup program's design; no separate check beyond term 24's proposed AWAITING-WALK state.
- **Proposed check:** (shared with term 24.)
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 49. no-surgery-in-prod
- **Definition:** No direct writes to production data outside the app's own supported paths — no hand-edits, no re-sealing, no row fixes; if the only fix touches prod data directly, the system is the bug: fix the code path, or terminate and recreate the artifact through the app.
- **Provenance:** CERTIFIED — standing doctrine, restated by David 2026-10-27; MEMORY.md.
- **Status:** PROSE-ONLY — a hard boundary held by discipline and by the security-flaw policy (P0/P1/P2 triage, David 2026-10-28, refined 2026-11-02: prove exploitability minimally, fix in the service never only at the edge, every flaw gets an issue in its private repo).
- **Proposed check:** none proposed — this is a boundary rule, not a freshness rule; codification = certify-prose. Any mechanical enforcement (e.g. prod write auditing) is a separate proposal for David. **(Flagged per upward_feedback: enforcement options touch production; not resolved here.)**
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 50. rebuild-from-repo
- **Definition:** Design for total teardown: every piece of infrastructure state must be reproducible from committed, pushed repos; anything living only on a box is recovery debt, to be eliminated or documented with its recreation procedure.
- **Provenance:** CERTIFIED — David 2026-10-27 (a heads-up, not yet an order); MEMORY.md. Exercised in miniature by the tablex-2 from-scratch redeploy drill (2026-10-29).
- **Status:** PROSE-ONLY.
- **Proposed check:** the divergence sweep gains a "box-only state" section: on-box artifacts with no repo home or recreation note are listed as recovery debt by name.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 51. policy-binds-first
- **Definition:** Standing rules bind their maker first; a rule changes only by explicit retirement or amendment in the open, never by exception in the moment — "policy means nothing if you only follow it when convenient."
- **Provenance:** CERTIFIED — David 2026-11-16, verbatim, after declining to override his own build-1 no-installs rule for a shortcut; MEMORY.md.
- **Status:** PROSE-ONLY — by nature a meta-rule; its check is that exceptions are surfaced as amendment proposals, as this draft does.
- **Proposed check:** none mechanical; certify-prose.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 52. tests-measure-the-product
- **Definition:** Tests exist to make the product robust, not to test tests: a failing or flaky test is evidence about the product (or real conditions it must survive), never an occasion to contort the test until it passes; harness fixes restore the measurement, they do not soften the verdict.
- **Provenance:** CERTIFIED — David 2026-11-11; MEMORY.md. Companion logging ruling (same date): log what is diagnostically helpful in full — exception, traceback, statement and parameters for DB errors — with content boundaries (no bodies, no query strings, no credentials), and log audits come last, never as a gate on visibility.
- **Status:** PROSE-ONLY.
- **Proposed check:** test-change PRs that weaken an assertion require a disposition note naming the product evidence; review intake flags assertion-softening diffs.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 53. freshness-doctrine
- **Definition:** Stale is insulting — "equivalent to serving a guest rotten food": default every design to fresh and timely, verify live state before serving anything as current, and where staleness is the explicit point (a snapshot, an archive), label its frozen-ness on its face. Companion: anything stale AND not in use gets removed, both conditions verified first (David 2026-11-22).
- **Provenance:** CERTIFIED — David 2026-10-29 and 2026-11-22; MEMORY.md.
- **Status:** PROSE-ONLY — the Cheddar stinky machinery (terms 5, 10) is its enforcement for issues and board entries; the general design rule is prose.
- **Proposed check:** none beyond the existing Cheddar machinery; certify-prose.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 54. singular-head-assumption
- **Definition:** Migration heads are a SET: callers use `upgrade heads`, checks compare against a declared expected-head set, and pins derive from the graph — never assume a singular head.
- **Provenance:** CERTIFIED — named anti-pattern, David 2026-10-29 ("make it plural and rerun"); MEMORY.md.
- **Status:** PROSE-ONLY.
- **Proposed check:** a grep-level lint in the tablex repo for singular-head call sites (`upgrade head` without the plural form / single-head pins) in migration tooling.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 55. seat-pre-staged-before-demo
- **Definition:** A participant seat must be pre-staged and verified in the host org before any demo session, so the user view is one click away and never created live on stage.
- **Provenance:** OBSERVED — 2026-11-03: David's mid-walkthrough "add a user" ask was him trying to get a participant view in the moment; the ask was cancelled once clarified, and the lesson fed the Ron redo plan; daily note 2026-11-03. Executed for the participant seat build (2026-11-05) and the Phillip walk (2026-11-26).
- **Status:** FOLKLORE — in the redo plan and daily notes; not a standing rule.
- **Proposed check:** demo runbooks carry a pre-flight line: seat exists, SSO-verified, rostered — checked before the session, not during.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 56. cache-rollover-before-verdict
- **Definition:** After a board-affecting rename or reorder, let the per-user app-list cache roll over before verdicting the rendered order; the API's order and the rendered order can legitimately differ inside the cache window.
- **Provenance:** OBSERVED — 2026-11-02: the Platform card order was reported "not achieved" while the Authentik API already returned strict name order and the rendered board was serving the cached list; daily note 2026-11-02.
- **Status:** FOLKLORE.
- **Proposed check:** none mechanical; certify-prose into the SSO sweep notes (a wait-and-recheck step before any rendered-order verdict).
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 57. backgrounded-cli-launch-discipline
- **Definition:** A backgrounded `codex exec` must be launched with stdin closed (`< /dev/null`) AND `--skip-git-repo-check` from a non-git directory, every time; and a helper run's sandbox mode is verified before its silence is treated as incapacity — and its branch checked for actual commits before integration is planned around it.
- **Provenance:** OBSERVED — 2026-11-02: a Codex run sat ~23 min waiting on an stdin EOF, then exited on the trusted-directory check after 24m34s with zero output; a parallel-build trial produced zero deliverable across two runs while its branch sat empty at master; daily note 2026-11-02 + trial LOG.
- **Status:** FOLKLORE.
- **Proposed check:** the launch shape is a pre-staged wrapper (per term 32), so the flags exist in exactly one place.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 58. peer-evals-validated-for-correctness
- **Definition:** In peer-authored evaluation systems, authored evals must be validated for correctness, not only self-consistency, or the cleverest degenerate eval wins.
- **Provenance:** CLAIMED — proposed by the coordinator 2026-11-05 after Model Fight Card 1 (the prompt-echo exploit and the wrong-key championship cited as the same lesson from two directions); explicitly NOT recorded as David's ruling; daily note 2026-11-05.
- **Status:** FOLKLORE — and unruled: certifying this term creates new policy rather than codifying existing practice. **(Escalated — see closing notes.)**
- **Proposed check:** if certified: a correctness-validation pass over authored evals before Card-series runs, with a planted degenerate-eval control.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CLAIMED).

### 59. every-service-builds-a-deb
- **Definition:** Every service ships as a Debian package whose control metadata declares its prerequisites, carrying the service, its systemd unit, config skeleton, and an install-verify step — never secrets; acceptance is a clean Ubuntu 24.04 install proof per package.
- **Provenance:** CERTIFIED — David 2026-11-02, standing packaging rule; MEMORY.md. Companion: tour pods update in lockstep with the platform as one release unit (David 2026-11-09).
- **Status:** PROSE-ONLY — the fleet's packages follow it; no registry checks that every service has a package + install proof on file.
- **Proposed check:** a service/package registry diffed at release time: every deployed service maps to a .deb with a recorded clean-install proof, or is listed as an exception by name.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 60. product-addresses-frozen
- **Definition:** Product addresses are frozen — Presser at practice.tablex.tech, OmniReel at talk.tablex.tech — public pages LINK to them but never PRINT them as visible text, and no DNS moves are proposed or made until David raises it. Companion: a retired public page redirects to the site root `/`, not to a successor.
- **Provenance:** CERTIFIED — David 2026-11-03 (both halves); AGENTS.md + MEMORY.md.
- **Status:** PROSE-ONLY.
- **Proposed check:** the site build greps rendered pages for the product hostnames as visible text and fails on a hit (link targets exempt).
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 61. site-trees-world-readable
- **Definition:** Site source trees must stay world-readable (dirs 755 / files 644) or the deploy rsyncs the restrictions onto the web host and both sites 403; after any site deploy, verify public HTTPS 200s, not just sync success. (The data gate is enforced in nginx config, not file perms — 644 does not ungate it.)
- **Provenance:** OBSERVED — 2026-11-08, Card 5 recovery: source trees had drifted to 2770/660 and onlymodels.gg + llmdevsecops.ai served 403 until both ends were chmod'ed back; AGENTS.md.
- **Status:** PROSE-ONLY.
- **Proposed check:** publish.sh asserts source-tree modes before sync and public 200s after; a mode drift fails the publish.
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: OBSERVED).

### 62. document-the-lesson-in-the-journal
- **Definition:** Issues and fixes are documented into the 'how to develop with AI' docs (tablex-collateral/build-journal: method.md doctrine + LOG.md dated entries) as a standing part of the work, not an afterthought.
- **Provenance:** CERTIFIED — David 2026-11-16, standing documentation rule; MEMORY.md.
- **Status:** PROSE-ONLY — the journal exists and is kept; nothing checks that a fix lane wrote its entry.
- **Proposed check:** fix-lane completion reports link their build-journal entry (pairs with term 37's generalization line).
- **Certification:** CERTIFIED — David, 2026-12-02 (original provenance: CERTIFIED).

### 63. byte-perfect-wrong-permissions
- **Definition:** A file whose bytes verify exactly against its source or sealed hash while its permissions deny its consumer access: every integrity check passes and the surface still returns 403. A hash match proves the content is right, never that it can be reached; when a verified file fails its consumer, the defect lives in the access layer — mode, owner, ACL, or a parent directory's traverse bit — not in the bytes.
- **Provenance:** OBSERVED — 2026-12-03, llmdevsecops.ai on park-1: exhibition-ergo.html sat at mode 660 root:root with sha256 identical to the sealed card (d7e3dbd0) while nginx returned 403 to every visitor, including click-throughs from the CybrSec Media review; 112 model reading pages and the Google Search Console verification file carried the same mode. Host-side recurrence of the term 61 class (the 2026-11-08 instance was source-tree side).
- **Status:** PROSE-ONLY — named 2026-12-03 at David's direction after the class's second occurrence; the guard is term 64's fetch test, proposed and not yet enacted in the publish path.
- **Proposed check:** caught from the consumer side by term 64's availability fetch; caught at the source by term 61's proposed publish-path mode assertion (still unenacted).
- **Certification:** CERTIFIED — David, 2026-12-03 (original provenance: OBSERVED).

### 64. file-availability-verification
- **Definition:** A file counts as available only when a test fetches it through the path its consumer uses — over the serving stack, from outside the host — and receives success plus the expected bytes. Existence, size, mode, and hash read on the host filesystem are integrity evidence, not availability evidence; availability is proven by a fetch, never by a stat.
- **Provenance:** CERTIFIED — David's direction 2026-12-03, issued during the exhibition-ergo.html 403 repair: one term for the defect (term 63) and one for this test. Generalizes term 15 (served-bytes-verification) and term 23 (verify-the-exact-seat) into a standing per-file publish gate.
- **Status:** PROSE-ONLY — performed by hand 2026-12-03 (external fetches of the card, a model page, the verification file, and the /data/ gate, all returning their expected results after the fix); not yet a step in publish.sh or the sentinel.
- **Proposed check:** publish and sentinel probe lists per site: fetch each public surface (home, current card, exhibition pages, a sample of model pages, verification files), assert HTTP 200 and, where a sealed hash exists, byte equality; any failure fails the publish. (Read-only production-surface check — same family as terms 15, 17, 40.)
- **Certification:** CERTIFIED — David, 2026-12-03 (original provenance: CERTIFIED).

### 65. proxy-surface-verification
- **Definition:** The failure class where a thing is verified on a surface adjacent to the one its consumer actually uses — host filesystem instead of the served fetch, package state instead of served bytes, a worker's report instead of the delivered artifact — so every check passes while the consumer's experience fails. The checks are real; they are aimed one surface over.
- **Provenance:** OBSERVED — the recurring failure class across the record: the 2026-11-09 ghost artifacts (files reported staged that were never written), the 2026-11-02 satellite postinst that left the old process serving while the package verified, and the 2026-12-03 exhibition card verified byte-perfect on the host while visitors received 403. Named as a class at David's direction, 2026-12-03.
- **Status:** PROSE-ONLY — the class is named; its counter-discipline already exists as terms 1, 15, 23 and 64, applied by practice rather than by a class-level gate.
- **Proposed check:** at any completion or verification claim, name the surface the consumer will use and confirm the evidence came from that surface; evidence drawn from a neighboring surface is reported as proxy evidence, not as verification.
- **Certification:** CERTIFIED — David, 2026-12-03 (original provenance: OBSERVED).

---

## Highest-value codifications to enact first

1. **Term 9 — brief-fields-live-on-the-board-entry**
2. **Term 24 — fix-is-not-acceptance**
3. **Term 21 — transcribed-value-unverified-until-accepted**
4. **Term 25 — completion-claim-is-a-claim**
5. **Term 19 — transfer-never-via-wrapper-stdin**

## Closing notes — escalations (as proposed; certified with flags noted)

- **Terms 15, 17, 40** propose checks that *read* production or production-adjacent surfaces (served bytes/process state, `/ready` release_sha, per-hostname TLS SANs). All are read-only and match existing manual practice, but enacting them as standing automated checks touches production by design — David to certify explicitly.
- **Term 9** changes the write contract of `status.py`, the fleet's only supported board writer, and implies a backfill of ~60 board entries. Flagged rather than assumed.
- **Term 49** (no-surgery-in-prod): any mechanical enforcement would require production write-auditing; this draft proposes none and flags the option rather than designing it.
- **Term 58** is CLAIMED provenance — an agent proposal David never ruled on. It is inventoried for completeness; certifying it is a new policy decision, not a codification.
- **Apparent tension, resolved by scope (for David to confirm):** term 36 (automation needs no per-run approval) vs term 30 (promotion requires a direct conversation) and term 31 (don't hold fixes) vs term 30's simmer. The draft reads promotion as a *decision*, not a run step — fixes flow to staging automatically under term 30/31, and only the staging→main promotion carries the conversation. No contradiction found in the sources; flagged so the carve-out is certified as written.
- No lesson found in the sweep contradicts a standing David ruling. Two seed framings were narrowed on evidence: "brief compliance" codifies the *lint* (refinement (d)) but not the *lesson* (term 9, FOLKLORE); and the stdin-transfer rule (term 19) is PROSE-ONLY despite the scp twins existing, because nothing blocks the bad path.
