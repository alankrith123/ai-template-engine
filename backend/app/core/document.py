"""Assemble a project's sections into one document with document-wide citation numbers.

Each section stores its own footnotes ([^1], [^2] ... pointing at its citations list).
For export they are renumbered in reading order across the whole document, and
passages from the same file and location share one reference.
"""

import re
from dataclasses import dataclass, field

from app.models import Project

_FOOTNOTE = re.compile(r"\[\^(\d+)\]")


@dataclass
class Reference:
    number: int
    filename: str
    location: str
    snippet: str


@dataclass
class AssembledSection:
    title: str
    text: str  # markdown with document-wide [^n] markers; "" if not written yet


@dataclass
class AssembledDocument:
    title: str
    description: str
    sections: list[AssembledSection] = field(default_factory=list)
    references: list[Reference] = field(default_factory=list)

    @property
    def has_content(self) -> bool:
        return any(s.text for s in self.sections)


def assemble(project: Project) -> AssembledDocument:
    doc = AssembledDocument(title=project.name, description=project.description)
    numbers: dict[tuple, int] = {}

    for section in sorted(project.sections, key=lambda s: s.position):
        local = {c.get("number"): c for c in (section.citations or [])}

        def renumber(match: re.Match) -> str:
            citation = local.get(int(match.group(1)))
            if citation is None:
                return ""  # dangling marker (e.g. hand-edited text)
            key = (citation.get("document_id") or citation.get("filename"), citation.get("location", ""))
            if key not in numbers:
                numbers[key] = len(numbers) + 1
                doc.references.append(
                    Reference(numbers[key], citation.get("filename", ""), citation.get("location", ""), citation.get("snippet", ""))
                )
            return f"[^{numbers[key]}]"

        text = _FOOTNOTE.sub(renumber, section.content or "").strip()
        text = re.sub(r"(\[\^\d+\])(?:\1)+", r"\1", text)  # same reference twice in a row
        doc.sections.append(AssembledSection(section.title, text))
    return doc


def reference_label(ref: Reference) -> str:
    return f"{ref.filename}, {ref.location}" if ref.location else ref.filename
