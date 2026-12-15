from django import forms
from django.utils import timezone

MEASUREMENTS = (
    ("pas", "PAS (mmHg)", 7),
    ("pad", "PAD (mmHg)", 7),
    ("fc", "FC (bpm)", 7),
    ("fr", "FR (irpm)", 7),
    ("temperatura", "Temperatura (°C)", 5),
    ("spo2", "SpO₂ (%)", 5),
    ("glicemia", "Glicemia (mg/dL)", 8),
    ("diurese", "Diurese (mL)", 12),
    ("peso", "Peso (kg)", 8),
    ("altura", "Altura (cm)", 8),
)
PAIN = [
    (0, "Sem dor"),
    (2, "Dói um pouco"),
    (4, "Dói um pouco mais"),
    (6, "Dói ainda mais"),
    (8, "Dói muito"),
    (10, "Pior dor possível"),
]


class VitalsForm(forms.Form):
    medido_em = forms.DateTimeField(
        label="Data e hora da aferição",
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}
        ),
        initial=lambda: timezone.localtime().replace(second=0, microsecond=0),
    )
    dor_num = forms.TypedChoiceField(
        label="Avaliação da dor",
        choices=PAIN,
        coerce=int,
        empty_value=None,
        required=False,
        widget=forms.RadioSelect,
    )
    observacoes = forms.CharField(
        label="Observações",
        required=False,
        max_length=3000,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for key, label, precision in MEASUREMENTS:
            self.fields[key] = forms.DecimalField(
                label=label,
                required=False,
                max_digits=precision,
                decimal_places=2,
                localize=True,
                widget=forms.TextInput(attrs={"inputmode": "decimal"}),
            )

    def payload(self):
        data = {"medido_em": self.cleaned_data["medido_em"].isoformat()}
        for key, _, _ in MEASUREMENTS:
            value = self.cleaned_data[key]
            if value is not None:
                data[key] = str(value)
        for key in ("dor_num", "observacoes"):
            if self.cleaned_data[key] not in (None, ""):
                data[key] = self.cleaned_data[key]
        return data
