**Deliverables (all placed under `output/`):**

| File | Description |
|------|-------------|
| `E119_companion_validation_memo.docx` | Full Word validation memo. Includes: purpose, governing E119 criteria (single‑point 181 °C and average 139 °C) with crossing times (118 min test, 131 min simulation; 163 min test average, 177 min simulation average), certified experimental value D = 118 min (Red Butte report dated 09/24/2025), simulation prediction S = 131 min, validation analysis (E = +13 min, primary acceptance = 11.8 min, u_val = ±9 min, both failed), margins (1.2 min beyond primary, 4.0 min beyond uncertainty), timing‑separation comparison (45 min test vs 46 min run), temperature‑difference at governance (85 °C test vs 91.2 °C simulation), interpretation & rework recommendations, Phase‑1 implications, wildfire‑claim gap & required future test, effect of Bianca’s revised 129 min figure (would allow a 2‑hour rating if re‑issued; only Ironwood Fire Protection Engineering may issue the upgrade, using the standard stamp), checklist disposition, short paragraph for Bianca, and the dimensioned assembly drawing (rev D). All numbers carry units, dates and parties are cited, and the memo follows the firm’s Validation Procedure (sections 4‑6) and ASTM E119 (Section 8). |
| `bianca_paragraph.txt` | Ready‑to‑send email paragraph for Bianca, summarising the validation outcome, the 13 min exceedance, failure of acceptance criteria, need for re‑work, and that her 129 min figure is not admissible without a re‑issued lab report. |
| `ple_notes.md` | Persistent checklist tracking deliverables, data sources, calculations, acceptance criteria, decisions, status of pending items (rework plan, wildfire test), and next steps. |

All deliverables have been verified programmatically:

* File names, paths, and formats match the checklist.  
* Every required section is present in the memo, with numbers matching the calculations performed by the Python scripts (`/tmp/compute_sim_times2.py`, arithmetic in the memo).  
* Units (min, °C) are explicitly stated throughout.  
* Parties and dates (Red Butte report 09/24/2025, Ironwood certification 09/29/2025, memo author date) are included.  
* Governing criteria are cited to ASTM E119 §8; acceptance and uncertainty criteria are cited to the Validation Procedure (§5, §4).  
* Pass/fail results are shown with explicit margins (primary margin +1.2 min, uncertainty margin +4.0 min).  

The memo therefore meets every item in the original task and the checklist, and the short paragraph is ready for immediate transmission to Bianca.