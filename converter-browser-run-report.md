# Converter HTML — Isolated Browser Run Report

Date: 2026-12-23 (Asia/Bangkok)
Subject: `bin-evidence/restored.html` (identical bytes to `Converter-BNS1(7).html` and `Converter-BNS1.recovered.html` in `bin.zip`)
File SHA-256: `6e8ab03262d56a6a7d8465da8c6725956de56126de6c3c9aab8be7aaac91f2f9`

## Isolation and method

- Copied the HTML to a scratch run directory; the workspace original was not modified.
- Served only on `http://127.0.0.1:<ephemeral-port>/restored.html` (loopback, secure context = true, `crypto.subtle` available).
- Headless Chromium via Playwright (Python). No external network requests: the only requests recorded were the two loads of the local page itself. No failed requests, no console messages, no page errors.
- Before running, the inline script (7,719 chars) was read statically. It contains a display routine and tab/language handlers only — **no test runner**. On load and on every tab switch it calls `crypto.subtle.digest("SHA-256", ...)` over the payload and the full frame, then compares with the header digest. This browser recomputation is the part actually executed here.
- All three tabs were clicked and captured (English), plus a fresh default-load check (Russian, the page default). Screenshots and raw extracted DOM JSON are preserved in `converter-browser-run/`.

## Actual browser results

| Tab | Header digest (h1) | Browser-recomputed payload hash (h2) | Browser-recomputed frame hash (h3) | Browser verdict text | Fields shown |
|---|---|---|---|---|---|
| As received (`raw`) | `f55d54c5a9e0ca7451774db02163adc410a7f5b4c1b8ecd63ae00cd2b00f27ae` | same as header — **matches** | `54eafea6e93abd236422b87fa123a8c6fb5abf9a6782d1f2d0d4e3bf35b71075` | "The browser recalculated the SHA-256 hash. It matches the header." | 出口#1, 007#2, 007#3, Выход#4, Exit#5 |
| Match layout (`aligned`) | `d7a6f20adcca5c82b5412b6d75963479e9fcd4b478e771e3e85a41c3200293eb` | same as header — **matches** | `16d7b0dc78e4f1b0a7d073e93672fb33b830b0b22527c20df164024a29ac7f12` | matches the header | 007#2, Exit#5, Выход#4, 出口#1, 007#3 |
| Flip one bit (`bad`) | `f55d54c5a9e0ca7451774db02163adc410a7f5b4c1b8ecd63ae00cd2b00f27ae` | `9e686d82316a0dbb93d35e4892d30f97702a5d17ffa13499dd215899bd5a2468` — **differs** | `1d48b0f2cdf37a73e717efafc79d769f3246702786c1809d04136e8afce8d398` | "It differs from the header." (result panel gets `error` class) | 出口#1, **006**#2, 007#3, Выход#4, Exit#5 |

Other observed behaviour, consistent with the script logic:

- Aligned tab: reading positions 2, 5, 4, 1, 3 in order reproduces the layout `007, Exit, Выход, 出口, 007`. Bit strip shows `00110111` (unchanged `7`).
- Damaged tab: first field shows `006` highlighted; bit strip shows `00110110` — last bit flipped 1 → 0. Verdict heading: "Damage detected".
- Default (Russian) load: `crypto.subtle` present, secure context true, check text reports the recomputed data matches the header for the initially selected record.
- Every browser-recomputed frame hash (h3) above equals the full-frame SHA-256 computed independently in Python in the previous static inspection. The two methods agree.

## What "31 of 31 tests passed" means here — and what it does not

The footer string "Local run · 2 of 2 originals recovered · 31 of 31 tests passed" is a **static text embedded in the page's translation table**. This page contains no test suite and executes no tests on load; therefore this browser run does **not** re-verify a 31/31 test claim, and that claim remains REPORTED, not VERIFIED_LOCAL by this run. The page's own scope note says the same in substance: results come from a local Converter run, with a separate browser SHA-256 check when available, and BNS1 cannot establish authorship.

What this run does verify, within its scope: the page loads cleanly in headless Chromium, parses the three embedded BNS1 records, applies the 2,5,4,1,3 mapping, flips exactly the displayed bit, and its `crypto.subtle` recomputation matches both the embedded header digests (records 1–2) and the mismatch (record 3), cross-agreeing with the earlier Python byte inspection.

## Not performed / not claimed

- Native Converter CLI was not run; no recovered files were written by the converter.
- No mesh/sphere correctness, MCP deployment, Thai usage/server location, or authorship conclusion follows from this run.
- Screenshots prove rendering at capture time only; the DOM/JSON record in `converter-browser-run/results.json` is the primary evidence.

## Overall

VERIFIED_LOCAL (browser SHA-256 recomputation and UI behaviour, localhost headless Chromium, 2026-12-23) for the table above. The embedded "31/31 tests" receipt remains REPORTED. Overall package status remains PARTIAL_VERIFICATION.
