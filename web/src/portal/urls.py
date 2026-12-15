from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("unidades/<uuid:unit_id>/", views.unit, name="unit"),
    path("pacientes/", views.patients, name="patients"),
    path("pacientes/<uuid:patient_id>/", views.patient, name="patient"),
    path(
        "pacientes/<uuid:patient_id>/atendimentos/<uuid:visit_id>/",
        views.vitals,
        name="vitals",
    ),
]
