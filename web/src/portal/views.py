import unicodedata
from functools import wraps
from uuid import UUID

from django.conf import settings
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.dateparse import parse_datetime
from django.views.decorators.cache import never_cache

from . import api, demo
from .forms import MEASUREMENTS, VitalsForm

PAGE_SIZE = 20
UNIT_STYLES = (
    ("emerg", "emergencia", "#ab6702"),
    ("intern", "internacao", "#004369"),
    ("matern", "maternidade", "#ab3a64"),
    ("uti", "uti", "#a92332"),
    ("cirurg", "centro-cirurgico", "#556069"),
    ("cme", "cme", "#10364f"),
)
SHARED_MODULES = (
    ("Sinais Vitais", "sinais-vitais"),
    ("Prescrição Médica", "prescricao-medica"),
    ("Prescrição ENF", "prescricao-enf"),
    ("Cuidados", "cuidados"),
    ("Anotações", "anotacoes"),
    ("Escalas", "escalas"),
    ("Sepse", "sepse"),
    ("Dispositivos", "dispositivos"),
    ("Balanço Hídrico", "balanco-hidrico"),
)
MATERNITY_MODULES = (
    ("Parto Seguro", "parto-seguro"),
    ("Apgar/Capurro", "apgar-capurro"),
    ("Triagem Neonatal", "triagem-neonatal"),
)
CME_MODULES = (
    ("Rastreio de Kits", "rastreio-de-kits"),
    ("Área Suja", "area-suja"),
    ("Estoque", "estoque"),
    ("Esterilização", "esterilizacao"),
)


def icon(name):
    return f"portal/canva/{name}.svg"


def style_unit(row):
    name = "".join(
        char
        for char in unicodedata.normalize("NFKD", row["nome"].casefold())
        if not unicodedata.combining(char)
    )
    # Match the configured unit name before trying a generic type.
    for value in (name, str(row.get("tipo") or "").casefold()):
        for prefix, key, color in UNIT_STYLES:
            if any(word.startswith(prefix) for word in value.split()):
                return row | {"kind": key, "icon": icon(key), "badge": color}
    return row | {"kind": "", "icon": icon("internacao"), "badge": "#10364f"}


def get_units():
    rows = (
        demo.UNITS
        if settings.DEMO
        else api.request("unidades", query={"limit": 100})["items"]
    )
    return [style_unit(row) for row in rows]


def modules(unit_kind, vitals_url=None):
    if unit_kind == "cme":
        entries = CME_MODULES
    else:
        entries = SHARED_MODULES
        if unit_kind == "maternidade":
            entries += MATERNITY_MODULES
        elif unit_kind == "centro-cirurgico":
            entries += (("Cirurgia Segura", "cirurgia-segura"),)
    return [
        {
            "label": label,
            "icon": icon(key),
            "url": vitals_url if key == "sinais-vitais" else None,
        }
        for label, key in entries
    ]


def page(request, template, *, units=(), **context):
    status = context.pop("status", 200)
    selected = context.get("active_unit")
    vitals_url = context.pop("vitals_url", None)
    show_modules = context.pop("show_modules", False)
    if selected and show_modules:
        context["modules"] = modules(selected["kind"] if selected else "", vitals_url)
    return render(
        request,
        template,
        {
            "units": units,
            "demo": settings.DEMO,
            "brand": icon("marca"),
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
    age = row.get("demo_age")
    birth = parse_date(str(row.get("nascimento", ""))[:10])
    if age is None and birth:
        today = timezone.localdate()
        age = today.year - birth.year - (
            (today.month, today.day) < (birth.month, birth.day)
        )
    return row | {
        "initials": "".join(word[0] for word in row["nome"].split()[:2]).upper(),
        "age": age,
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
    selected = next((row for row in units if row["id"] == str(unit_id)), None)
    if selected is None:
        if settings.DEMO:
            raise Http404
        selected = style_unit(api.request(f"unidades/{unit_id}"))
    if selected["kind"] == "cme":
        return page(
            request,
            "cme.html",
            units=units,
            active_unit=selected,
            show_modules=True,
        )
    if settings.DEMO:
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
    units_by_id = {row["id"]: row for row in units}
    unit_id = (
        record.get("demo_unit")
        if settings.DEMO
        else (
            result["items"][0]["unidade_id"]
            if result["total"] == 1 and result["items"]
            else None
        )
    )
    selected = units_by_id.get(unit_id)
    if selected and selected["kind"] == "cme":
        return redirect("unit", unit_id=selected["id"])
    visits = [
        row
        | {
            "unit": units_by_id.get(row["unidade_id"], {}).get(
                "nome", "Unidade do atendimento"
            ),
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
        visits_total=result["total"],
        active_unit=selected,
        vitals_url=vitals_url,
        show_modules=selected is not None,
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
    units = get_units()
    selected = next((row for row in units if row["id"] == visit["unidade_id"]), None)
    if selected and selected["kind"] == "cme":
        return redirect("unit", unit_id=selected["id"])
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
    return page(
        request,
        "vitals.html",
        units=units,
        person=patient_card(record),
        active_unit=selected,
        show_modules=selected is not None,
        visit=visit,
        form=form,
        measures=[form[key] for key, _, _ in MEASUREMENTS],
        pain=zip(
            form["dor_num"],
            [icon(f"dor-{value}") for value in (0, 2, 4, 6, 8, 10)],
            strict=True,
        ),
        readings=readings,
        pager=pagination(result, offset),
        vitals_url=reverse("vitals", args=[patient_id, visit_id]),
        vitals_icon=icon("sinais-vitais"),
    )
