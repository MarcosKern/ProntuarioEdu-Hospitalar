from uuid import UUID


def uid(number):
    return str(UUID(int=number))


UNITS = [
    {"id": uid(i), "nome": name, "codigo": code, "tipo": code.lower()}
    for i, (name, code) in enumerate(
        [
            ("Emergência", "EM"),
            ("Internação", "INT"),
            ("Maternidade", "MAT"),
            ("UTI", "UTI"),
            ("Centro cirúrgico", "CC"),
            ("CME", "CME"),
        ],
        start=1,
    )
]

PATIENTS = [
    {
        "id": uid(100 + i),
        "nome": name,
        "identificador": f"SIM-{i:02d}",
        "nascimento": birth,
        "demo_age": age,
        "ficticio": 1,
        "demo_unit": uid(unit),
        "demo_bed": bed,
        "demo_summary": summary,
    }
    for i, (name, birth, age, unit, bed, summary) in enumerate(
        [
            ("Maria Oliveira", "1981-03-12", 45, 1, "EM-01", "Sepse grave"),
            ("João Costa", "1959-07-09", 67, 1, "EM-02", "IAM com supra ST"),
            ("Pedro Lima", "1998-06-02", 28, 1, "EM-03", "TC Moderado"),
            (
                "Fernanda Silva",
                "2002-10-04",
                24,
                3,
                "MAT-02",
                "Pré-eclâmpsia",
            ),
            ("Marcelo Rocha", "1963-08-18", 63, 5, "CC-01", "Colecistectomia"),
        ],
        start=1,
    )
]

VISITS = [
    {
        "id": uid(200 + i),
        "paciente_id": p["id"],
        "unidade_id": p["demo_unit"],
        "tipo_atendimento": "simulação",
        "status": "aberto",
        "admissao_em": "2026-12-15T10:00:00-03:00",
        "diagnostico_resumo": p["demo_summary"],
    }
    for i, p in enumerate(PATIENTS, start=1)
]

READINGS = [
    {
        "atendimento_id": VISITS[0]["id"],
        "medido_em": "2026-12-15T10:15:00-03:00",
        "pas": "120.00",
        "pad": "80.00",
        "fc": "76.00",
        "fr": "16.00",
        "temperatura": "36.50",
        "spo2": "98.00",
        "dor_num": 0,
    }
]
