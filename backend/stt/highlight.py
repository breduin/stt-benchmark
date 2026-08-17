from __future__ import annotations

import re
from difflib import SequenceMatcher

_PUNCT = re.compile(r"[^\w]+", re.UNICODE)


def tokenize(text: str) -> list[str]:
    return re.findall(r"\S+", text or "")


def normalize(token: str) -> str:
    value = token.lower().replace("ё", "е")
    return _PUNCT.sub("", value)


def _align_pair(left: list[str], right: list[str]) -> list[tuple[int | None, int | None]]:
    matcher = SequenceMatcher(a=left, b=right, autojunk=False)
    columns: list[tuple[int | None, int | None]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                columns.append((i1 + offset, j1 + offset))
        elif tag == "replace":
            length = max(i2 - i1, j2 - j1)
            for offset in range(length):
                left_idx = i1 + offset if offset < (i2 - i1) else None
                right_idx = j1 + offset if offset < (j2 - j1) else None
                columns.append((left_idx, right_idx))
        elif tag == "delete":
            for idx in range(i1, i2):
                columns.append((idx, None))
        elif tag == "insert":
            for idx in range(j1, j2):
                columns.append((None, idx))
    return columns


def _consensus(columns: list[list[int | None]], seqs: list[list[str]]) -> list[str]:
    tokens: list[str] = []
    for column in columns:
        counts: dict[str, int] = {}
        for seq_idx, token_idx in enumerate(column):
            if token_idx is None:
                continue
            token = seqs[seq_idx][token_idx]
            counts[token] = counts.get(token, 0) + 1
        if not counts:
            tokens.append("")
            continue
        tokens.append(max(counts.items(), key=lambda item: item[1])[0])
    return tokens


def _merge_sequence(
    columns: list[list[int | None]],
    seqs: list[list[str]],
    new_seq: list[str],
) -> list[list[int | None]]:
    consensus = _consensus(columns, seqs)
    pair = _align_pair(consensus, new_seq)
    merged: list[list[int | None]] = []
    for cons_idx, new_idx in pair:
        if cons_idx is None:
            gap = [None] * len(columns[0]) if columns else []
            gap.append(new_idx)
            merged.append(gap)
        else:
            row = list(columns[cons_idx])
            row.append(new_idx)
            merged.append(row)
    return merged


def _msa(seqs: list[list[str]]) -> list[list[int | None]]:
    if not seqs:
        return []
    if len(seqs) == 1:
        return [[i] for i in range(len(seqs[0]))]
    columns = [[left, right] for left, right in _align_pair(seqs[0], seqs[1])]
    for extra in seqs[2:]:
        columns = _merge_sequence(columns, seqs[: len(columns[0])], extra)
    return columns


def _tag_for_count(count: int, total: int) -> str:
    if total <= 1 or count == total:
        return "green"
    if count == 1:
        return "red"
    return "yellow"


def highlight_texts(texts: list[str]) -> list[list[dict[str, str]]]:
    originals = [tokenize(text) for text in texts]
    normalized = [[normalize(token) for token in tokens] for tokens in originals]
    columns = _msa(normalized)
    tags: list[list[str | None]] = [[None] * len(tokens) for tokens in originals]

    for column in columns:
        present: list[tuple[int, int, str]] = []
        for seq_idx, token_idx in enumerate(column):
            if token_idx is None:
                continue
            token = normalized[seq_idx][token_idx]
            if token == "":
                continue
            present.append((seq_idx, token_idx, token))
        if not present:
            continue
        total = len(normalized)
        for seq_idx, token_idx, token in present:
            same = sum(1 for other in present if other[2] == token)
            # sequences that have no token in this column cannot match
            tags[seq_idx][token_idx] = _tag_for_count(same, total)

    result: list[list[dict[str, str]]] = []
    for seq_idx, tokens in enumerate(originals):
        row = []
        for token_idx, token in enumerate(tokens):
            row.append({"text": token, "tag": tags[seq_idx][token_idx] or "red"})
        result.append(row)
    return result
