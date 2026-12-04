# ClauseAtlas

**Category** · Intelligent Contracts

ClauseAtlas gives standards reviewers a reproducible way to inspect an ambiguous text diff. It compares a superseded RFC's abstract with its replacement and classifies each token correspondence by whether it appears in every, some, or no minimum insertion/deletion alignment. Repeated words can yield several equally short alignments. The contract exposes those alternatives for direct queries.

The leader and validators independently retrieve both official RFCs, verify the document numbers and `Obsoletes` declaration, and normalize the full abstracts. Each validator recomputes the shortest edit distance and the complete set of optimal pairs and checks the exact recorded result. The proof tool uses an independent edit-distance calculation and checks all three classifications through contract reads.

For RFC 2822 → RFC 5322, the finalized StudioNet comparison retains 51 token matches and requires 26 edits. Four match ranks have more than one candidate. Contract reads confirm all three classifications, including an equal-token pair excluded by every minimum-edit alignment. [StudioNet contract](https://explorer-studio.genlayer.com/address/0x61BC37bEb9DFe8bc70C3C97E1b4F06079495e560) · [Finalized comparison](https://explorer-studio.genlayer.com/tx/0xbfb2065eda3345ff2d6ef7f0a0149b8f10febc82a5b3977afd17dd7227fc41df) · [Proof journal](proofs/studionet.json)

The repository includes source, the alignment derivation, and eight direct tests covering repeated tokens, bound checks, idempotence, and validator disagreement when independently fetched text changes. [Source and algorithm](README.md) · [GenVM checks](https://github.com/ehsanisildur-ux/clause-atlas/actions/runs/47357487841)
