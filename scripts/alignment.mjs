import assert from "node:assert/strict";
import { createHash } from "node:crypto";

export const pair = [2822, 5322];
export const sha = value => createHash("sha256").update(value).digest("hex");

export function canonical(value) {
  if (typeof value === "bigint") return Number(value);
  if (Array.isArray(value)) return value.map(canonical);
  if (value instanceof Map) return canonical(Object.fromEntries(value));
  if (value !== null && typeof value === "object") {
    return Object.fromEntries(Object.keys(value).sort().map(key => [key, canonical(value[key])]));
  }
  return value;
}

async function published(number) {
  const response = await fetch(`https://www.rfc-editor.org/rfc/rfc${number}.txt`, {
    signal: AbortSignal.timeout(22_000),
  });
  assert(response.ok, `RFC Editor HTTP ${response.status}`);
  const lines = (await response.text()).replace(/\r\n|\f/g, token => token === "\f" ? "" : "\n").split("\n");
  const heading = lines.findIndex(line => line.trimEnd() === "Abstract");
  assert(heading > 0);
  const end = lines.findIndex((line, index) => index > heading && /^\S/.test(line));
  assert(end > heading);
  const header = lines.slice(0, heading);
  const identifier = header.find(line => line.startsWith("Request for Comments:"));
  assert.equal(Number(identifier?.split(/\s+/)[3]), number);
  const obsolete = header.find(line => line.startsWith("Obsoletes:"));
  const predecessors = (obsolete?.slice(10).trimStart().match(/^\d+(?:,\s*\d+)*/) ?? [""])[0]
    .split(",").filter(Boolean).map(Number);
  const abstract = lines.slice(heading + 1, end).join(" ").normalize("NFC").replaceAll("’", "'").toLowerCase();
  const tokens = abstract.match(/[\p{L}\p{N}]+(?:[-'][\p{L}\p{N}]+)*/gu);
  assert(tokens?.length && tokens.length <= 160);
  return { tokens, predecessors };
}

function editPrefix(left, right) {
  const table = Array.from({ length: left.length + 1 }, () => new Uint16Array(right.length + 1));
  for (let i = 0; i <= left.length; i++) table[i][0] = i;
  for (let j = 0; j <= right.length; j++) table[0][j] = j;
  for (let i = 1; i <= left.length; i++) {
    for (let j = 1; j <= right.length; j++) {
      const keep = left[i - 1] === right[j - 1] ? table[i - 1][j - 1] : Infinity;
      table[i][j] = Math.min(keep, table[i - 1][j] + 1, table[i][j - 1] + 1);
    }
  }
  return table;
}

export async function independentlyAlign(rfcPair = pair) {
  const [old_rfc, new_rfc] = rfcPair;
  const [older, newer] = await Promise.all(rfcPair.map(published));
  assert(newer.predecessors.includes(old_rfc));
  const left = older.tokens, right = newer.tokens;
  const old_count = left.length, new_count = right.length;
  const prefix = editPrefix(left, right);
  const suffix = editPrefix(left.toReversed(), right.toReversed());
  const edit_distance = prefix[old_count][new_count];
  const lcs_length = (old_count + new_count - edit_distance) / 2;
  const byRank = Array.from({ length: lcs_length }, () => []);
  const rows = Array(old_count).fill(0n);
  let impossible = null;
  for (const [i, old] of left.entries()) {
    for (const [j, next] of right.entries()) {
      if (old !== next) continue;
      const editBefore = prefix[i][j];
      if (editBefore + suffix[old_count - 1 - i][new_count - 1 - j] !== edit_distance) {
        impossible ??= [i, j];
        continue;
      }
      rows[i] |= 1n << BigInt(j);
      byRank[(i + j - editBefore) / 2].push([i, j]);
    }
  }
  const forced_by_rank = byRank.map(pairs => pairs.length === 1 ? pairs[0] : null);
  const forced = forced_by_rank.find(Boolean);
  const possible = byRank.find(pairs => pairs.length > 1)?.[0];
  const comparison = canonical({ old_rfc, new_rfc, old_count, new_count, lcs_length, edit_distance,
    old_tokens_sha256: sha(left.join(" ")), new_tokens_sha256: sha(right.join(" ")),
    forced_by_rank, candidate_pairs_by_rank: byRank.map(pairs => pairs.length),
    possible_rows_hex: rows.map(mask => mask.toString(16)) });
  return { comparison, samples: { forced, possible, impossible } };
}
