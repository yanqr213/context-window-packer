import math
import re


WORD_RE = re.compile(r"[A-Za-z0-9_]+|[^\sA-Za-z0-9_]", re.UNICODE)


def estimate_tokens(text):
    """Return a conservative, tokenizer-free token estimate."""
    if not text:
        return 0
    words = len(WORD_RE.findall(text))
    chars = len(text)
    char_estimate = int(math.ceil(chars / 4.0))
    return max(1, int(math.ceil((words + char_estimate) / 2.0)))
