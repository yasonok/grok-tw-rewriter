"""grok-tw-rewriter: make AI-flavoured Chinese read like a person wrote it.

The offline pass is deterministic: a Taiwan term table, full width punctuation
for Chinese sentences and a small list of filler phrases. The optional second
pass asks a chat model to tighten the wording without changing facts.
"""

__version__ = "1.0.0"

__all__ = ["__version__"]
