"""Reject common sensitive inputs rather than forwarding or logging them."""
import re
from services import ServiceError

PRIVATE = re.compile(
    r"(?ix)[^\s@]{1,128}@[^\s@]{1,254}|(?:\+?\d[ .()\-]*){10,}"
    r"|(?:bearer|basic)\s+\S+|(?:sk-|gh[pousr]_|github_pat_|eyJ|AKIA)[\w./+=-]{6,}"
    r"|[a-z\d_+/=-]{32,}|://[^/\s:]+:[^/\s@]+@"
    r"|(?:pass(?:word|wd)|парол\w*|құпия\s*сөз\w*|secret|api[_ -]?key|token|токен|cookie|authorization)"
    r"\s*(?:[=:]|is\b|мой\b|\s+)\s*\S+"
    r"|(?:my\s+name\s+is|меня\s+зовут|менің\s+атым|home\s+address|мой\s+адрес|мекенжайым)\s+\S+"
)


def checked(value):
    if "\x00" in value or PRIVATE.search(value):
        raise ServiceError("invalid-data", "Remove private data, credentials and contact details before sending.")
    return value
