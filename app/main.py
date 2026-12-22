"""Web pages of the Tribunal."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.charge_sheet import ALLOWED_VERDICTS, FIELDS, from_form, load_default, to_form

HERE = Path(__file__).parent

app = FastAPI(title="The Tribunal", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(directory=HERE / "templates")


def render_form(request: Request, values: dict, errors: dict, status_code: int = 200):
    context = {
        "fields": FIELDS,
        "values": values,
        "errors": errors,
        "verdicts": ALLOWED_VERDICTS,
    }
    return templates.TemplateResponse(
        request, "charge_sheet.html", context, status_code=status_code
    )


@app.get("/", response_class=HTMLResponse)
def show_charge_sheet(request: Request):
    return render_form(request, to_form(load_default()), {})


@app.post("/charge-sheet", response_class=HTMLResponse)
async def submit_charge_sheet(request: Request):
    submitted = await request.form()
    # Ignore anything that is not a known text field, such as an uploaded file.
    values = {
        field["name"]: value
        for field in FIELDS
        if isinstance(value := submitted.get(field["name"], ""), str)
    }
    sheet, errors = from_form(values)
    if sheet is None:
        return render_form(request, values, errors, status_code=422)
    return templates.TemplateResponse(
        request, "accepted.html", {"sheet": sheet.model_dump(), "fields": FIELDS}
    )
