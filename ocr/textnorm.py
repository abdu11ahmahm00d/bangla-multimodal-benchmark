"""Normalise a VLM hypothesis into plain transcribed text.

Motivation
----------
Some vision-language models are trained to emit *document markup* rather than a
bare transcription. Nanonets-OCR2, for example, returns structures such as

    <table><tr><td><img>Illustration of a human body ...</img></td>
    <td>শ্বাস গ্রহণ বা প্রশ্বাস</td></tr></table>

The markup is not a transcription of the text visible in the figure, so scoring
the raw output against a human-verified reference measures output *format* as
much as reading *ability*.

This module extracts the text content so that a markup-emitting model is
measured on the same thing as a plain-transcription model.

Fairness guarantee
------------------
`strip_markup` is a strict no-op when the text contains no markup tags. It
returns the input string byte-for-byte unchanged in that case. Models that
transcribe plainly (qwen3vl-8b, qwen3.5-4b, gemma-4-e4b, qwen3vl-4b-thinking,
dots.ocr, Tesseract) are therefore unaffected, which is what makes the
before/after comparison legitimate rather than a model-specific favour.
"""

import html
import re

# Blocks whose entire content is a description or source, not visible text.
# Dropped wholesale: an <img> block describes a figure, it does not transcribe
# lettering on it; a <mermaid> block is diagram source code.
_BLOCKS = re.compile(
    r'<\s*(img|mermaid)\b[^>]*>.*?<\s*/\s*\1\s*>',
    re.IGNORECASE | re.DOTALL,
)

# Self-closing or unterminated block openers with no close tag.
_BLOCKS_OPEN = re.compile(
    r'<\s*(img|mermaid)\b[^>]*>.*\Z',
    re.IGNORECASE | re.DOTALL,
)

# Any tag at all.
_TAG = re.compile(r'<\s*/?\s*[a-zA-Z][^>]*>', re.DOTALL)

# Tags that imply a line break in the rendered document.
_LINEBREAK_TAGS = re.compile(
    r'<\s*/\s*(td|th|tr|thead|tbody|br|p|div|li)\s*>'
    r'|<\s*br\s*/?\s*>',
    re.IGNORECASE,
)


def strip_markup(text):
    """Return the plain-text content of a possibly-marked-up hypothesis.

    Returns `text` unchanged (identical object contents) when no markup is
    present, so the function is safe to apply uniformly to every system.
    """
    if not text:
        return text
    if not _TAG.search(text):
        return text

    s = _BLOCKS.sub('\n', text)
    s = _BLOCKS_OPEN.sub('\n', s)
    s = _LINEBREAK_TAGS.sub('\n', s)
    s = _TAG.sub('', s)
    s = html.unescape(s)

    lines = [ln.strip() for ln in s.splitlines()]
    lines = [ln for ln in lines if ln]
    return '\n'.join(lines)


def has_markup(text):
    """True if `text` contains anything that looks like a markup tag."""
    return bool(text) and bool(_TAG.search(text))
