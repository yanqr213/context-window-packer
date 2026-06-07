import hashlib
import re


WORD_RE = re.compile(r"[A-Za-z0-9_]+")


def suppress_near_duplicates(candidates, threshold):
    seen_hashes = {}
    signatures = []
    for candidate in candidates:
        if candidate.excluded_reasons:
            continue
        digest = hashlib.sha256(normalize_text(candidate.text).encode("utf-8")).hexdigest()
        if digest in seen_hashes:
            candidate.duplicate_of = seen_hashes[digest]
            candidate.excluded_reasons.append("duplicate of %s" % candidate.duplicate_of)
            continue
        seen_hashes[digest] = candidate.rel_path
        signature = shingle_signature(candidate.text)
        for other_path, other_signature, other_size in signatures:
            if not comparable_size(candidate.char_count, other_size):
                continue
            if jaccard(signature, other_signature) >= threshold:
                candidate.duplicate_of = other_path
                candidate.excluded_reasons.append("near-duplicate of %s" % other_path)
                break
        if not candidate.excluded_reasons:
            signatures.append((candidate.rel_path, signature, candidate.char_count))


def normalize_text(text):
    return "\n".join(line.strip() for line in text.lower().splitlines() if line.strip())


def shingle_signature(text):
    words = WORD_RE.findall(text.lower())
    if len(words) < 4:
        return set(words)
    values = set()
    for index in range(0, len(words) - 3):
        values.add(" ".join(words[index:index + 4]))
    return values


def comparable_size(left, right):
    if not left or not right:
        return True
    ratio = float(left) / float(right)
    return 0.75 <= ratio <= 1.35


def jaccard(left, right):
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    return float(len(left.intersection(right))) / float(len(left.union(right)))
