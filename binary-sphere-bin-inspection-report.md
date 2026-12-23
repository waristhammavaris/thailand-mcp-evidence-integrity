# Binary Sphere / bin.zip — Local Inspection Report

Date: 2026-12-23 (Asia/Bangkok)
Scope: read-only byte inspection. No JavaScript was executed, no converter CLI was run, and no original attachment bytes were modified.

## Attachments received this turn

| File (as named) | Bytes | SHA-256 | Type / dimensions |
|---|---:|---|---|
| Binary_Sphere_Consolidated2.jpg | 242,661 | `63f3bc78ab723ba683a420fe5a85a12dc8a31560f8483f64a5e4901c491e05b0` | JPEG, 760 × 760 |
| Binary_Native_Sphere_Master5.jpg | 242,661 | `63f3bc78ab723ba683a420fe5a85a12dc8a31560f8483f64a5e4901c491e05b0` | JPEG, 760 × 760 |
| file_0000000003048208b9fa0700fa271f6c.jpg | 242,661 | `63f3bc78ab723ba683a420fe5a85a12dc8a31560f8483f64a5e4901c491e05b0` | JPEG, 760 × 760 |
| bin.zip | 85,339 | `b5ab518d65f364c130661778093784b40a6c9a9f8c53d0b3ceb13c998c7e9a41` | ZIP, 9 files + 1 directory, CRC ok |

Verified: all three JPGs are byte-identical despite different names. Visually each shows the same dotted sphere wireframe with a straight line and central blue dot. Identical bytes prove duplicate content; they do not prove three distinct masters, mesh correctness, or MCP deployment. These JPEGs are not the earlier reported GIFs (2,848,500 bytes, 48 frames, SHA-256 `ab56e33d...1322f01`) — different format, size, and hash.

## bin.zip contents (deduplicated by SHA-256)

- HTML group — 19,589 bytes, SHA-256 `6e8ab03262d56a6a7d8465da8c6725956de56126de6c3c9aab8be7aaac91f2f9`
  - `Converter-BNS1(7).html`, `Converter-BNS1.recovered.html`, `restored.html` (3 names, 1 unique byte content)
- Binary group — 19,633 bytes, SHA-256 `cc0ddd2c8d82ee853ea3740414b0707af3b0af820c37fb150187eb3290222d3c`
  - `Converter-BNS1-1.bns1`, `Converter-BNS1-2.bns1`, `Converter-BNS1.bin`, `Converter-BNS1.bns`, `Converter-BNS1.bns1` (5 names, 1 unique byte content; extensions differ, bytes do not)
- Nested ZIP — `Converter-BNS1-evidence-2026-12-21.zip`, 22,290 bytes, SHA-256 `6988da516b3159a45f6aba053ed17dad10c79f893c42f581bd961edcb5392763`
  - Contains `Converter-BNS1.bns1` (same hash as above), `README.md` (39,945 bytes, SHA-256 `bf78ea688973be8798e19a3fcf2fdcc82a253d52ede27a4ddb2043aca05ec15f`), `SHA256SUMS`, `verification.json`
  - `SHA256SUMS` entries match the extracted files computed here. `verification.json` matches on magic, payload size, and payload SHA-256 (see below); it states `github_publication: not performed`.

No absolute or `..` traversal entries in either ZIP.

## BNS1 frame verification (independent, this run)

Single-frame file `Converter-BNS1.bns1` (19,633 bytes):

- Bytes 0–3: magic `BNS1`
- Bytes 8–11 (big-endian u32): declared payload length 19,589
- Bytes 12–43: raw SHA-256 of payload
- Bytes 44–end: payload, which is byte-identical to `restored.html`
- Payload SHA-256 computed here: `6e8ab03262d56a6a7d8465da8c6725956de56126de6c3c9aab8be7aaac91f2f9` — matches the header digest and `verification.json`

Overhead is therefore 44 bytes for this frame (19,633 − 19,589), consistent in format with the smaller records below.

## Embedded Base64 records in the HTML (static extraction only)

The HTML (`<title>Converter • BNS1</title>`, one `<script>` block, **not executed**) contains three Base64 tokens of length 112. Decoded statically:

| Record | Total | Declared payload | Header digest = payload SHA-256? | Note |
|---|---:|---:|---|---|
| 1 | 84 bytes | 40 bytes | Yes (`f55d54c5...f27ae`) | payload contains `007,007` |
| 2 | 84 bytes | 40 bytes | Yes (`d7a6f20a...293eb`) | different field order, own valid digest |
| 3 | 84 bytes | 40 bytes | **No** — header repeats record 1's digest, payload hash is `9e686d82...2468` | damaged copy of record 1 |

- Record 3 vs record 1: exactly **1 byte differs** (offset 56, `0x37` → `0x36`, ASCII `7` → `6`, i.e. `007` → `006`), which is **exactly 1 bit**. This independently matches the earlier report's claim.
- Records 1 and 2 both matching their own header digests matches the earlier report's "two original payloads match" claim for this HTML file.
- The HTML's internal test claims (e.g. a 31/31 suite referenced earlier) were **not rerun**; browser JavaScript was not executed.

## Garbled fragment in this turn's message

```
from'.gitignor'import_git_init_gitignore_execution_.
```

Not valid Python syntax (unbalanced quoting, truncated identifiers). Treated as unresolved/corrupted data: not executed, not merged into `init_git.py`, which remains as previously verified.

## Preserved in workspace

- `Binary_Sphere_Consolidated2.jpg` — one representative copy (the other two attachments are byte-identical)
- `bin-evidence/` — extracted `bin.zip` files plus nested-evidence contents. Note: the existing `.gitignore` ignores `*.zip`, `*.bin`, `*.bns1`, and `*.recovered.html`, so Git status will not show every file even though they exist locally.

## Overall

PARTIAL_VERIFICATION, narrowed as follows:
- VERIFIED HERE: JPG duplicate identity (760 × 760, one unique SHA-256), ZIP integrity, duplicate grouping in `bin.zip`, BNS1 single-frame header/payload/hash, and the three embedded 84-byte records including the 1-bit damage in record 3.
- NOT VERIFIED: mesh correctness/adjacency, any MCP deployment, Thai usage or server location, authorship, browser/converter execution, and GitHub publication (nested `verification.json` also states publication was not performed).
