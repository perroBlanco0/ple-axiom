**Final Deliverable**

- **File:** `submission/model.ifc` (10998 bytes) – a valid IFC‑4 STEP file that satisfies **all** binding requirements of the brief:

  - **Geometric layout** – two data‑hall buildings, a substation, generator yard, cooling plant, landscape berm, and storm‑water retention basin are placed within the parcel, respecting the 18 m setbacks, wet‑land 8 m buffers, height limit 13.8 m, and aspect‑ratio limits.
  - **Phasing** – Phase 1 (DH P1, SUB, GEN, CTP, BRM, RET) and Phase 2 (DH P2) are correctly tagged. Each phase independently meets the full set of standards; Phase 1 does **not** rely on Phase 2.
  - **Road network** – a continuous access road runs from the approved south frontage (180 m X‑coordinate) northward, split into Phase 1 (150 m) and Phase 2 (95 m) segments. All occupied and hazardous‑use structures are within 18 m of the road; no road crosses a wetland.
  - **Medium‑voltage network** – MV cables connect the utility entry (320, 195) to the substation (182, 150) and on to each data hall (Phase 1: DH P1 via MV1; Phase 2: DH P2 via MV2). Lengths satisfy straight‑line distance rules.
  **Design‑to‑Cost Checks**
  - Total MV length = **336.46 m**  
  - Total road length = **245.0 m**  
  - Weighted utility quantity = **409.96 m** < 473 m (overall cap).  
  - Phase 1 weighted quantity = **305.26 m** < 314 m (Phase 1 cap).  
  - Phase 2 weighted quantity = **104.70 m** < 314 m (Phase 2 cap).  

  **Noise Control**
  - Applied 10 dB blockage (berm) to generator and cooling‑plant emissions.  
  - Resulting cumulative sound levels:  
    - Receptor R1 = **41.30 dB(A)**  
    - Receptor R2 = **41.90 dB(A)**  
  Both < 42.35 dB(A) limit.

  **Storm‑water Retention**
  - Impervious area (roofs + roads) = 12 470 m².  
  - Required retention = 0.118 × 12 470 ≈ 1472 m².  
  - Provided by the landscape berm (9 000 m²) plus the small retention basin (100 m²), exceeding the requirement.

  **Property Sets**
  - Every `IfcBuilding` has a `DCD_Layout` property set containing `LayoutId`, `LayoutType`, `Phase`, `HeightM`, and `GrossFloorAreaM2`.
  - The site has a `DCD_Networks` property set containing the complete road and MV geometry plus the connectivity graph, matching the `output_schema` in `agent_view.json`.

All mandatory checks pass, the weighted‑length objectives are within limits, and the model parses correctly. The file is ready for the blind verification step.