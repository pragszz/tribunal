"""The charge sheet format (docs/SPEC.md, section 6)."""

import json
from pathlib import Path
from typing import Annotated, Mapping

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from app.limits import length, too_long

# Fixed by the course. A charge sheet cannot change them.
ALLOWED_VERDICTS = ("JUSTIFIED", "NOT JUSTIFIED")

DEFAULT_CASE = Path(__file__).parent / "cases" / "trb-js-001.json"

RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
RequiredItems = Annotated[list[RequiredText], Field(min_length=1)]


class ChargeSheet(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: RequiredText
    source: RequiredText
    defendant: RequiredText
    deceased: RequiredText
    what_happened: RequiredText
    question: RequiredText
    type_of_judgment: RequiredText
    agreed_facts: RequiredItems
    open_questions: RequiredItems
    note_to_judges: RequiredText
    evidence_rules: RequiredItems


# Form order, labels and kind of input. "list" fields hold one item per line.
FIELDS = (
    {"name": "case_id", "label": "Case ID", "kind": "line"},
    {"name": "source", "label": "Source", "kind": "line"},
    {"name": "defendant", "label": "Defendant", "kind": "line"},
    {"name": "deceased", "label": "Deceased", "kind": "line"},
    {"name": "what_happened", "label": "What happened", "kind": "text"},
    {"name": "question", "label": "Question", "kind": "text"},
    {"name": "type_of_judgment", "label": "Type of judgment", "kind": "text"},
    {"name": "agreed_facts", "label": "Agreed facts", "kind": "list"},
    {"name": "open_questions", "label": "Open questions", "kind": "list"},
    {"name": "note_to_judges", "label": "Note to the judges", "kind": "text"},
    {"name": "evidence_rules", "label": "Evidence rules", "kind": "list"},
)

# The most characters allowed in 1 field of each kind.
LENGTH_LIMITS = {"line": 200, "text": 1_000, "list": 3_000}


def load_default() -> ChargeSheet:
    return ChargeSheet.model_validate(json.loads(DEFAULT_CASE.read_text("utf-8")))


def to_form(sheet: ChargeSheet) -> dict[str, str]:
    """Turn a charge sheet into the text shown in each form field."""
    return {
        name: "\n".join(value) if isinstance(value, list) else value
        for name, value in sheet.model_dump().items()
    }


def from_form(form: Mapping[str, str]) -> tuple[ChargeSheet | None, dict[str, str]]:
    """Return the charge sheet, or None with one message for each invalid field."""
    data: dict[str, object] = {}
    long: dict[str, str] = {}
    for field in FIELDS:
        text = form.get(field["name"], "")
        limit = LENGTH_LIMITS[field["kind"]]
        if (size := length(text)) > limit:
            long[field["name"]] = too_long(field["label"], size, limit)
        if field["kind"] == "list":
            data[field["name"]] = [line for line in text.splitlines() if line.strip()]
        else:
            data[field["name"]] = text

    invalid = set()
    try:
        sheet = ChargeSheet.model_validate(data)
        if not long:
            return sheet, {}
    except ValidationError as error:
        invalid = {item["loc"][0] for item in error.errors()}

    messages = {}
    for field in FIELDS:
        if field["name"] in long:
            messages[field["name"]] = long[field["name"]]
        elif field["name"] in invalid:
            need = "needs at least 1 item" if field["kind"] == "list" else "is required"
            messages[field["name"]] = f"{field['label']} {need}."
    return None, messages
