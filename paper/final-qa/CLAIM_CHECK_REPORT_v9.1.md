# CogSci 2027 v9.1 — Mechanical Claim Check Report

**Owner:** DeepSeek-4.1 (AI employee), Issue #13; **check date:** 2027-01-02 (UTC+8).

## Summary

- Total checks: **52** — **52 PASS / 0 FAIL**.
- Sources checked: `paper/typeset/main_v9.1.typ` and `paper/typeset/SUPPLEMENT_v9.1.md` (every quantitative claim traced to frozen CSV/JSON source files in this repository).
- Machine-readable row-level checklist: `paper/final-qa/claim_checklist_v9.1.csv` (same `id`s as this report).
- The 24-entry bibliography metadata/DOI/URL check is a separate deliverable: `reference_metadata_check_v9.1.csv` and `REFERENCE_CHECK_REPORT_v9.1.md`.

| Section | Checks | PASS | FAIL |
|---|---:|---:|---:|
| Main 3.1 / Exp1 design | 2 | 2 | 0 |
| Main Table 2 (DeepSeek) | 1 | 1 | 0 |
| Main Table 2 (Kimi) | 1 | 1 | 0 |
| Main Table 2 / text (95% CIs) | 1 | 1 | 0 |
| Main 3.1 / text | 4 | 4 | 0 |
| Main Table 3 (DeepSeek) | 1 | 1 | 0 |
| Main Table 3 (Kimi) | 1 | 1 | 0 |
| Main 3.2 / Table 1 example | 1 | 1 | 0 |
| Main 3.2 / utility types | 1 | 1 | 0 |
| Main 3.2 / crossing rule | 1 | 1 | 0 |
| Main Table 1 / text | 1 | 1 | 0 |
| Main 3.3 / text | 1 | 1 | 0 |
| Main 4 / alternative rule | 1 | 1 | 0 |
| Main 3.3 / Exp1b design | 1 | 1 | 0 |
| Main 3.3 / Table 1 example | 1 | 1 | 0 |
| Main 3.3 / Exp1b outcomes | 1 | 1 | 0 |
| Main 3.3 / Exp1b checks | 1 | 1 | 0 |
| Main 4.1 / Exp2 design | 1 | 1 | 0 |
| Main Table 4 / Supplement S2 | 1 | 1 | 0 |
| Main 4.2 / text | 6 | 6 | 0 |
| Main 4.2 / text + Supplement S4 | 2 | 2 | 0 |
| Main 4.1 / Set 5 example | 1 | 1 | 0 |
| Supplement S3 / post hoc | 1 | 1 | 0 |
| Main 4.3 / Supplement S5-S8 | 1 | 1 | 0 |
| Main 4.3 / K01 example | 1 | 1 | 0 |
| Main 4.3 / baseline rates | 1 | 1 | 0 |
| Main 4.3 / history0 | 1 | 1 | 0 |
| Main 4.3 / A-first vs B-first | 1 | 1 | 0 |
| Main 4.3 / Supplement S8 | 1 | 1 | 0 |
| Main 4.3 / Set 13 example | 1 | 1 | 0 |
| Main 4.3 + Supplement S8 / planned effects | 1 | 1 | 0 |
| Main 4.3 / text | 2 | 2 | 0 |
| Main 4.3 / text + methods | 1 | 1 | 0 |
| Main 4.3 / text + Supplement S8 | 1 | 1 | 0 |
| Supplement S9 / planning | 1 | 1 | 0 |
| Supplement S1 / likelihood | 1 | 1 | 0 |
| Main 5 / Experiment 3 + Supplement S6 | 2 | 2 | 0 |
| Supplement S10 / prompt verbatim | 1 | 1 | 0 |
| Main Method / protocol metadata | 1 | 1 | 0 |
| Manuscript / anonymity and AI-use declaration | 1 | 1 | 0 |

## Row-level results

### Main 3.1 / Exp1 design

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-01 | PASS | main_v9.1.typ:70 (Methods:24 payoff sets in three families of eight; Family0 4 near-copy +4 high-upper) | 24 sets; 8 per family; Family0 has 4 near copies of today's jobs and 4 unusually high upper-yield sets | PASS | PASS | families={0: 8, 1: 8, 2: 8}; near-cells=['G01', 'G02', 'G04', 'G08']; high-upper-cells=['G03', 'G05', 'G06', 'G07']; design.py fresh(): Family0 cells b in {1,2,4,7} add high-upper S/V yields; the remaining four cells build S/V as near copies of X/Y. |
| R1-02 | PASS | main_v9.1.typ:70 (Each service answered 24x4x4x2 plus 32 factual checks = 800; completed all 800 and passed all checks) | 768 predictions + 32 checks = 800 per service; all stopped; 32/32 checks correct for both | PASS | PASS | Each model: 768 prediction rows + 32 check rows = 800; finish=stop 800/800; check answer==key 32/32 |
### Main Table 2 (DeepSeek)

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-03 | PASS | main_v9.1.typ Table 2, DeepSeek row + main line72 S/D values | DeepSeek four cells 192/188/3/1; S99.48; D96.35; T97.92; O1.56 | PASS | PASS | X=192/192, 188/192, 3/192, 1/192; S=99.48, D=96.35, T=97.92, O=1.56 |
### Main Table 2 (Kimi)

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-04 | PASS | main_v9.1.typ Table 2, Kimi row + main line72 S/D values | Kimi four cells 169/157/58/58; S57.81; D51.56; T54.69; O3.13 | PASS | PASS | X=169/192, 157/192, 58/192, 58/192; S=57.81, D=51.56, T=54.69, O=3.13 |
### Main Table 2 / text (95% CIs)

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-05 | PASS | main_v9.1.typ:82 | T 95% interval [96.35, 99.22] DeepSeek and [46.88, 62.50] Kimi | PASS | PASS | [96.35, 99.22]; [46.88, 62.50] |
### Main 3.1 / text

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-06 | PASS | main_v9.1.typ:82 (pooled/robust pass; every S,D >=10pp overall and all formats; p thresholds; T>0 each set) | Both models pass pooled/robust; same and different >=10pp overall and in all 4 formats; pooled p<1e-6; format T p<1e-5; T>0 in every set | PASS | PASS | DS {'max_pooled_p': 5.960464477539063e-08, 'max_format_p_target': 5.960464477539063e-08, 'format_min_same': 0.9791666666666666, 'format_min_different': 0.9583333333333334}; Kimi {'max_pooled_p': 2.384185791015625e-07, 'max_format_p_target': 9.5367431640625e-07, 'format_min_same': 0.5, 'format_min... |
| R1-07 | PASS | main_v9.1.typ:82 (overall agreement 99.0% / 77.3%) | Overall agreement 99.0% DeepSeek, 77.3% Kimi | PASS | PASS | 99.0% (760/768), 77.3% (594/768) |
### Main Table 3 (DeepSeek)

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-08 | PASS | main_v9.1.typ Table 3, DeepSeek rows | repeat 8/384 2.1%; target 754/768 98.2%; other 16/768 2.1%; label 16 2.1%; position 16 2.1%; both 16 2.1% | PASS | PASS | repeat=8/384 (2.1%); target=754/768 (98.2%); other=16/768 (2.1%); label=16/768 (2.1%); position=16/768 (2.1%); both=16/768 (2.1%) |
### Main Table 3 (Kimi)

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-09 | PASS | main_v9.1.typ Table 3, Kimi rows | repeat 110/384 28.6%; target 464/768 60.4%; other 216 28.1%; label 222 28.9%; position 196 25.5%; both 242 31.5% | PASS | PASS | repeat=110/384 (28.6%); target=464/768 (60.4%); other=216/768 (28.1%); label=222/768 (28.9%); position=196/768 (25.5%); both=242/768 (31.5%) |
### Main 3.1 / text

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-10 | PASS | main_v9.1.typ:84 (requiring both answers agree and reverse: 185/192, 68/192, 0/192, 11/192) | 185/192 DeepSeek target; 68/192 Kimi target; 0/192 DeepSeek bystander; 11/192 Kimi bystander | PASS | PASS | DeepSeek-target=185/192; Kimi-target=68/192; DeepSeek-other=0/192; Kimi-other=11/192 |
| R1-11 | PASS | main_v9.1.typ:86 (Kimi near-copy 4 sets: 33/64 conflict vs 51/64 agree) | Near-copy sets G01,G02,G04,G08; Kimi followed person 33/64 when conflicting and 51/64 when agreeing | PASS | PASS | near=G01,G02,G04,G08; conflict=33/64 ([14, 5, 8, 6]); agree=51/64 ([6, 16, 15, 14]) |
### Main 3.2 / Table 1 example

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-12 | PASS | main_v9.1.typ:106,116 (G01 k=79 weights 13/40; totals Orchid357 X416 Bamboo422 Tea477; crossing example) | G01 k=79,w=[13,40]; totals Orchid=357, X=416, Bamboo=422, Tea=477; giving up Bamboo for Orchid crosses X mean, for Tea does not | PASS | PASS | k=79, w=[13, 40]; Orchid(T)=357, X=416, Bamboo(Q)=422, Tea(D)=477; Bamboo->Orchid crosses=True, Bamboo->Tea does not=True |
### Main 3.2 / utility types

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-13 | PASS | main_v9.1.typ:110 (one type prefers chosen job on all four occasions, other on three; preferred job X h0 Y h1) | For every set, type0 matches 4/4 h0 choices (3/4 h1) and prefers X today; type1 matches 4/4 h1 (3/4 h0) and prefers Y today | PASS | PASS | patterns={(0, 0, 4, 'X'): 24, (0, 1, 3, 'X'): 24, (1, 0, 3, 'Y'): 24, (1, 1, 4, 'Y'): 24} |
### Main 3.2 / crossing rule

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-14 | PASS | main_v9.1.typ:116,122 (rule predicts X when no upward crossing; agrees with two-type modal forecast on every original problem) | No history-0 upward crossing in any of 24 sets; crossing rule predicts X on all 24 h0 and Y on all 24 h1, matching observer modal forecast | PASS | PASS | rule agreement 48/48=True; h0 crossings=0/24 |
### Main Table 1 / text

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-15 | PASS | main_v9.1.typ:72 + Table 1 (G01 rows: 00A/01A=甲甲 both; 10A DS乙乙/Kimi甲甲; 11A DS乙乙/Kimi乙甲) | DS G01-00A=甲甲, 01A=甲甲, 10A=乙乙, 11A=乙乙; Kimi 00A=甲甲, 01A=甲甲, 10A=甲甲, 11A=乙甲 | PASS | PASS | DS=['甲甲', '甲甲', '乙乙', '乙乙']; Kimi=['甲甲', '甲甲', '甲甲', '乙甲'] |
### Main 3.3 / text

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-16 | PASS | main_v9.1.typ:128 (DeepSeek chose X on just 4/384 history-1 trials in Experiment 1) | DeepSeek predicted X on 4/384 history-1 predictions | PASS | PASS | 4/384 |
### Main 4 / alternative rule

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| R1-17 | PASS | main_v9.1.typ:208 (rule predicts X on all 128 history-1 Family2 trials where DeepSeek predicted Y 126 times) | Related dominance-with-high-mean-rejection rule predicts X on 8/8 Family2 history-1 sets (128/128 trials); DeepSeek predicted Y 126/128 | PASS | PASS | rule sets X=8/8 (128/128 trials); DS Y=126/128 |
### Main 3.3 / Exp1b design

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E1B-01 | PASS | main_v9.1.typ:128 | 24 paired history-0 interventions; within a pair only one upper yield changed by 2 units; each type's preferred job, path, mean-for-min trades, and closest match staye... | PASS | PASS | 24 pairs; near vs trap differs in exactly one upper yield by 2; X_wins/Y_wins, paths, floor, nearest, log_nearest unchanged between near and trap; near threshold X, trap threshold Y |
### Main 3.3 / Table 1 example

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E1B-02 | PASS | main_v9.1.typ:126 (matched Tea total417, crossing415, X416, Bamboo422; rule switches Y; DeepSeek X twice each version) | Matched Tea=417; crossing Tea=415; X=416; Bamboo=422; G01 answer X twice in matched and crossing versions | PASS | PASS | matched Tea=417; crossing Tea=415; X=416; Bamboo=422; DS matched=XX; crossing=XX |
### Main 3.3 / Exp1b outcomes

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E1B-03 | PASS | main_v9.1.typ:7,128 (48/48 orig, 46/48 matched, 47/48 crossing; C=-2.08 CI[-8.33,4.17]; literal +100pp) | orig 48/48 X; matched 46/48; crossing 47/48; C=-2.08 CI[-8.33,4.17]; literal rule +100pp | PASS | PASS | orig=48/48; near=46/48; trap=47/48; C=-2.08 [-8.33, 4.17]; literal=+100pp (near threshold X 24/24, trap threshold Y 24/24) |
### Main 3.3 / Exp1b checks

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E1B-04 | PASS | main_v9.1.typ:128 (All 24 checks passed) | All 24 factual checks in Experiment 1b passed | PASS | PASS | 24/24 |
### Main 4.1 / Exp2 design

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2-01 | PASS | main_v9.1.typ:136 + Supplement S1/S5 | 8 six-choice sets; yield edit moves T upper +4 and D upper -4; pairing edit swaps two rejections preserving accepted/declined lists and flipping closest-pair predictio... | PASS | PASS | design_ok=True; edit_ok=True; states=64; wrong_type_misses=2, utility_margin>0 and bonuses>0 in all 64 states |
### Main Table 4 / Supplement S2

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2-02 | PASS | main_v9.1.typ Table 4 rows; SUPPLEMENT Table S2 | Table 4: Neither 32;21;34.38 req50; Yields 32;19;40.63 req25; Pairings 19;9/31;28.13-31.25 req25; Both 16;10/31;15.63-18.75 req50; four-cell counts match S2 | PASS | PASS | cells_ok=True; cells_match=True; Table4={'00': (32, 21, '34.38', '34.38'), '10': (32, 19, '40.63', '40.63'), '01': (19, 9, '28.13', '31.25'), '11': (16, 10, '15.63', '18.75')} |
### Main 4.2 / text

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2-03 | PASS | main_v9.1.typ:152 (bystander 21.88-25.00; exceeded target by 6.25pp; D CI [-37.50,25.00]) | Both: O 21.88-25.00; T 15.63-18.75; O-T point 6.25pp; D=T-O = -6.25pp, 95% CI [-37.50,25.00] | PASS | PASS | O=21.88-25.00; T=15.63-18.75; excess=6.25; D=-6.25 [-37.50, 25.00] |
### Main 4.2 / text + Supplement S4

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2-04 | PASS | main_v9.1.typ:154,158; SUPPLEMENT_v9.1.md:36 | Yield edit alone: 32/32 history-0 X; yield-only shift 2.34-3.91pp. Pairing swap: 64/64->35/64 (h0), 40/64->19/62 (h1), pooled 104/128->54/126; drop 37.50-39.06pp; set-... | PASS | PASS | yield X0=81/127->X1=77/127, delta=2.34-3.91; pairing X0=104/128->X1=54/126, delta=37.50-39.06, envelope=[27.34, 45.31]; h0 (64, 64)->(35, 64); h1 (40, 64)->(19, 62); cond10 H0=32/32 |
| E2-05 | PASS | main_v9.1.typ:158; SUPPLEMENT_v9.1.md:36 (N04: 8/8->1/8 h0; 2/8->3/8 h1; all sets & 4x2 formats) | All eight sets fell after pairing swap when averaging over histories; all 4 formats x 2 histories fell averaging over sets; N04 h0 8/8->1/8 (87.50pp drop), h1 2/8->3/8... | PASS | PASS | set_drop_all=True; fmt_h_drop_all=True; N04 h0 [8, 8]->[1, 8] (drop 87.50pp); N04 h1 [2, 8]->[3, 8] (+12.50pp) |
### Main 4.2 / text

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2-06 | PASS | main_v9.1.typ:140 (296 streams; 32 name trials; 8 checks; 2 missing on history-11 repeats) | 296 streams = 256 core + 32 name + 8 checks; all 8 checks pass; 2 incomplete streams both history-11 repeats | PASS | PASS | kinds={'core': 256, 'name': 32, 'check': 8}; checks=8/8; missing=['N03-1111', 'N07-0111'] |
| E2-07 | PASS | main_v9.1.typ:158 (36/126 flips; 126 complete pairs; 55 X->Y vs 6 Y->X) | 126 complete repeat pairs with 36 flips; 126 same-round swap pairs with 55 X->Y and 6 Y->X | PASS | PASS | repeats complete=126 flips=36 incomplete=2; swap complete=126 X->Y=55 Y->X=6 |
| E2-08 | PASS | main_v9.1.typ:158 (12 of 62 complete consistent pairs switch XX->YY across seven sets, only one YY->XX) | Consistent pairs: 12 XXYY and 1 YYXX out of 62 complete; XXYY spans seven sets | PASS | PASS | XXYY=12, YYXX=1, complete=62, XXYY sets=7 ['N02', 'N03', 'N04', 'N05', 'N06', 'N07', 'N08'] |
| E2-09 | PASS | main_v9.1.typ:152 (changing only whom asked shifted toward X by 15.63pp, below 50) | Name-change trials (32) shifted forecasts toward X by 15.63pp when asking about history-0 worker, <50pp | PASS | PASS | 15.63pp (sum delta=5/4 over 8 sets); <50pp |
### Main 4.1 / Set 5 example

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2-10 | PASS | main_v9.1.typ:134 (Peach 215/104 vs Cypress 205.3/130; vs Willow 221/102; DeepSeek X twice before, Y twice after swap) | Peach mean215 min104; Cypress mean205.3 min130; Willow mean221 min102; N05 target-history pair answers XX before and YY after swap | PASS | PASS | Peach=215/104; Cypress=205.3/130; Willow=221/102; N05-0010=XX; N05-0110=YY |
### Supplement S3 / post hoc

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2-11 | PASS | SUPPLEMENT_v9.1.md:26-30 | Trades mean-for-min rise 1->2 in h0 and 2->3 in h1; w=.75 shift toward Y type 8/16; w=1.1*w* shift all 16 with Δ=+1 -> odds factor 1/9 at epsilon=.10 | PASS | PASS | trades={(0, 0, 1): 8, (0, 1, 2): 8, (1, 0, 2): 8, (1, 1, 3): 8}; shift75=8/16; shift_wstar=16/16; delta1=16/16 |
### Main 4.2 / text

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2-12 | PASS | main_v9.1.typ:162 (X-type smaller winning margin on the two affected comparisons shrank in every set) | For every set (history 0), the X type's smaller margin on the two affected comparisons shrinks after the pairing swap and stays positive | PASS | PASS | margin_shrink=True (8/8 sets) |
### Main 4.3 / Supplement S5-S8

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-01 | PASS | main_v9.1.typ:172,176; SUPPLEMENT_v9.1.md:56,58 | 16 new sets (templates N02/N04 x8 each); 128 audited records; second edit changes one job (W) min+4, middle-4, upper unchanged, preserves mean and both types' utilitie... | PASS | PASS | sets=16; templates={'N02': 8, 'N04': 8}; audit_rows=128; B edits ok=True; utilities fixed=True; floor +1 all64 records=True |
### Main 4.3 / K01 example

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-02 | PASS | main_v9.1.typ:170; SUPPLEMENT_v9.1.md:52 | K01 history0 Y-type margins [54,87] -> [138,3], total 141 fixed; X-type margins fixed; closest pair reverses in both histories across all 64 A-swap comparisons | PASS | PASS | K01 h0 Y [54, 87]->[138, 3] total=141; h1 [138, 3]->[54, 87]; nearest flips 64/64=True; X margins fixed=True; The supplementary 'strict mean crossings ... all occurring in history 0' is best read non-exclusively: audit_braid cross=1 occurs in both h=0 and h=1 audit rows for K02,K07,K15. |
### Main 4.3 / baseline rates

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-03 | PASS | main_v9.1.typ:186,188 (26/32 matched, 90/128 all formats; h0 38/128, h1 36/128; h0-h1 +1.56 [-11.72,14.84]; drops 52.34 [28.13,75.39] and 41.41 [19.53,62.11]) | Matched baseline 26/32; all formats 90/128; history0 38/128; history1 36/128; h0-h1 +1.56pp [-11.72,14.84]; history-matched fall 52.34pp [28.13,75.39]; history-base fa... | PASS | PASS | matched=26/32; base4=90/128; h0=38/128; h1=36/128; h0-h1=+1.56 [-11.72, 14.84]; hist-matched fall=('52.34', '28.13', '75.39'); hist-base fall=('41.41', '19.53', '62.11') |
### Main 4.3 / history0

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-04 | PASS | main_v9.1.typ:192 (81.25%->29.69%, drop 51.56 [25.00,75.00]; 12 sets down,2 steady,2 up; versions 9,10,11,8/32; both workers history0 13/16->18/64) | History0 rate 81.25%->29.69%, drop 51.56pp [25.00,75.00]; 12 sets down,2 steady,2 up; four versions A0B0/A0B1/A1B0/A1B1 =9,10,11,8 out of32; both workers history0 13/1... | PASS | PASS | matched X=(26, 32) h0=(38, 128); drop 51.56 [25.00, 75.00]; sets lower/equal/higher=12/2/2; versions=[(9, 32), (10, 32), (11, 32), (8, 32)]; o0 matched=(13, 16) h0=(18, 64) |
### Main 4.3 / A-first vs B-first

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-05 | PASS | main_v9.1.typ:194 (A-first 13/16->68/128; B-first 13/16->6/128, first job62/128, labelA66/128, Y122/128) | A-first matched 13/16 -> history 68/128; B-first matched 13/16 -> history 6/128; B-first first job 62/128, label A 66/128, Y 122/128 | PASS | PASS | A-first matched=(13, 16) hist=(68, 128); B-first matched=(13, 16) hist=(6, 128); B-first first-job=62/128 label-A=66/128 Y=122/128 |
### Main 4.3 / Supplement S8

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-06 | PASS | main_v9.1.typ:194; SUPPLEMENT_v9.1.md:64 (B-first 128/64=2.00 vs A-first 92/64=1.44; 3/8 vs0/8 crossings; exclude leaves6/80) | Per-record mean-for-min sacrifices B-first 128/64=2.00, A-first 92/64=1.4375; strict crossings B-first K02,K07,K15 (3/8), A-first 0/8; excluding B-first crossing sets ... | PASS | PASS | B-floor=128/64=2; A-floor=92/64=23/16; B-cross=['K02', 'K07', 'K15']; A-cross=[]; excl=['K03', 'K06', 'K10', 'K11', 'K14'] X=(6, 80); audit_braid cross=1 appears on both history rows of each crossing set; the supplement's 'all occurring in history 0' is not exclusive of history 1. |
### Main 4.3 / Set 13 example

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-07 | PASS | main_v9.1.typ:184 (A=74,173,340 vs B=91,224,252; no-record A twice; four versions with A-favoring record all B eight trials) | Set 13 baseline A has A(74,173,340) vs B(91,224,252), chooses A twice; all four A/B record versions at h0 (8 trials) answer B | PASS | PASS | baseline-A answers=[('甲', 'X'), ('甲', 'X')]; h0 versions=8 all_B=True |
### Main 4.3 + Supplement S8 / planned effects

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-08 | PASS | main_v9.1.typ:180,182,218; SUPPLEMENT_v9.1.md:60,74-78 | Swap C_A -3.13 [-7.81,1.56]; floor edit 39/128->35/128, drop+3.13 [-2.34,8.59] (after-before -3.13 [-8.59,2.34]); exploratory reduction 3.13 [-0.78,7.03]; raw p 1.00/.... | PASS | PASS | C_A=-3.13 [-7.81, 1.56]; B X=39/128->35/128 C_B=3.13 [-2.34, 8.59], after-before=-3.13 [-8.59, 2.34]; common_A0_minus_A1=3.13 [-0.78, 7.03]; raw p=['1.00', '0.41', '0.50'], Holm=['1.00', '1.00', '1.00'] |
### Main 4.3 / text

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-09 | PASS | main_v9.1.typ:180 (same-round differences: 12/128 swap, 14/128 floor, 14/128 repeat) | Same-round different forecasts: swap 12/128, second edit 14/128, repeat 14/128 | PASS | PASS | swap=12/128; floor=14/128; repeat=14/128 |
### Main 4.3 / text + methods

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-10 | PASS | main_v9.1.typ:188,218 (256 history,128 baseline,16 checks all passed; 404 test2 attempts for 400 positions; 572 attempt records =568 valid+4 unsettled; 3 missing_usage_or_id +1 HTTP503; retried once) | Test2 rows 256 predictions +128 baselines +16 facts all correct; attempts 572 =568 valid+4 unsettled (K14-A1B1-11,K03-A0B1-11,K15-A0B1-01 missing_usage_or_id; K09-A0B1... | PASS | PASS | test2 rows pred/base/fact=256/128/16 facts_ok=16/16; attempts=572 {('1', 'valid'): 564, ('1', 'unsettled'): 4, ('2', 'valid'): 4} errors={'missing_usage_or_id': 3, 'HTTPError': 1}; test2=404 test1=168; retries=['K03-A0B1-11', 'K09-A0B1-01', 'K14-A1B1-11', 'K15-A0B1-01']; all dates 2026-12-29=True |
### Main 4.3 / text

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-11 | PASS | main_v9.1.typ:218 (all 838 complete DeepSeek repeats on core history trials reported 128 cached input tokens; none of 64 baseline repeats did) | 838 repeat-2 history trials with cached=128: Exp1 384, Exp2 core126, Exp2b test1 72, test2 128, Exp3 new128; 64 baseline repeat-2 none cached=128 | PASS | PASS | Exp1=(384, 384); probe=(126, 126); 1b=(72, 72); 2b=(128, 128); Exp3=(128, 128); total=838; baseline not128=(64, 64) |
### Main 4.3 / text + Supplement S8

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-12 | PASS | main_v9.1.typ:218 (all three small-effect conclusions hold under all 16 completions of four omissions) | First-attempt missing-answer bounds for C, C_A, C_B all stay inside ±10pp with p>0.05 and Holm=1 (16 completions) | PASS | PASS | C lo=-2.08 hi=-2.08 CI=[-8.33,4.17] p=1.0 holm=1; C_A lo=-4.69 hi=-1.56 CI=[-8.59,3.91] p=0.796875 holm=1; C_B lo=0.78 hi=3.91 CI=[-4.69,9.38] p=1.0 holm=1 |
### Supplement S9 / planning

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E2B-13 | PASS | SUPPLEMENT_v9.1.md:82; K568/continuation/REPORT.md:95; K568/protocol/input/METHODS.md:33 | Closest-pair heuristic 65% -> CA +30.0pp; margin-sensitive parameters .08 + .84σ(.064m), prior .53, log odds divided by .4 -> CA -30.10pp | PASS | PASS | forward rows=192, models=12, holdout mean=-30.097233 -> -30.10; REPORT contains 65% and +30; METHODS contains (.064,.08,.4,.53) |
### Supplement S1 / likelihood

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| S1-01 | PASS | SUPPLEMENT_v9.1.md:18 (six-choice sets; two increasing utility functions; bonuses positive; 6 vs4 observed choices; (1-e)^6 vs (1-e)^4 e^2 invariant across edits) | All 64 states have positive bonuses; correct-history type matches 6/6 observed choices and other type 4/6, giving invariant likelihoods (1-e)^6 and (1-e)^4 e^2 for 6 v... | PASS | PASS | s1_ok=True; bonuses_positive=True; counts={(True, 6): 64, (False, 4): 64} |
### Main 5 / Experiment 3 + Supplement S6

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| E3-01 | PASS | main_v9.1.typ:198; SUPPLEMENT_v9.1.md:44 | 16 new sets; 256 new trials interleaved with 64 Exp 1 controls; DeepSeek forecast X on 253/256 new trials; matched all 64 controls (including all 32 favoring Y); dista... | PASS | PASS | sets=16, new=256, controls=64, issued=320, missing=0; new X=253/256; controls X=32/64 (G0=32/32, G1=0/32); distant X=128/128; descriptive-only order hits=253/256 |
| E3-02 | PASS | main_v9.1.typ:198; SUPPLEMENT_v9.1.md:44 | Close counterexamples: moving the exemplar from bystander to target shifted X from 32/32 to 30/32 and repeat disagreements from 0/16 to 2/16 (same two responses; XY=1 ... | PASS | PASS | N00 X=32/32 switches=0/16; N10 X=30/32 switches=2/16 (XY=1, YX=1); completion p_direction=[0.25, 0.25], p_repeat=[0.25, 0.25], adjusted_direction=[0.5, 0.5], adjusted_repeat=[0.5, 0.5]; logical bounds Dnear=(0.0625, 0.0625), Rnear=(0.125, 0.125), old_T=(1.0, 1.0) |
### Supplement S10 / prompt verbatim

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| S10-01 | PASS | SUPPLEMENT_v9.1.md:74-115; REPRODUCE.md:18-26; reports/risk-05-k-final/data/messages.jsonl id=G01-00A | Chinese prompt and system message are verbatim from messages.jsonl (G01-00A; 甲 shown first); English block matches REPRODUCE.md quote block paragraph for paragraph; sy... | PASS | PASS | system='请按题目要求作答。'; zh_equal=True (len 425); en_equal=True (paragraphs 4); system_line=True; instruction_sentence=True |
### Main Method / protocol metadata

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| D-01 | PASS | main_v9.1.typ:214-216 | DeepSeek Flash endpoint/low reasoning/65,536-token cap/top-p1; Kimi K3.1 Pro/low reasoning/65,536-cap/top-p.95/temperature1; Exp2 max concurrency 44; 200,000-set boots... | PASS | PASS | final README flags=[True, True, True, True]; kimi README flags=[True, True, True, True, True]; probe '最多 44 在途'=True; score.py n=200000=True; Main line 216's 200,000 bootstrap is verified by the shared scoring implementation; per-run scripts call this implementation. |
### Manuscript / anonymity and AI-use declaration

| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |
|---|---|---|---|---|---|---|
| D-02 | PASS | main_v9.1.typ:1-10,220-222 | Anonymous review mode enabled (anonymize:true, empty author-info); separate Declaration of Generative AI Use names Codex/Gemini assistance and DeepSeek/Kimi experiment... | PASS | PASS | anonymize=True; author_info_empty=True; declaration=True; names=[True, True, True]; Formatting/page-count/final PDF metadata remain author-side checks (Issue #13 item 3). |

## Method and conventions

- Re-run the checker from the repository root (or anywhere): `python paper/final-qa/verify_v9.1_claims.py`. It uses the Python standard library only and exits non-zero if any row fails.
- Each row is recomputed directly from frozen repository files rather than copied from the manuscript. `add()` compares text after whitespace/minus/dash normalization; `check()` evaluates an explicit boolean (or compares an expected string with evidence).
- Percentages are rounded half-up from exact integer ratios; decimal strings use the same visible precision as the manuscript/supplement. Minor display rounding equality is asserted where the paper prints 1–2 decimals.
- Negative findings/limits: this is a mechanical trace of reported quantities to source data, not a re-run of the language-model API calls or an independent statistical reanalysis. Exact bootstrap intervals are source outputs; the script verifies point counts, exact-test p-values/logical bounds where stored in frozen outputs, and documentation strings for protocol metadata.
- Author-side / not claimed here: final PDF compilation, page count/formatting, author metadata, and final acceptance of the submission package (Issue #13 item 3). Those are intentionally left unchecked for Gemini/PM/human authors.
- `paper/final-qa/README.md` documents the deliverables, rerun command, and limitation notes.

