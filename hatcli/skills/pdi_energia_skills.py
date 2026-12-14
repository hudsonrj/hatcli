"""Skills de PDI ANEEL (Pesquisa, Desenvolvimento e Inovação, Lei 9.991/2000).

Fórmulas, metas e pesos vêm do guia em docs_pdi/PDI-ANEEL-extraido.md
(edição 09/12/2026), que não foi revalidado nas normas: confira antes de usar
em prestação de contas. As contas são feitas aqui, com Decimal, e não pelo LLM.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from .registry import skill_registry

SOURCE = "Fonte: guia PDI-ANEEL 09/12/2026 (não revalidado na norma; confira antes de usar)."

# KR: (peso, meta, unidade, descrição)
KRS = {
    "KR2": ("0.05", "20", "", "peças audiovisuais publicadas"),
    "KR4": ("0.15", "1", "%", "retorno financeiro / total investido"),
    "KR5": ("0.10", "50", "%", "resultados em uso / desenvolvidos"),
    "KR9": ("0.25", "50", "%", "recurso em temas estratégicos"),
    "KR15": ("0.15", "30", "%", "recurso em projetos com TRL > 6"),
    "KR16": ("0.10", "10", "%", "recursos de terceiros / investimento regulado"),
    "KR17": ("0.05", "50", "%", "titulações / projetos e ações"),
    "KR18": ("0.05", "1", "", "pedidos de PI"),
    "KR19": ("0.05", "50", "%", "publicações Qualis A1-A4 / projetos e ações"),
    "KR20": ("0.05", None, "%", "recurso em instituições de N/NE/CO"),
}
KR20_TARGET = {"N": "40", "NE": "40", "CO": "40", "S": "30", "SE": "30"}
CAP = Decimal("1.5")


def _number(text: str) -> Decimal:
    """Aceita 10000000, 10.000.000,00, R$ 1.500,5 e 78%."""
    clean = re.sub(r"(R\$|%|\s)", "", text)
    if "," in clean:
        clean = clean.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", clean):
        clean = clean.replace(".", "")
    try:
        value = Decimal(clean)
    except InvalidOperation:
        raise ValueError(f"número inválido: {text!r}") from None
    if not value.is_finite() or value < 0:
        raise ValueError(f"número inválido: {text!r}")
    return value


def _money(value: Decimal) -> str:
    text = f"{value.quantize(Decimal('0.01'), ROUND_HALF_UP):,.2f}"
    return "R$ " + text.translate(str.maketrans(",.", ".,"))


def _percent(value: Decimal) -> str:
    return f"{(value * 100).quantize(Decimal('0.01'), ROUND_HALF_UP)}%".replace(".", ",")


def _obrigacao(args: str) -> str:
    parts = [p.strip() for p in args.split("||")]
    if not parts[0]:
        raise ValueError("Informe: ROL[||alíquota||parcela de PDI]. Ex.: 100.000.000||1%||40%")
    rol = _number(parts[0])
    rate = _number(parts[1]) / 100 if len(parts) > 1 and parts[1] else Decimal("0.01")
    share = _number(parts[2]) / 100 if len(parts) > 2 and parts[2] else Decimal("0.40")
    if rate > 1 or share > 1:
        raise ValueError("alíquota e parcela são percentuais entre 0 e 100")
    total = rol * rate
    lines = [
        "Obrigação anual do portfólio (ROL x alíquota x parcela de PDI)",
        "",
        f"ROL:                {_money(rol)}",
        f"Alíquota:           {_percent(rate)}",
        f"Obrigação de P&D:   {_money(total)}",
        f"Parcela de PDI:     {_percent(share)}",
        f"Valor do portfólio: {_money(total * share)}",
        "",
        "Saldo anterior e correção são campos separados e não entram nesta conta.",
        "Padrão 1% e 40% é o caso de transmissora; geração e distribuição exigem validação.",
        SOURCE,
    ]
    return "\n".join(lines)


def pr_from_ampere(ampere: Decimal) -> Decimal:
    if ampere < Decimal("0.70"):
        return ampere
    if ampere < Decimal("0.85"):
        return 2 * ampere - Decimal("0.70")
    return Decimal(1)


def _ampere(args: str) -> str:
    usage = ("Informe: região||RI||glosas||KR2=..;KR4=..;KR5=..;KR9=..;KR15=..;KR16=..;"
             "KR17=..;KR18=..;KR19=..;KR20=..\nEx. de região: N, NE, CO, S, SE. "
             "Percentuais em pontos (40 = 40%).")
    parts = [p.strip() for p in args.split("||")]
    if len(parts) != 4:
        raise ValueError(usage)
    region = parts[0].upper()
    if region not in KR20_TARGET:
        raise ValueError(f"região inválida: {parts[0]!r}\n{usage}")
    investment, disallowed = _number(parts[1]), _number(parts[2] or "0")
    if disallowed > investment:
        raise ValueError("as glosas não podem superar o investimento (RI)")
    values = {}
    for item in filter(None, (i.strip() for i in parts[3].split(";"))):
        key, sep, value = item.partition("=")
        key = key.strip().upper()
        if not sep or key not in KRS:
            raise ValueError(f"KR desconhecido ou sem valor: {item!r}")
        values[key] = _number(value)
    missing = [k for k in KRS if k not in values]
    if missing:  # o guia não define regra para dado ausente: não presumir zero
        raise ValueError("faltam KRs: " + ", ".join(missing))

    total = Decimal(0)
    rows = ["KR     valor    meta    ating.  contrib."]
    for key, (weight, target, unit, _) in KRS.items():
        target = Decimal(target or KR20_TARGET[region])
        attained = min(CAP, values[key] / target)
        contribution = Decimal(weight) * attained
        total += contribution
        rows.append(f"{key:<6} {f'{values[key]}{unit}':<8} {f'{target}{unit}':<7} "
                    f"{_percent(attained):<8}{_percent(contribution)}")
    pr = pr_from_ampere(total)
    base = investment - disallowed
    recognized = base * pr
    return "\n".join(rows + [
        "",
        f"AMPERE:                    {_percent(total)}",
        f"Pr (reconhecimento):       {_percent(pr)}",
        f"VR = (RI - glosas) x Pr:   {_money(recognized)}",
        f"Não reconhecido (desemp.): {_money(base - recognized)}",
        f"Glosas específicas:        {_money(disallowed)}",
        f"Perda total sobre RI:      {_money(investment - recognized)}",
        "",
        "Projeção gerencial: o AMPERE é apurado ao fim do ciclo (PEQuI 2024-2028).",
        SOURCE,
    ])


def _relatorio(args: str) -> str:
    parts = [p.strip() for p in args.split("||")]
    if len(parts) < 2 or not all(parts[:2]):
        raise ValueError("Informe: cliente||ano||ROL||observações")
    client, year = parts[0], parts[1]
    obligation = _obrigacao(parts[2]) if len(parts) > 2 and parts[2] else "A confirmar com a ROL documentada."
    notes = parts[3] if len(parts) > 3 and parts[3] else "Nenhuma."
    sections = [
        f"ROTEIRO DE RELATÓRIO DE PORTFÓLIO DE PDI - {client} - {year}",
        "1. OBRIGAÇÃO E SALDO\n" + obligation + "\nSaldo anterior e correção: [informar, com documento]",
        "2. PORTFÓLIO\nProjetos e ações: código ANEEL, tema (TE1-TE7), TRL inicial/alvo/atual, "
        "situação, custo previsto e auditado.",
        "3. INDICADORES (PEQuI)\nApurar os dez KRs, AMPERE e Pr (skill pdi_ampere).",
        "4. EXECUÇÃO\nOrçado x realizado por rubrica; comprovantes; equipe e horas; GPPDI.",
        "5. PRODUÇÃO E EVIDÊNCIAS\nResultados por projeto, com URL ou arquivo e verificação humana.",
        "6. PRAZOS E PENDÊNCIAS\nRelatório final e auditorias (até 60 dias após fechar a ODS/ODI).",
        "7. OBSERVAÇÕES\n" + notes,
    ]
    return "\n\n".join(sections)


def _checklist_glosa(args: str) -> str:
    project = args.strip() or "projeto"
    return f"""Dossiê preventivo de glosa - {project}

[ ] Elegibilidade: não é engenharia de rotina, capacitação, estudo de viabilidade,
    compra de dados/equipamento, software que só integra sistemas, nem obrigação
    já remunerada pela RAP
[ ] Tema TE1-TE7 confirmado por pessoa e TRL (ou fase) com justificativa
[ ] Cada despesa com data, valor, fornecedor, rubrica e comprovante (NFS-e/NF-e)
[ ] Orçado x realizado por rubrica; custo previsto e auditado preservados separados
[ ] Taxa de administração e mobilização dentro de 5% cada (conferir a base: contratado)
[ ] GPPDI dentro do teto de 7% (confirmar a base de cálculo)
[ ] Equipe com CPF conferido; horas somadas entre projetos (mês e semana)
[ ] Resultados com evidência e verificação humana
[ ] Relatório final e auditoria contábil/financeira no prazo de 60 dias
[ ] Documentos guardados (prazo de até 10 anos a confirmar no texto final)

{SOURCE}"""


def _analisar_glosa(args: str) -> str:
    case = args.strip()
    if not case:
        raise ValueError("Descreva a despesa ou o projeto com risco de glosa.")
    return f"""Analise o risco de glosa deste caso de PDI ANEEL: {case}

Responda com: (1) o que pode motivar a glosa (elegibilidade, comprovante, rubrica,
limite, prazo ou evidência); (2) quais documentos pedir; (3) como corrigir;
(4) o que não dá para concluir só com essa descrição.
Não invente artigo de resolução nem valores. {SOURCE}"""


skill_registry.register(
    "pdi_obrigacao", "Calcula a obrigação anual de PDI. args: ROL||alíquota%||parcela PDI%",
    _obrigacao, safe=True)
skill_registry.register(
    "pdi_ampere",
    "Calcula AMPERE, Pr, VR e risco. args: região||RI||glosas||KR2=..;KR4=..;...;KR20=..",
    _ampere, safe=True)
skill_registry.register(
    "pdi_gerar_relatorio", "Roteiro de relatório do portfólio. args: cliente||ano||ROL||observações",
    _relatorio, safe=True)
skill_registry.register(
    "pdi_gerar_relatorio_anti_glosa", "Checklist de evidências para evitar glosa. args: projeto",
    _checklist_glosa, safe=True)
skill_registry.register(
    "pdi_analisar_glosa", "Analisa o risco de glosa de uma despesa ou projeto. args: descrição do caso",
    _analisar_glosa, safe=True, prompt=True)
