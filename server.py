from datetime import datetime
from typing import Any
import numpy as np
from mcp.server.mcpserver import MCPServer

# Inicializa o servidor MCP do YouFlow
mcp = MCPServer(
    name="YouFlow-MCP",
    instructions=(
        "Você é o agente de inteligência operacional e preditiva da YouShop. "
        "Utilize as ferramentas determinísticas e estocásticas disponíveis para simular "
        "ondas de conversão, calcular atribuição dinâmica entre creators e detectar anomalias "
        "de tempo de espera no funil. Baseie suas recomendações exclusivamente nos retornos das tools."
    ),
)

# =====================================================================
# BASE DE DADOS SIMULADA DO ECOSSISTEMA YOUSHOP
# =====================================================================
CAMPANHAS_DB = {
    "CAMP_GLOW_01": {
        "produto": "Sérum Facial GlowPro",
        "marca": "GlowFit Cosméticos",
        "estoque_disponivel": 420,
        "capacidade_atendimento_hora": 35,
        "cliques_ultima_hora": 1850,
        "taxa_conversao_base": 0.048,
        "expoente_espera_alpha": 1.35,  # Cauda pesada (CTRW): compradores hesitam em tempos irregulares
        "tempo_medio_checkout_horas": 6.5,
    },
    "CAMP_TECH_02": {
        "produto": "Curso Full-Stack Cloud IA",
        "marca": "CodeMaster Academy",
        "estoque_disponivel": 9999,
        "capacidade_atendimento_hora": 50,
        "cliques_ultima_hora": 620,
        "taxa_conversao_base": 0.032,
        "expoente_espera_alpha": 1.85,  # Difusão mais regular
        "tempo_medio_checkout_horas": 14.0,
    },
}

TRAJETORIAS_PEDIDOS_DB = {
    "PED-9042": {
        "produto": "Sérum Facial GlowPro",
        "valor_liquido_brl": 240.00,
        "comissao_total_brl": 48.00,  # 20% definidos pela marca
        "eventos_jornada": [
            {
                "etapa": "Descoberta (Topo de Funil)",
                "creator_id": "CR_204",
                "creator_nome": "Lia Mendes (@liabeauty)",
                "canal": "TikTok Review",
                "timestamp_horas_antes_compra": 68.0,
                "engajamento_segundos": 95,
            },
            {
                "etapa": "Consideração (Meio de Funil)",
                "creator_id": "CR_319",
                "creator_nome": "Dr. Lucas Pele (@lucasdermato)",
                "canal": "YouTube Shorts",
                "timestamp_horas_antes_compra": 19.5,
                "engajamento_segundos": 140,
            },
            {
                "etapa": "Conversão (Último Clique)",
                "creator_id": "CR_108",
                "creator_nome": "Rafaela Cupons (@rafapromo)",
                "canal": "Instagram Stories",
                "timestamp_horas_antes_compra": 0.2,
                "engajamento_segundos": 18,
            },
        ],
    }
}


# =====================================================================
# MCP RESOURCES (Políticas e Modelo Matemático Documentado)
# =====================================================================
@mcp.resource("youshop://modelos/atribuicao-dinamica")
def documentacao_modelo_atribuicao() -> str:
    """Explica a regra de atribuição dinâmica multi-touch da YouShop."""
    return (
        "MODELO YOUFLOW DE ATRIBUIÇÃO DINÂMICA MULTI-TOUCH:\n"
        "- Problema resolvido: O modelo tradicional de 'último clique' premia apenas o fechamento "
        "e desmotiva creators que geram a descoberta inicial do produto.\n"
        "- Fórmula YouFlow: Combina decaimento temporal (proximidade da compra) com profundidade "
        "de engajamento (tempo de retenção no conteúdo do creator), normalizando os pesos para "
        "distribuir 100% da comissão definida pela marca de forma transparente e auditável."
    )


# =====================================================================
# MCP TOOLS (Simulação Estocástica + Atribuição + Anomalias)
# =====================================================================
@mcp.tool()
def simular_onda_lancamento(
    campanha_id: str, horizonte_horas: int = 24, num_simulacoes: int = 1000
) -> dict[str, Any]:
    """
    Simula a propagação estocástica de compradores (inspirada em Continuous-Time Random Walks)
    a partir dos cliques atuais dos creators para prever picos de checkout, ruptura de estoque
    e sobrecarga no Atendimento ao Comprador antes que ocorram.
    """
    camp = CAMPANHAS_DB.get(campanha_id.upper())
    if not camp:
        return {"erro": f"Campanha '{campanha_id}' não encontrada."}

    rng = np.random.default_rng(seed=42)

    # 1. Estima compradores potenciais gerados pelo pulso atual de cliques
    compradores_potenciais = int(camp["cliques_ultima_hora"] * camp["taxa_conversao_base"] * 12)

    # 2. Simula tempos de espera (waiting times) com distribuição de cauda pesada (Pareto/Power-law)
    alpha = camp["expoente_espera_alpha"]
    escala = camp["tempo_medio_checkout_horas"] * ((alpha - 1) / alpha)
    tempos_espera = (rng.pareto(alpha, size=(num_simulacoes, compradores_potenciais)) + 1) * escala

    # 3. Calcula quantas conversões ocorrem dentro do horizonte solicitado e o pico por hora
    conversoes_no_horizonte = np.sum(tempos_espera <= horizonte_horas, axis=1)
    media_conversoes = float(np.mean(conversoes_no_horizonte))
    p95_conversoes = float(np.percentile(conversoes_no_horizonte, 95))

    pico_horario_estimado = round(p95_conversoes * 0.22, 1)
    tickets_suporte_previstos_hora = round(pico_horario_estimado * 0.18, 1)

    risco_estoque = p95_conversoes > camp["estoque_disponivel"]
    risco_suporte = tickets_suporte_previstos_hora > (camp["capacidade_atendimento_hora"] * 0.4)

    return {
        "campanha_id": campanha_id.upper(),
        "produto": camp["produto"],
        "marca": camp["marca"],
        "horizonte_simulado_horas": horizonte_horas,
        "conversoes_esperadas_media": round(media_conversoes, 1),
        "conversoes_cenario_pico_p95": round(p95_conversoes, 1),
        "estoque_atual": camp["estoque_disponivel"],
        "alerta_ruptura_estoque": risco_estoque,
        "tickets_suporte_estimados_no_pico_hora": tickets_suporte_previstos_hora,
        "alerta_saturacao_atendimento": risco_suporte,
        "recomendacao_operacional": (
            "ALERTA CRÍTICO: Acionar Operações para reserva de estoque e ativar macros "
            "de resposta rápida no Atendimento ao Comprador antes da próxima janela de pico."
            if (risco_estoque or risco_suporte)
            else "Operação estável dentro da capacidade atual de atendimento e estoque."
        ),
    }


@mcp.tool()
def rastrear_trajetoria_atribuicao(pedido_id: str) -> dict[str, Any]:
    """
    Reconstrói a trajetória não-linear do comprador entre múltiplos creators
    e calcula a divisão justa (split dinâmico) da comissão com base em tempo e engajamento.
    """
    pedido = TRAJETORIAS_PEDIDOS_DB.get(pedido_id.upper())
    if not pedido:
        return {"erro": f"Pedido '{pedido_id}' não encontrado."}

    eventos = pedido["eventos_jornada"]
    comissao_total = pedido["comissao_total_brl"]

    scores_brutos = []
    for ev in eventos:
        fator_recencia = np.exp(-ev["timestamp_horas_antes_compra"] / 48.0)
        fator_engajamento = np.log1p(ev["engajamento_segundos"])
        score = float(fator_recencia * fator_engajamento)
        scores_brutos.append(score)

    soma_scores = sum(scores_brutos)
    distribuicao = []

    for ev, score in zip(eventos, scores_brutos):
        peso = score / soma_scores
        valor_recebido = round(comissao_total * peso, 2)
        distribuicao.append(
            {
                "creator_id": ev["creator_id"],
                "creator": ev["creator_nome"],
                "papel_na_jornada": ev["etapa"],
                "canal": ev["canal"],
                "peso_influencia_pct": round(peso * 100, 1),
                "comissao_atribuida_brl": valor_recebido,
                "comparativo_ultimo_clique_brl": comissao_total if ev == eventos[-1] else 0.0,
            }
        )

    return {
        "pedido_id": pedido_id.upper(),
        "produto": pedido["produto"],
        "comissao_total_disponivel_brl": comissao_total,
        "distribuicao_dinamica": distribuicao,
        "impacto_ecossistema": (
            "Creators de descoberta e consideração foram remunerados proporcionalmente ao impacto real, "
            "reduzindo o abandono de micro-creators na plataforma."
        ),
    }


@mcp.tool()
def detectar_anomalia_funil(campanha_id: str, tempo_medio_observado_horas: float) -> dict[str, Any]:
    """
    Compara o tempo de espera atual entre o clique no link do creator e o checkout
    com o parâmetro histórico da campanha para detectar falhas silenciosas (ex.: link quebrado,
    erro no checkout ou frete impeditivo) antes de virarem reclamações.
    """
    camp = CAMPANHAS_DB.get(campanha_id.upper())
    if not camp:
        return {"erro": f"Campanha '{campanha_id}' não encontrada."}

    esperado = camp["tempo_medio_checkout_horas"]
    razao_atraso = round(tempo_medio_observado_horas / esperado, 2)

    if razao_atraso >= 1.8:
        status = "ANOMALIA SEVERA DE TRAVAMENTO"
        diagnostico = (
            "Os compradores estão clicando nos links dos creators mas 'travando' antes do pagamento. "
            "Alta probabilidade de erro de gateway, cupom expirado ou frete desconfigurado."
        )
    elif razao_atraso >= 1.3:
        status = "DESVIO MODERADO"
        diagnostico = "Aumento atípico no tempo de decisão. Monitorar abandono de carrinho."
    else:
        status = "NORMAL"
        diagnostico = "Dinâmica de conversão dentro do padrão estocástico esperado."

    return {
        "campanha_id": campanha_id.upper(),
        "produto": camp["produto"],
        "tempo_espera_historico_horas": esperado,
        "tempo_espera_atual_horas": tempo_medio_observado_horas,
        "fator_desaceleracao": f"{razao_atraso}x",
        "status_diagnostico": status,
        "acao_sugerida_produto_qa": diagnostico,
    }


if __name__ == "__main__":
    mcp.run()