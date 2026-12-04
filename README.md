# ClauseAtlas

**Find the token matches that every minimum-edit alignment must preserve.**

[![GenVM checks](https://github.com/ehsanisildur-ux/clause-atlas/actions/workflows/checks.yml/badge.svg)](https://github.com/ehsanisildur-ux/clause-atlas/actions/workflows/checks.yml)
[Contract source](contracts/clause_atlas.py) · [Direct tests](tests/direct) · [Submission](SUBMISSION.md)

[StudioNet contract](https://explorer-studio.genlayer.com/address/0x61BC37bEb9DFe8bc70C3C97E1b4F06079495e560) · [Proof journal](proofs/studionet.json) · [Hosted deployment](https://github.com/ehsanisildur-ux/clause-atlas/actions/runs/47357986240)

Repeated words can produce many equally short diffs. ClauseAtlas compares the abstracts of an RFC and its declared replacement. It gives reviewers and downstream contracts a deterministic answer about which old and new token positions match in every, some, or no minimum insertion/deletion alignment.

```mermaid
flowchart LR
    S[Official RFC Editor text] --> L[Leader fetches both RFCs]
    S --> V[Each validator refetches both RFCs]
    L --> R[Compute all optimal token pair families]
    V --> E{Check every pair and source digest}
    R --> E
    E --> I[Store immutable comparison]
    I --> Q[Query any token pair]
```

## Evidence and consensus

Anyone may call `record(old_rfc, new_rfc)`. The leader and each validator independently fetch both text documents from the fixed RFC Editor origin. They verify the document numbers and the later document's `Obsoletes` header, then normalize the abstract to case-insensitive NFC tokens. Hyphens and apostrophes between alphanumeric characters stay inside a token. Each abstract can contain up to 160 normalized tokens.

The custom validator recomputes the full result and requires exact equality. Agreement covers the evidence digests, edit distance, rank counts, forced matches, and every possible pair. Each validator reads the complete source abstracts before comparing results. [GenLayer equivalence principle](https://docs.genlayer.com/developers/intelligent-contracts/equivalence-principle) · [RFC Editor archive](https://www.rfc-editor.org/retrieve/)

## Algorithm

Let `L` be the length of the longest common subsequence. For an equal-token pair `(i, j)`, compute the best match length strictly before it and strictly after it. The pair occurs in an optimal alignment exactly when those lengths plus one equal `L`. Its match rank equals the prefix length plus one, so a rank with one candidate makes that pair mandatory. Two dynamic-programming tables account for all such pairs in `O(mn)` time and space. The minimum edit count is `m + n − 2L`, with one unit per insertion or deletion.

The record stores SHA-256 of each space-joined token stream, a compact hexadecimal bit mask per old token, and the required pair or `null` at each match rank. Bit `j` of row `i`, counted from the least significant bit, means the pair can occur in a minimum-edit alignment. Token offsets are zero-based. The stored rank arrays start at rank one.

| Method | Result |
| --- | --- |
| `record(old_rfc, new_rfc)` | Verify, compute, and store a comparison, or return the existing record. |
| `get_comparison(old_rfc, new_rfc)` | Read the immutable result by ordered RFC numbers. |
| `classify(old_rfc, new_rfc, old_index, new_index)` | Read `forced`, `possible`, or `impossible`. Absent records and invalid offsets return `null`. |

## StudioNet demonstration

RFC 5322 replaces RFC 2822, both titled *Internet Message Format*. Their abstracts normalize to 58 and 70 tokens. The best alignment retains 51 matches and costs 26 edits. Four match ranks have multiple candidates. [RFC 2822](https://www.rfc-editor.org/rfc/rfc2822.html) · [RFC 5322](https://www.rfc-editor.org/rfc/rfc5322.html)

| Old index | New index | Classification |
| --- | --- | --- |
| 0 | 0 | `forced` |
| 28 | 32 | `possible` |
| 0 | 26 | `impossible` |

| Finalized transaction | Agree votes |
| --- | --- |
| [Deploy](https://explorer-studio.genlayer.com/tx/0xe7bba275082564932be81a22903a123b315c1528cb2fbd0158e8412751bc3750) | 3 of 5 |
| [Record RFC 2822 → RFC 5322](https://explorer-studio.genlayer.com/tx/0xbfb2065eda3345ff2d6ef7f0a0149b8f10febc82a5b3977afd17dd7227fc41df) | 3 of 5 |

## Reproduce

```sh
python -m pip install -r requirements-dev.txt
genvm-lint download --version v0.2.16
genvm-lint check contracts/clause_atlas.py
python -m pytest tests/direct -q
npm ci
npm run preflight
```

Run `npm run verify` to check deployed source bytes, both finalized receipts, the independently computed alignment, and all three onchain pair queries. [GenVM lint and eight tests](https://github.com/ehsanisildur-ux/clause-atlas/actions/runs/47357487841)
