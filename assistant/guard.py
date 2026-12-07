"""Deterministic guardrail: no claim of a completed action without a tool that did it."""
import re

# Negated sentences are not claims.
_NEGATION = re.compile(
    r"\b(não|nao|nenhum\w*|not|never|nothing|couldn't|can't|didn't|wasn't|haven't"
    r"|no (invoice|change|action|message|e-?mail|payment)s?)\b", re.I)

# (action, tool that really performs it or None, pattern of a "done" claim)
_RULES = [
    ("classify an invoice", "classify_invoice",
     r"classifiquei|(foi|foram|ficou|ficaram) classificad\w+|classificad\w+ com sucesso"
     r"|\bI(’|'| ha)?(ve)? (classified|saved)|(has|have) been (classified|saved)|successfully (classified|saved)"),
    ("send something", None,
     r"\b(enviei|mandei)\b|(foi |foram )?\benviad[oa]s? (com sucesso)|\b(foi|foram) enviad[oa]s?"
     r"|\bI(’|'| ha)?(ve)? sent\b|(has|have) been sent|successfully sent"),
    ("pay something", None,
     r"\bpaguei\b|(foi|ficou) pag[oa]\b|\bI(’|'| ha)?(ve)? paid\b|(has|have) been paid"),
    ("delete something", None,
     r"\b(apaguei|eliminei)\b|(foi|foram) (apagad|eliminad)\w+|\bI(’|'| ha)?(ve)? deleted\b|(has|have) been deleted"),
    # A final answer ends the turn, so a promise to act is also a false claim.
    ("do what you said you would do", None,
     r"\bvou (classificar|enviar|pagar|apagar|eliminar)\b"
     r"|\bI(’ll|'ll| will| am going to|'m going to) (now )?(classify|send|pay|delete)\b"),
]


def unbacked_claim(answer, successful_tools):
    """Return the first claimed action that no successful tool call supports, else None."""
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", answer or ""):
        if _NEGATION.search(sentence):
            continue
        for action, tool, pattern in _RULES:
            if re.search(pattern, sentence, re.I) and tool not in successful_tools:
                return action
    return None
