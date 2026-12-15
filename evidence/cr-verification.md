# CR verification against primary 3GPP sources

Checked on 2026-12-15. Every status below comes from a primary 3GPP document: either the spec's own **Change history** annex, or the final TSG CR document downloaded from 3GPP FTP. Nothing is inferred from drafts, titles or secondary pages. The files were downloaded read-only into a scratch folder and converted to text with macOS `textutil`. None of their code or macros was executed.

## Primary documents used

| Document | URL | SHA-256 |
|---|---|---|
| TR 38.811 v15.4.0 (latest in archive) | https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f40.zip | `fff99141ab5f93fcfbca8321de8c4eb48b98347d01c5be53baf5c782308f37b3` |
| TR 38.901 v19.5.0 (j50, latest in archive) | https://www.3gpp.org/ftp/Specs/archive/38_series/38.901/38901-j50.zip | `6c3d1e599fa4d9e64e3f29554270780f5f2c731caf3e53a209beead44b54da7b` |
| RP-200717 (38.811 CR0006) | https://www.3gpp.org/ftp/TSG_RAN/TSG_RAN/TSGR_88e/Docs/RP-200717.zip | `01315165198519d819c4063c9df4b4cd3f60e23e692425e262ffbd705fbcad16` |
| RP-201919 (38.811 CR0007) | https://www.3gpp.org/ftp/TSG_RAN/TSG_RAN/TSGR_89e/Docs/RP-201919.zip | `d3e028bdeb47da424f9aabdfaa693aff08ac9ee05abdc01055efc01ce83a27f6` |
| RP-201957 (38.811 CR0008) | https://www.3gpp.org/ftp/TSG_RAN/TSG_RAN/TSGR_89e/Docs/RP-201957.zip | `0f354595eedb85f2a641b8a79aebba056174be7eef153ae8f829f59b7b2e2a61` |
| RP-252622 (38.901 CR0028) | https://www.3gpp.org/ftp/TSG_RAN/TSG_RAN/TSGR_109/Docs/RP-252622.zip | `3b2753ab66a397f17d9a78d93eeec5747eedc6f5faa51b471147399fc7761ef6` |

Archived versions on the 3GPP spec archive:
- **TR 38.811:** 0.0.0–1.0.0, then 15.0.0–15.4.0 (`f00`–`f40`).
- **TR 38.901:** 1.0.0 and 1.0.1, 14.0.0–14.3.0 (including 14.1.1), 15.0.0–15.1.0, 16.0.0–16.1.0, 17.0.0, 18.0.0–18.1.0, and 19.0.0–19.5.0.

## TR 38.811 CRs, from the v15.4.0 Change history annex

| CR | TDoc | Meeting | Title, as printed | New version |
|---|---|---|---|---|
| 0001 | RP-190842 | RP-84 (2019-06) | Corrections for TR 38.811 Chapter 6 Non-Terrestrial Networks channel models | 15.1.0 |
| 0002 | RP-191750 | RP-85 (2019-09) | Correction to NTN channel models | 15.2.0 |
| 0003 | RP-191825 | RP-85 | Corrections for TR38.811 Section 6.8.2 Non-Terrestrial Networks channel models | 15.2.0 |
| 0004 | RP-191827 | RP-85 | Correction to NTN channel models (Ionospheric scintillations) | 15.2.0 |
| 0005 | RP-191835 | RP-85 | CR TR 38.811 Section 6.9.2 and 5.3.4 | 15.2.0 |
| **0006** | **RP-200717** | RP-88e (2020-07) | Correction for inconsistent shadow fading parameters in NTN rural scenario | **15.3.0** |
| **0007** | **RP-201919** | RP-89e (2020-09) | Corrected implementation for inconsistent shadow fading parameters in NTN rural scenario | **15.4.0** |
| **0008** | **RP-201957** | RP-89e (2020-09) | Correction to NTN channel model | **15.4.0** |

## Verified CR details, from the final CR documents

### CR0006 (RP-200717): status **linked, incorporated in 15.3.0**

- **Source:** Nokia and Nokia Shanghai Bell. Dated 2020-06-17, Category F, Rel-15. The CR says it was "Endorsed by RAN1#101e as R1-2004750 and liaised to RAN#88e as RP-200558".
- **Reason, quoted from the CR:** "Inconsistent shadow fading parameters for NTN rural scenario in clauses 6.6.2 and 6.7.2."
- **Change:** the duplicated shadow-fading entries in the clause 6.7.2 tables are replaced by references to clause 6.6.2. Clause affected: 6.7.2.
- **Correction to my earlier message:** the final CR text says nothing about adding Table 6.7.2-1aa. That description came from a search summary of a *draft* file. Where Table 6.7.2-1aa came from is **unverified**.

### CR0007 (RP-201919): status **linked, incorporated in 15.4.0**

- **Source:** ETSI MCC, dated 2020-09-04.
- **Reason, quoted from the CR:** "During CR implementation of RAN #88e approved CR 0006 (RP-200717) … 3 lines in tables got duplicated."
- **Change:** the obsolete "Shadow fading (SF) [dB]" lines are removed from Tables 6.7.2-1a, 6.7.2-2a and 6.7.2-3a.
- **What this shows:** a correction CR was itself implemented wrongly in a published version (15.3.0) and repaired one version later.

### CR0008 (RP-201957): status **linked, incorporated in 15.4.0**

- **Source:** ETSI MCC, dated 2020-09-09.
- **Reason, quoted from the CR:** "In v15.3.0 the cross-correlation parameter values of Table 6.7.2-4a … are not correct because they do not result in a positive definite matrix and can thus not be used. The new values have already been provided in approved CR 0002 (RP-191750). However, they have not been h[…]" The extracted text cuts off here, so the rest of the sentence was not read.
- **Change:** the corrected cross-correlations for Table 6.7.2-4a (Urban NLOS, S band) are included in the CR text.
- **What this shows:** published versions up to 15.3.0 carried unusable values in a table that simulators implement.

### TR 38.901 CR0028 (RP-252622): status **linked, incorporated in 19.1.0**

- **Change history entry:** 2025-09, RAN#109, RP-252622, CR0028, Category F, "Correction of channel modeling enhancements for 7 - 24 GHz", new version 19.1.0.
- **Final CR file:** `38901_CR0028_(Rel-19)_R1-2506543.docx`. Source to WG: InterDigital, ZTE, Sharp, Nokia. Source to TSG: R1. Dated 2025-08-25.
- **Table changes stated in the CR, among others:**
  - Table 7.3-2 subscript typo;
  - Table 7.7.5.1-1, where the ZOA scaling factors were the same as ZOD and are "changed to correct values";
  - the note reference in Table 7.7.5.1-1;
  - a typo in Table 7.8-2A;
  - duplicate numbering of Table 7.8-7;
  - updated calibration results.
- **About the draft R1-2506407 from my earlier message:** the final CR is **R1-2506543**, and R1-2506407 does not appear in the final package text. The status of R1-2506407 is **unverified**. It is not presented as the approved CR.

## Other primary facts relevant to Part B

- **TR 38.901 corrections affecting tables**, per its Change history annex:
  - 14.1.0, RP-171208: CRs 0003 (LOS probability), 0004 (scaling factor for ZOD) and 0010 (rural LSPs).
  - 14.2.0, RP-171648: CR0018 (cross-polarisation power ratios).
  - 17.1.0, RP-233727: CR0025 (CDL angle scaling).
  - 19.5.0, RP-261752: CR0043 (ZOD generation).
  - Only CR0028 was opened and read here. The others are listed from the annex and not yet read.
- **The Telco-DPR misalignment in Tables 6.7.2-2a/2b** (`openntn-audit/REPORT.md`) involves the same table family that CR0006 and CR0007 changed. **No causal link is claimed.** The corpus version of Telco-DPR is not identified.

## Use

These CRs give expert-authored ground truth for cases where a value depends on the version:
- Table 6.7.2-4a cross-correlations differ between 15.3.0 and 15.4.0;
- the shadow-fading rows of Tables 6.7.2-1a/2a/3a change across 15.2.0, 15.3.0 and 15.4.0;
- the ZOA scaling factors in TR 38.901 Table 7.7.5.1-1 differ between 19.0.0 and 19.1.0.

Any test set built from these follows `PROTOCOL.md` Part B, and each value has to be read from both versions of the spec before it is used.
