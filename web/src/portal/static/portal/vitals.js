const peso = document.getElementById("id_peso");
const altura = document.getElementById("id_altura");
const imc = document.getElementById("imc");
const formatador = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 });

function decimal(campo) {
  const valor = campo.value.trim().replace(",", ".");
  return /^\d+(\.\d+)?$/.test(valor) ? Number(valor) : NaN;
}

function atualizarImc() {
  const kg = decimal(peso);
  const cm = decimal(altura);
  const valor = kg / (cm / 100) ** 2;
  imc.textContent = kg > 0 && cm > 0 && Number.isFinite(valor)
    ? formatador.format(valor) : "—";
}

peso.addEventListener("input", atualizarImc);
altura.addEventListener("input", atualizarImc);
atualizarImc();
