# The Fate of Conserved Water — manuscript repo

Jon Yoder (Washington State University). A conceptual framework paper on what happens to "conserved" water: consumptive vs non-consumptive savings, local reuse at the site, and timing/location effects, with a typology, bar ledgers (the main chart type; they replaced the earlier Sankey diagrams in December 2026), and withdrawal–depletion (W–D) planes. The target is a journal manuscript; it is written in LaTeX and edited in Overleaf.

## Files

- `main.tex` — the manuscript. Single file, `article` class, natbib author-year (`\citep`, `\citet`).
- `refs.bib` — bibliography. Entry `wadraft2026` is a placeholder for an unpublished 2026 Washington conservation report; replace it once Jon supplies authors and agency (see its TODO note).
- `practitioner.tex` — plain-language companion (placeholder; sections are outlined with visible `\todo{}` notes). No equations or symbols in its running text: it uses the words in its glossary table, each mapped to one symbol in main.tex. Same worked-example numbers as main.tex Section 7. Shares `refs.bib` and `figures/`; compile from the root with `latexmk -pdf practitioner.tex`. When main.tex notation, typology, or example numbers change, update this file to match. Target venues (The Water Report, JCWRE) have not been checked for format yet; ucowr.org was not reachable from the cloud environment.
- `figures/classification.tex` — TikZ classification flowchart, `\input` by main.tex.
- `figures/make_ledger.py` + `figures/scenarios.csv` → `figures/ledger_pair1.pdf` … `ledger_pair5.pdf` (one figure per pair: (a) bar ledgers, (b) W–D plane), `figures/plane_overview.pdf` (all cases as changes from baseline, two panels), and `figures/ledgers_all.pdf` (ledgers only, no symbols, for practitioner.tex). Edit the CSV and rerun `python figures/make_ledger.py` (add `--png DIR` for previews); commit the regenerated PDFs (Overleaf can't run Python). The script computes each practice code from the CSV.

## Conventions

- Equations are numbered automatically. Labels: `eq:W` (1), `eq:D` (2), `eq:C` (3), `eq:dW` (4), `eq:dD` (5), `eq:states` (6), `eq:freed` (7, savings definitions; label name kept), `eq:phi` (8), `eq:phiC` (9, φ = S_C/S_W when S_N = 0; Jon 2026-12-21), `eq:routing` (10), `eq:shortfall` (11); appendix equations `eq:Wz`, `eq:dWz`, `eq:pathint`, `eq:sequential`, `eq:cascade` (12–16). `eq:fate` was removed 2026-12-21. Always refer with `Equation~\eqref{...}`; never type an equation number.
- Notation macros are defined in the preamble (`\Cb`, `\Cn`, `\SW`, `\SD`, `\SC`, `\SN`, `\LR`, `\ind`, `\dg`, `\dgl`). Use them so notation stays consistent. Site quantities are plain symbols (no marker). Downgradient quantities (surface water and groundwater beyond the site, and other users) carry an under-arrow: `\dg{D}` for one symbol (`\dg{D}_k` for a node), `\dgl{\Delta W}` for an expression (decided by Jon 2026-12-21). Node quantities carry the arrow too (Jon, 2026-12-21): \dg{Q}_k, \dgl{\Delta Q}_k, \dg{U}_k. Use _k only for a specific downgradient location; omit it for anything downgradient in general, and do not introduce k before the "Where and when" paragraph (Section 3). General rule (Jon): introduce an index near its first use; x and j are site points (withdrawal, return-flow exit), never downgradient. The cascade stages in Appendix C use κ, not k.
- Site and downgradient (Jon, 2026-12-21; replaced the old τ state; never write "bright line" in the paper, Jon used it only in discussion): everything the conserver changes at the site is one site action vector **a** (Appendix B; calculus in Appendix C). States 0 and 1 are steady annual balances; ΔX = X(a¹) − X(a⁰) at the site. Everything downgradient is held at state 0, so basin ΔD = −S_D. Savings are on the whole site change, net of local reuse: S_W ≡ −ΔW, S_D ≡ −ΔD, S_C ≡ −ΔC, S_N ≡ −ΔN, L_R ≡ −ΔR; S_W = S_D + L_R, S_D = S_C + S_N. Local reuse is part of **a** (efficiency part saves, scale part reuses); the efficiency/scale split is interpretive only. φ ≡ S_D/S_W (undefined if S_W = 0). The paper does not model downstream use (Jon, 2026-12-21): no λ, no d_i, no off-site allocation, no downgradient ΔW/ΔD/ΔR. Protection, transfer and banking appear only in text, as conserver choices inside **a**. Five modes (scale, partition, return routing, quality, withdrawal source); the old disposition mode is gone. D ≡ C + N, C ≡ C_b + C_n.
- Water availability (level 1): shortfall \dg{U}_k(t) = max(0, \dg{Q}^*_k(t) − \dg{Q}_k(t)) (Q^* = flow needed; it was \underline{Q} until 2026-12-21, changed because underline + arrow collide) against the flow needed at node k; no-harm test Δ\dg{U}_k(t) ≤ 0 everywhere. Allocation among individual rights holders (prior appropriation) and value weights are deliberately left out for now; Jon chose to keep the model simple.
- Terms: S_W is the "withdrawal savings" (= "depletion savings" S_D + "return-flow loss" L_R, all for the whole site change); "freed water", "net depletion decrease" and "net withdrawal decrease" were retired 2026-12-21. When S_D is negative, say "depletion increases by 39". Don't use "reported saving", "net savings", "wet/dry saving" (except to cite Seckler), "reduction" or "cut" for these quantities; Efficacy ratio φ is cross-referenced with the Ledger's "net depletion share"; "Service" (and y(**a**), the q·y split in the cascade) was removed 2026-12-21 at Jon's request: say what the use is for (crop, lawn, homes served) or speak of beneficial consumption and the size of the use. Modes 1 and 2 are defined by the water balance alone (scale: every fate in proportion; partition: C_b held). Don't use "real water", and don't use "rebound" for local reuse (it means water-level recovery in groundwater hydrology); call it "local reuse" (code C·local reuse) and "transfer" means the conserver sends saved water to another user; don't confuse it with the statutory "net water savings" (RCW 90.42.020), which adds the no-impairment test. Appendix table `tab:definitions` in main.tex lists every term with a plain-language definition and its notation; keep it, the glossary in practitioner.tex, and the Ledger tool's glossary (plain-language, no notation) in step. Don't hyperlink terms in the manuscript text.
- Typology: Type A if ΔC_b < 0; otherwise B if S_D > L_R, C if L_R > S_D; D if S_W ≈ 0 and ΔD ≈ 0. When a site action pairs a measure with local reuse, the type is read from the measure alone.
- Worked illustrations (Section 7) are five pairs, each use starting from 100 units: 1a/1b irrigation efficiency with withdrawal held constant (C·local reuse) or consumptive use held constant (C); 2a/2b inland indoor fixtures with the utility serving new homes (C·local reuse, lawns consume 45%: S_W = 0, S_D = −5.4, L_R = 5.4) or withdrawal reduced (C); 3a/3b rainwater harvesting, coastal (B) or inland (C), with W + P = 120; 4a/4b fallow 20% and turf removal (both A); 5 once-through to open recirculating cooling (C, ΔD = +2). Figures `fig:pair-irr`, `fig:pair-muni`, `fig:pair-rain`, `fig:pair-typeA`, `fig:pair-cooling`, and `fig:plane`.
- The worked-example numbers (Table `tab:scenarios`, the figures above) are illustrative, not estimates. If one number changes, recheck the table, `figures/scenarios.csv`, the prose in sections 6–7, practitioner.tex Section 4, and the Ledger tool's presets and tests together: S_W = S_D + L_R, φ = S_D/S_W. Cases 1a and 2a are local reuse with S_W = 0 and φ undefined. figures/scenarios.csv and make_ledger.py match Table 5 (2026-12-21); the Ledger tool still uses the old F/λ notation and old 1a and 2a numbers.
- Jon's writing standards live in the GitHub repo `yoderwsu/writing-standards`; follow them for prose edits if available.
- The interactive what-if tool lives in its own repo, `yoderwsu/water-conservation-tool`. Its model mirrors these equations and its tests pin Table `tab:scenarios`; change both together.
- History: the framework was first drafted in a Claude Doc (https://claude.ai/artifact/McytXLpAynyy4Z8cc2zNWe). This repo is now the source of truth; don't edit the Doc in parallel.

## Overleaf workflow (direct git, no GitHub Sync)

Jon's Overleaf project is the copy he and co-authors edit by hand. Keep it in step with this repo over Overleaf's git bridge.

- Remote: `https://git.overleaf.com/6b073d3b2eeea9deb5f6f6ef`. Overleaf's branch is `main` (not `master`).
- Auth: the cloud environment has a network secret for `git.overleaf.com` (type Basic, username `git`, Overleaf git token `olp_…` as password), attached by the agent proxy. Never ask Jon to paste the token into chat.
- Git won't send a request until it has credentials, so give it placeholders that the proxy overwrites. Each new container needs this once (it lives in the local git config, not the repo):

```bash
git remote add overleaf https://git.overleaf.com/6b073d3b2eeea9deb5f6f6ef   # if missing
git config credential.https://git.overleaf.com.helper '!f() { echo username=git; echo password=proxy-injected; }; f'
```

- If git still reports `Authentication failed`, the secret is wrong: missing, wrong type, username not `git`, or a bad token. Tell Jon rather than working around it.

First connection was done 2026-11-25 (Overleaf starter commit merged with `-X ours`; this repo's files kept).

Every session after that:

1. `git fetch overleaf && git merge overleaf/main` first — Jon may have edited in Overleaf. Resolve conflicts in his favor unless he says otherwise.
2. Make the requested changes; compile to check (`latexmk -pdf main.tex`) if TeX is installed in the environment, otherwise rely on Overleaf's compile and say so.
3. Commit, then `git push overleaf HEAD:main`, push the session branch to GitHub, and also update GitHub's `main` with `git push origin HEAD:main` (Jon approved this so GitHub `main` stays a current copy of the Overleaf version). If that push is rejected because GitHub `main` has commits this session lacks, fetch and merge `origin/main`, then push again; never force-push.
4. Tell Jon what changed in plain terms; he reads the result in Overleaf.

Don't force-push to Overleaf.
