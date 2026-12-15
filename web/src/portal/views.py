import unicodedata
from functools import wraps
from uuid import UUID

from django.conf import settings
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.dateparse import parse_datetime
from django.views.decorators.cache import never_cache

from . import api, demo
from .forms import MEASUREMENTS, VitalsForm

PAGE_SIZE = 20
UNIT_ICONS = (
    ("emerg", "MAFceiyxrzM", "◉", "#e6a23c"),
    ("intern", "MAG6j_f1rbs", "▰", "#5db0e8"),
    ("matern", "MAHRnvyrNws", "◉", "#d98eaa"),
    ("uti", "MAFFK0pyD-c", "♥", "#d76b78"),
    ("cirurg", "MAE4vfvFXD8", "✂", "#8b9ba8"),
    ("cme", "MAGccyybt8Y", "✚", "#65a99a"),
)
MODULES = (
    ("Sinais Vitais", "MAEC6sQWmNg", "♥", "#5db0e8"),
    ("Prescrição Médica", "MAHUM94ROQE", "▤", "#8b7bcb"),
    ("Prescrição ENF", "MAES50qG0GY", "▤", "#65a99a"),
    ("Cuidados", "MAFBrzK6EIo", "✚", "#399fa8"),
    ("Anotações", "MAG7HpvlOmc", "▤", "#8b9ba8"),
    ("Escalas", "MAHEakzSyNY", "≡", "#7c91a6"),
    ("Sepse", "MAFcfvPO9yI", "◇", "#d76b78"),
    ("Dispositivos", "MAEeniq-ZJM", "⌁", "#6f91b8"),
    ("Balanço Hídrico", "MAEta2QGZCc", "◈", "#65a99a"),
)
PAIN_ICONS = (
    ("MAEAogQn5wA", "☺", "#4f9b83"),
    ("MAG2b3UnvAc", "☺", "#4f9b83"),
    ("MAD2Uu92YHw", "☻", "#b18425"),
    ("MAFcf9hYk2o", "☹", "#b76725"),
    ("MAFzeFs4EAo", "☹", "#c34b3a"),
    ("MAF0-QlJgNw", "☹", "#a92332"),
)


def icon(media_id, fallback, color):
    relative = f"portal/canva/{media_id}.png"
    local = settings.BASE_DIR / "static" / relative
    return {
        "file": relative if local.is_file() else "",
        "symbol": fallback,
        "color": color,
    }


def unit_icon(row):
    name = "".join(
        char
        for char in unicodedata.normalize("NFKD", row["nome"].casefold())
        if not unicodedata.combining(char)
    )
    for prefix, *graphic in UNIT_ICONS:
        if prefix in name:
            return icon(*graphic)
    return icon("MAG6j_f1rbs", "▰", "#5db0e8")


def get_units():
    rows = (
        demo.UNITS
        if settings.DEMO
        else api.request("unidades", query={"limit": 100})["items"]
    )
    return [row | {"icon": unit_icon(row)} for row in rows]


def modules(active_url=None):
    return [
        {
            "label": label,
            "icon": icon(media_id, symbol, color),
            "url": active_url if i == 0 else None,
        }
        for i, (label, media_id, symbol, color) in enumerate(MODULES)
    ]


def page(request, template, *, units=(), **context):
    status = context.pop("status", 200)
    return render(
        request,
        template,
        {
            "units": units,
            "demo": settings.DEMO,
            "brand": icon("MAFceTTdTtU", "✚", "#f5fbf9"),
            **context,
        },
        status=status,
    )


def screen(*methods):
    def decorate(view):
        @never_cache
        @wraps(view)
        def handle(request, *args, **kwargs):
            if request.method not in methods:
                return HttpResponseNotAllowed(methods)
            try:
                return view(request, *args, **kwargs)
            except (Http404, api.APIError) as exc:
                missing = isinstance(exc, Http404) or exc.status == 404
                return page(
                    request,
                    "error.html",
                    missing=missing,
                    status=404 if missing else 503,
                )

        return handle

    return decorate


def offset_from(request):
    value = request.GET.get("offset", "0")
    if len(value) <= 6 and value.isascii() and value.isdecimal():
        return min(int(value), 100000)
    return 0


def pagination(result, offset, *, limit=PAGE_SIZE):
    return {
        "previous": max(0, offset - limit) if offset else None,
        "has_previous": offset > 0,
        "next": offset + limit
        if offset + limit < result["total"] and offset + limit <= 100000
        else None,
    }


def find(rows, record_id):
    for row in rows:
        if row["id"] == str(record_id):
            return row
    raise Http404


def patient_card(row):
    return row | {
        "initials": "".join(word[0] for word in row["nome"].split()[:2]).upper()
    }


@screen("GET", "HEAD")
def home(request):
    if settings.DEMO:
        return redirect("unit", unit_id=demo.UNITS[0]["id"])
    return redirect("patients")


@screen("GET", "HEAD")
def patients(request):
    units = get_units()
    offset = offset_from(request)
    if settings.DEMO:
        result = {
            "items": demo.PATIENTS[offset : offset + PAGE_SIZE],
            "total": len(demo.PATIENTS),
        }
    else:
        result = api.request("pacientes", query={"limit": PAGE_SIZE, "offset": offset})
    return page(
        request,
        "directory.html",
        units=units,
        heading="Pacientes",
        cards=[patient_card(row) for row in result["items"]],
        total=result["total"],
        pager=pagination(result, offset),
    )


@screen("GET", "HEAD")
def unit(request, unit_id):
    units = get_units()
    if settings.DEMO:
        selected = find(units, unit_id)
        cards = [
            patient_card(row)
            for row in demo.PATIENTS
            if row["demo_unit"] == str(unit_id)
        ]
        return page(
            request,
            "directory.html",
            units=units,
            active_unit=selected,
            heading=selected["nome"],
            cards=cards,
            total=len(cards),
        )
    selected = api.request(f"unidades/{unit_id}")
    offset = offset_from(request)
    beds = api.request(
        f"unidades/{unit_id}/leitos", query={"limit": PAGE_SIZE, "offset": offset}
    )
    return page(
        request,
        "directory.html",
        units=units,
        active_unit=selected,
        heading=selected["nome"],
        beds=beds["items"],
        total=beds["total"],
        showing_beds=True,
        pager=pagination(beds, offset),
    )


@screen("GET", "HEAD")
def patient(request, patient_id):
    units = get_units()
    offset = offset_from(request)
    if settings.DEMO:
        record = find(demo.PATIENTS, patient_id)
        visits = [row for row in demo.VISITS if row["paciente_id"] == str(patient_id)]
        result = {"items": visits[offset : offset + PAGE_SIZE], "total": len(visits)}
    else:
        record = api.request(f"pacientes/{patient_id}")
        result = api.request(
            f"pacientes/{patient_id}/atendimentos",
            query={"limit": PAGE_SIZE, "offset": offset},
        )
    names = {row["id"]: row["nome"] for row in units}
    visits = [
        row
        | {
            "unit": names.get(row["unidade_id"], "Unidade do atendimento"),
            "date": parse_datetime(row["admissao_em"]),
        }
        for row in result["items"]
    ]
    vitals_url = (
        reverse("vitals", args=[patient_id, visits[0]["id"]])
        if len(visits) == 1 and result["total"] == 1
        else None
    )
    return page(
        request,
        "patient.html",
        units=units,
        person=patient_card(record),
        visits=visits,
        modules=modules(vitals_url),
        pager=pagination(result, offset),
    )


@screen("GET", "HEAD", "POST")
def vitals(request, patient_id, visit_id):
    endpoint = f"atendimentos/{visit_id}/sinais-vitais"
    if settings.DEMO:
        record = find(demo.PATIENTS, patient_id)
        visit = find(demo.VISITS, visit_id)
    else:
        record = api.request(f"pacientes/{patient_id}")
        visit = api.request(f"atendimentos/{visit_id}")
    if UUID(visit["paciente_id"]) != patient_id:
        raise Http404
    form = VitalsForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and settings.DEMO:
        return HttpResponseNotAllowed(["GET", "HEAD"])
    if request.method == "POST" and form.is_valid():
        try:
            api.request(endpoint, data=form.payload())
        except api.APIError as exc:
            messages = {
                404: "O atendimento deixou de estar disponível.",
                422: "A API recusou a aferição. Confira as medidas e a data.",
                429: "Muitas solicitações. Aguarde antes de tentar de novo.",
                503: "A API está indisponível ou a autoria do ambiente de teste ainda não foi configurada.",
            }
            form.add_error(
                None,
                messages.get(
                    exc.status,
                    "A API não confirmou o registro. Confira o histórico antes de tentar de novo.",
                ),
            )
        else:
            return redirect(
                reverse("vitals", args=[patient_id, visit_id]) + "#historico"
            )
    offset = offset_from(request)
    if settings.DEMO:
        readings = [
            row for row in demo.READINGS if row["atendimento_id"] == str(visit_id)
        ]
        result = {
            "items": readings[offset : offset + PAGE_SIZE],
            "total": len(readings),
        }
    else:
        result = api.request(endpoint, query={"limit": PAGE_SIZE, "offset": offset})
    readings = [
        row | {"date": parse_datetime(row["medido_em"])} for row in result["items"]
    ]
    units = get_units()
    selected = next((row for row in units if row["id"] == visit["unidade_id"]), None)
    return page(
        request,
        "vitals.html",
        units=units,
        person=patient_card(record),
        active_unit=selected,
        visit=visit,
        form=form,
        measures=[form[key] for key, _, _ in MEASUREMENTS],
        pain=zip(
            form["dor_num"], [icon(*graphic) for graphic in PAIN_ICONS], strict=True
        ),
        readings=readings,
        pager=pagination(result, offset),
        modules=modules(reverse("vitals", args=[patient_id, visit_id])),
    )
