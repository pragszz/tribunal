"""Definition of done 1: the user submits a charge sheet in the agreed format."""

import html

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.charge_sheet import (
    ALLOWED_VERDICTS,
    FIELDS,
    ChargeSheet,
    from_form,
    load_default,
    to_form,
)
from app.main import app

client = TestClient(app)
NAMES = [field["name"] for field in FIELDS]
LABELS = {field["name"]: field["label"] for field in FIELDS}
LISTS = [field["name"] for field in FIELDS if field["kind"] == "list"]


@pytest.fixture
def form():
    return to_form(load_default())


def test_form_covers_every_charge_sheet_field():
    assert set(NAMES) == set(ChargeSheet.model_fields)


def test_default_case_survives_the_form_unchanged(form):
    sheet, errors = from_form(form)
    assert errors == {}
    assert sheet == load_default()
    assert sheet.case_id == "TRB-JS-001"


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("blank", ["", "  \n \n"])
def test_each_field_is_required(form, name, blank):
    sheet, errors = from_form({**form, name: blank})
    assert sheet is None
    assert list(errors) == [name]
    assert LABELS[name] in errors[name]


@pytest.mark.parametrize("name", NAMES)
def test_absent_field_is_rejected(form, name):
    del form[name]
    sheet, errors = from_form(form)
    assert sheet is None
    assert list(errors) == [name]


@pytest.mark.parametrize("name", LISTS)
def test_list_fields_take_one_item_per_line(form, name):
    sheet, _ = from_form({**form, name: " First \r\n\r\nSecond\n"})
    assert getattr(sheet, name) == ["First", "Second"]


def test_verdicts_are_fixed():
    assert ALLOWED_VERDICTS == ("JUSTIFIED", "NOT JUSTIFIED")
    with pytest.raises(ValidationError):
        ChargeSheet.model_validate(
            {**load_default().model_dump(), "allowed_verdicts": ["GUILTY"]}
        )


def test_page_is_prefilled_and_editable(form):
    response = client.get("/")
    page = html.unescape(response.text)
    assert response.status_code == 200
    for name in NAMES:
        assert f'name="{name}"' in page
        assert form[name] in page
    assert "readonly" not in page
    assert "disabled" not in page


def test_edited_sheet_is_accepted(form):
    response = client.post("/charge-sheet", data={**form, "defendant": "Edited name"})
    assert response.status_code == 200
    assert "Charge sheet accepted" in response.text
    assert "Edited name" in response.text


def test_accepted_page_does_not_claim_a_result(form):
    page = client.post("/charge-sheet", data=form).text
    assert "no trial has started" in page
    for verdict in ALLOWED_VERDICTS:
        assert verdict not in page


@pytest.mark.parametrize("name", NAMES)
def test_incomplete_sheet_names_the_field_and_keeps_the_text(form, name):
    other = "source" if name != "source" else "defendant"
    data = {**form, name: "", other: "Text the user typed"}
    response = client.post("/charge-sheet", data=data)
    page = html.unescape(response.text)
    assert response.status_code == 422
    assert "Charge sheet accepted" not in page
    assert f'href="#{name}"' in page
    assert f'id="{name}-error"' in page
    assert page.count('aria-invalid="true"') == 1
    assert "Text the user typed" in page


def test_empty_submission_names_every_field():
    page = client.post("/charge-sheet", data={}).text
    for name in NAMES:
        assert f'id="{name}-error"' in page


def test_uploaded_file_is_not_accepted_as_text(form):
    del form["source"]
    response = client.post(
        "/charge-sheet", data=form, files={"source": ("source.txt", b"HBO")}
    )
    assert response.status_code == 422
    assert 'id="source-error"' in response.text


def test_submitted_html_is_shown_as_text(form):
    script = "<script>alert(1)</script>"
    accepted = client.post("/charge-sheet", data={**form, "defendant": script})
    rejected = client.post("/charge-sheet", data={**form, "defendant": script, "source": ""})
    assert script not in accepted.text
    assert script not in rejected.text
