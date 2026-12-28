"""Definition of done 1: the user submits a charge sheet in the agreed format."""

import html

import pytest
from pydantic import ValidationError

from app.charge_sheet import (
    ALLOWED_VERDICTS,
    FIELDS,
    ChargeSheet,
    from_form,
    load_default,
    to_form,
)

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


@pytest.fixture
def client(site):
    return site()[0]


@pytest.fixture
def start(form):
    """Everything the start page sends."""
    return {**form, "version": "1", "first_verdict": "JUSTIFIED"}


def test_page_is_prefilled_and_editable(client, form):
    response = client.get("/")
    page = html.unescape(response.text)
    assert response.status_code == 200
    for name in NAMES:
        assert f'name="{name}"' in page
        assert form[name] in page
    assert "readonly" not in page
    assert "disabled" not in page


def test_edited_sheet_is_used_in_the_trial(client, start):
    response = client.post("/trials", data={**start, "defendant": "Edited name"})
    assert response.url.path.startswith("/trials/")
    assert "Edited name" in response.text


@pytest.mark.parametrize("name", NAMES)
def test_incomplete_sheet_names_the_field_and_keeps_the_text(client, start, name):
    other = "source" if name != "source" else "defendant"
    data = {**start, name: "", other: "Text the user typed"}
    response = client.post("/trials", data=data)
    page = html.unescape(response.text)
    assert response.status_code == 422
    assert f'href="#{name}"' in page
    assert f'id="{name}-error"' in page
    assert page.count('aria-invalid="true"') == 1
    assert "Text the user typed" in page
    assert page.count(" checked") == 2  # the version and first verdict are kept too


def test_empty_submission_names_every_field(client):
    page = client.post("/trials", data={}).text
    for name in [*NAMES, "version", "first_verdict"]:
        assert f'id="{name}-error"' in page


def test_uploaded_file_is_not_accepted_as_text(client, start):
    del start["source"]
    response = client.post("/trials", data=start, files={"source": ("source.txt", b"HBO")})
    assert response.status_code == 422
    assert 'id="source-error"' in response.text


def test_submitted_html_is_shown_as_text(client, start):
    script = "<script>alert(1)</script>"
    accepted = client.post("/trials", data={**start, "defendant": script})
    rejected = client.post("/trials", data={**start, "defendant": script, "source": ""})
    assert accepted.status_code == 200 and rejected.status_code == 422
    assert script not in accepted.text
    assert script not in rejected.text
