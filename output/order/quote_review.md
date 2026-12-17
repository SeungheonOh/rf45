# JLC requests and material comparison · 17 December 2026

**Revision B6 supersedes the two metal plates in the original inquiry.** Use the new Ø6 H7 STEP, PDF and Ø5.50 pilot DXF together. The historical submission below used Ø7 and is not current. The new local `RFQ_B6_plates.zip` contains just the replacement pair; `RFQ_sheet.zip` already includes them. Do not order both. No revised inquiry sent. The $4.90 cover and $2.82 bridge amounts in the totals below are old blank estimates, not approved B6 prices.

**Both inquiry forms confirmed submission, not prices.** One shared front and finder, one Toyo back, one Lomo back. USD **$150 combined ceiling** before tax and freight. Nonbinding quotes only, fit pending, no manufacture. No checkout, payment, paid assembly, insert supply or cosmetic finish requested. The provided reply address and [JLC privacy policy](https://jlcpcb.com/privacy-policy) approval were used only for these two submissions. No reply price recorded here.

| Form | Payload sent | Scope |
|---|---|---|
| [JLC3DP](https://jlc3dp.com/help/contact/3D%20Inquiry) | RFQ_prints.zip | 10 unique designs, 11 pieces incl. coupon and two identical pulls; price alternatives separately |
| [JLCCNC sheet metal](https://jlccnc.com/help/contact/CNC%20Inquiry) | RFQ_sheet.zip | 12 unique designs, 13 pieces incl. two keepers; laser blanks, 3 shop bends, drawing operations, not billet CNC |

The supplier ZIPs in `output/` contain individual part files, not the camera assemblies. The submitted print ZIP SHA-256 was `6bcff049bdd7cb983ad6ea34892b617636f3129862760d0896364e7203d1b83f`; sheet `395900dd9d01550304e38ef2f8ee0b14fa211d6b2918a6a5a64d0314e0edc67d`. Running `python quote_pack.py` only packages the then-current files; a rebuild can change these hashes. Do not resubmit automatically.

## Comparable one-piece prices

[JLC3DP estimator](https://jlc3dp.com/3d-printing-quote) snapshots for the five large parts. Select one cell per part, not the whole table. Prices can change with orientation, review, volume, support and promotions.

| Black stock / process | Toyo | Lomo | Upper RF | Lower RF | Grip |
|---|---:|---:|---:|---:|---:|
| PLA-P FDM | 34.45 | 22.15 | 11.98 | 8.30 | 14.94 |
| Imagine Black SLA, 40% promotion | 34.73 | 23.08 | 13.46 | 9.13 | 17.93 |
| Imagine Black before discount | 57.89 | 38.47 | 22.44 | 15.22 | 29.88 |
| JLC Black Resin SLA | 41.81 | 27.78 | 16.20 | 10.99 | 21.58 |
| 3201PA-F SLS, gray-black | 61.11 | 40.61 | 23.68 | 16.06 | 31.54 |
| PA12-HP and PA12S-HP MJF, each | 93.27 | 61.98 | 36.15 | 24.52 | 48.14 |
| ABS FDM | 76.26 | 49.94 | 28.18 | 19.29 | 36.52 |
| ASA FDM | 95.56 | 62.76 | 35.66 | 24.36 | 46.48 |

## Prototype decision

- **Best fit-test mix at the promotional prices: $145.44.** Black PLA-P chambers $56.60 and grip $14.94; Imagine Black finder halves $22.59; black PA12-HP M2 mirror carrier $1.05, spacer tree $1.05 and two pulls $2.10; JLC Black SLA sleeve $1.33; PLA-P coupon $2.12. **Prints $101.78 + sheet $43.66.** The Imagine Black deal was a separate estimator comparison, not guaranteed by the submitted request. No material substitution or order yet.
- [Budget](budget.md) and [manifest](manifest.csv) retain the **$143.13** baseline ($99.47 prints including the grip, plus $43.66 sheet). Switching just the two baseline PLA-P shells to regular JLC Black produces **$150.04**. Switching both to PA12-HP produces **$183.52**. Do not silently substitute these above the cap. No credit assumed from reduced [infill](infill.md).
- The promoted mix leaves **$4.56** for extras. The [sheet previews](https://jlccnc.com/sheet-metal-quote) do **not** guarantee the four H7 seats, six taps, countersinks, edge finish or inspection. [Standard cutting and bend capability](https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines) is not a 0.010 mm combined running-error guarantee. Do not release raw blanks instead of finished critical fits just to meet the cap.
- The two RF laps are nominally 1.025 mm thick, below the [PLA-P recommendation](https://jlc3dp.com/help/article/pla-plastic) of >1.6. [Imagine Black](https://jlc3dp.com/help/article/imagine-black---photosensitive-resin) recommends >0.8 and quotes ±0.2 mm or 0.3%. The 0.20 gap, long straight seams, holes and insert strength still need physical proof. Never assume the 0.80 sleeve nose meets a strict [>0.8 recommendation](https://jlc3dp.com/help/article/jlc-black-resin). For small moving parts use [PA12-HP](https://jlc3dp.com/help/article/pa12-hp-nylon); the current carrier was $1.05 in either PA12-HP or JLC Black and below minimum FDM size.
- **No verified outdoor or load-rated build under $150 yet.** JLC excludes direct sun and structural loads for PLA-P; Imagine Black excludes UV/sunlight and has 46 °C heat deflection at the stated test condition. Support the camera from underneath. Do not carry it by the prototype grip. Confirm opacity, heat exposure, inserts, shell/bushing fits, grip load and [real register](register_audit.md) before release.

The $150 ceiling covers JLC work only. Do not count the [alternative screws](screw_sources.md) on top of the baseline hardware. Replacing just the preferred M3 kit with individual screws and nuts takes $6.32 off the listed subtotal. Bearings remain provisional; see [B6 sleeve checks](rf_sourcing.md#amazon-bronze-fit). Other [unpriced parts](budget.md#still-needed--excluded-from-subtotals) and supplier charges are **not zero**.
