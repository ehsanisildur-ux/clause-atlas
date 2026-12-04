# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

import hashlib
import json
import re
import unicodedata

from genlayer import *


SOURCE = "https://www.rfc-editor.org/rfc/"
MAX_TOKENS = 160
TOKEN = r"[^\W_]+(?:[-'][^\W_]+)*"


def _rfc(number: int) -> tuple[list[str], list[int]]:
    response = gl.nondet.web.get(f"{SOURCE}rfc{number}.txt")
    if response.status != 200 or len(response.body) > 750_000:
        raise gl.vm.UserError("RFC source unavailable")
    try:
        raw = response.body.decode("utf-8").replace("\r\n", "\n").replace("\f", "")
    except UnicodeError:
        raise gl.vm.UserError("Invalid RFC source encoding") from None
    title = re.search(r"(?m)^Abstract[ \t]*\n", raw[:12_000])
    if title is None:
        raise gl.vm.UserError("RFC has no supported abstract")
    header = raw[:title.start()]
    identifier = re.search(r"(?m)^Request for Comments:[ \t]*([0-9]+)\b", header)
    if identifier is None or identifier[1] != str(number):
        raise gl.vm.UserError("RFC number mismatch")
    obsoletes = re.search(r"(?m)^Obsoletes:[ \t]*([0-9]+(?:,[ \t]*(?:\n[ \t]+)?[0-9]+)*)", header)
    predecessors = [] if obsoletes is None else [int(item) for item in obsoletes[1].split(",")]
    remainder = raw[title.end():title.end() + 16_384]
    boundary = re.search(r"(?m)^\S", remainder)
    if boundary is None:
        raise gl.vm.UserError("RFC abstract boundary missing")
    abstract = unicodedata.normalize("NFC", remainder[:boundary.start()]).replace("’", "'").lower()
    tokens = re.findall(TOKEN, abstract)
    if not 1 <= len(tokens) <= MAX_TOKENS:
        raise gl.vm.UserError("RFC abstract has unsupported length")
    return tokens, predecessors


def _lcs_prefix(left: list[str], right: list[str]) -> list[list[int]]:
    scores = [[0] * (len(right) + 1) for _ in range(len(left) + 1)]
    for i, old_token in enumerate(left, 1):
        for j, new_token in enumerate(right, 1):
            if old_token == new_token:
                scores[i][j] = scores[i - 1][j - 1] + 1
            else:
                scores[i][j] = max(scores[i - 1][j], scores[i][j - 1])
    return scores


def _analyse(left: list[str], right: list[str]) -> dict:
    prefix = _lcs_prefix(left, right)
    reversed_prefix = _lcs_prefix(left[::-1], right[::-1])
    old_count, new_count = len(left), len(right)
    length = prefix[old_count][new_count]
    possible_rows = [0] * old_count
    rank_counts = [0] * length
    rank_pairs = [None] * length
    for i, old_token in enumerate(left):
        for j, new_token in enumerate(right):
            before = prefix[i][j]
            after = reversed_prefix[old_count - i - 1][new_count - j - 1]
            if old_token == new_token and before + 1 + after == length:
                possible_rows[i] |= 1 << j
                rank_pairs[before] = [i, j]
                rank_counts[before] += 1
    return {
        "old_count": old_count,
        "new_count": new_count,
        "lcs_length": length,
        "edit_distance": old_count + new_count - 2 * length,
        "forced_by_rank": [pair if count == 1 else None for count, pair in zip(rank_counts, rank_pairs)],
        "candidate_pairs_by_rank": rank_counts,
        "possible_rows_hex": [format(row, "x") for row in possible_rows],
    }


def _digest(tokens: list[str]) -> str:
    return hashlib.sha256(" ".join(tokens).encode("utf-8")).hexdigest()


class ClauseAtlas(gl.Contract):
    comparisons: TreeMap[str, str]

    def __init__(self):
        pass

    @gl.public.write
    def record(self, old_rfc: u256, new_rfc: u256) -> dict:
        if not 1 <= old_rfc < new_rfc <= 99_999:
            raise gl.vm.UserError("Expected increasing RFC numbers")
        old, new = int(old_rfc), int(new_rfc)
        key = f"{old}/{new}"
        if key in self.comparisons:
            return json.loads(self.comparisons[key])

        def evaluate() -> str:
            new_tokens, predecessors = _rfc(new)
            if old not in predecessors:
                raise gl.vm.UserError("New RFC does not declare the older RFC obsolete")
            old_tokens, _ = _rfc(old)
            result = _analyse(old_tokens, new_tokens)
            result.update({"old_rfc": old, "new_rfc": new, "old_tokens_sha256": _digest(old_tokens),
                           "new_tokens_sha256": _digest(new_tokens)})
            return json.dumps(result, sort_keys=True, separators=(",", ":"))

        def validate(leader) -> bool:
            if not isinstance(leader, gl.vm.Return):
                return False
            try:
                return leader.calldata == evaluate()
            except gl.vm.UserError:
                return False

        result = gl.vm.run_nondet_unsafe(evaluate, validate)
        self.comparisons[key] = result
        return json.loads(result)

    @gl.public.view
    def get_comparison(self, old_rfc: u256, new_rfc: u256) -> dict | None:
        key = f"{old_rfc}/{new_rfc}"
        return json.loads(self.comparisons[key]) if key in self.comparisons else None

    @gl.public.view
    def classify(self, old_rfc: u256, new_rfc: u256, old_index: u256, new_index: u256) -> str | None:
        profile = self.get_comparison(old_rfc, new_rfc)
        if profile is None or old_index >= profile["old_count"] or new_index >= profile["new_count"]:
            return None
        possible = int(profile["possible_rows_hex"][old_index], 16) & (1 << int(new_index))
        if not possible:
            return "impossible"
        return "forced" if [old_index, new_index] in profile["forced_by_rank"] else "possible"
