# ClauseAtlas

**Category** · Intelligent Contracts

ClauseAtlas gives standards reviewers a reproducible way to inspect an ambiguous text diff. It compares a superseded RFC's abstract with its replacement and classifies each token correspondence by whether it appears in every, some, or no minimum insertion/deletion alignment. Repeated words can yield several equally short alignments. The contract exposes those alternatives for direct queries.

The leader and validators independently retrieve both official RFCs, verify the document numbers and `Obsoletes` declaration, and normalize the full abstracts. Each validator recomputes the shortest edit distance and the complete set of optimal pairs and checks the exact recorded result. The proof tool uses an independent edit-distance calculation and checks all three classifications through contract reads.

For RFC 2822 → RFC 5322, the best alignment retains 51 token matches and requires 26 edits. Four match ranks have more than one candidate, which the contract preserves in its stored index. [Source and algorithm](README.md) · [Contract](contracts/clause_atlas.py)
