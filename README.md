# YouFlow MCP — Arquitetura de Inteligência Preditiva e Atribuição Dinâmica para a YouShop

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/Protocol-Model%20Context%20Protocol-0B2545)](https://modelcontextprotocol.io/)
[![NumPy](https://img.shields.io/badge/Engine-Stochastic%20%2F%20NumPy-013243?logo=numpy&logoColor=white)](https://numpy.org/)
[![Status](https://img.shields.io/badge/Status-MVP%20Funcional-9EF01A)](#)

Protótipo arquitetural desenvolvido por **Rayssa Gomes Resende** (Engenharia de Software — UNIFEI) como entrega técnica do **Desafio de Inovação – Programa de Estágio YouShop 2027** (*Trilha: Desenvolvimento – Integrações com Agentes de IA / MCP*).

---

## Sumário
1. [Contexto e Problema de Negócio](#1-contexto-e-problema-de-negócio)
2. [Visão Arquitetural e Design](#2-visão-arquitetural-e-design)
3. [Fundamentação Matemática e Modelagem](#3-fundamentação-matemática-e-modelagem)
4. [Requisitos do Sistema (RF e RNF)](#4-requisitos-do-sistema-rf-e-rnf)
5. [Contratos de Interface (MCP Tools & Resources)](#5-contratos-de-interface-mcp-tools--resources)
6. [Decisões Arquiteturais e Trade-offs](#6-decisões-arquiteturais-e-trade-offs)
7. [Segurança, Governança e Limites Éticos](#7-segurança-governança-e-limites-éticos)
8. [Instalação e Execução Local](#8-instalação-e-execução-local)
9. [Roadmap para Ambiente de Produção](#9-roadmap-para-ambiente-de-produção)

---

## 1. Contexto e Problema de Negócio

No ecossistema da **YouShop**, a jornada de compra mediada por *creators* possui natureza **estocástica e não-linear**, mas os sistemas tradicionais operam sob premissas determinísticas lineares:

* **Assimetria na Atribuição de Comissões (*Last-Click Bias*):** O modelo de último clique atribui 100% da comissão ao último ponto de contato, ignorando *creators* de topo e meio de funil que geraram a descoberta e a consideração do produto. Isso eleva o *churn* de micro-creators na base.
* **Operação Reativa em Picos de Lançamento:** Durante campanhas de alta tração, filas no Atendimento ao Comprador, rupturas de estoque e falhas silenciosas no checkout só são diagnosticadas após a abertura massiva de tickets.
* **Fragmentação de Contexto:** Dados transacionais, logs de rastreamento de links e histórico de suporte residem em domínios isolados, dificultando a atuação proativa dos times de **Comercial, Operações, Atendimento e Produto/QA**.

O **YouFlow MCP** resolve esse gargalo expondo um **motor preditivo e de atribuição multi-touch** via **Model Context Protocol (MCP)**, permitindo que agentes de IA corporativos consultem dados vivos e executem diagnósticos auditáveis sem alucinação numérica.

---

## 2. Visão Arquitetural e Design

O sistema segue o padrão de **Separação de Responsabilidades (SoC)** e **Arquitetura em Camadas**, isolando o raciocínio probabilístico/financeiro do processamento de linguagem natural do LLM:

    +-----------------------------------------------------------------------+
    |                        CAMADA DE CONSUMO (MCP Clients)                |
    |   [Agente Comercial]   [Agente Operações/Suporte]   [Agente Produto]  |
    +-----------------------------------+-----------------------------------+
                                        | JSON-RPC 2.0 (stdio / SSE)
    +-----------------------------------v-----------------------------------+
    |                     CAMADA DE PROTOCOLO (YouFlow MCP)                 |
    |  • Tools (Contratos tipados)  • Resources (Políticas)  • Prompts      |
    +-----------------------------------+-----------------------------------+
                                        | Chamadas Determinísticas
    +-----------------------------------v-----------------------------------+
    |                CAMADA DE DOMÍNIO & MOTOR ESTOCÁSTICO (Python)         |
    |  • Simulador CTRW / Monte Carlo (NumPy)                               |
    |  • Algoritmo de Atribuição Multi-Touch (Decaimento + Engajamento)     |
    |  • Detector de Anomalias Temporais no Funil                           |
    +-----------------------------------+-----------------------------------+
                                        | Abstração de Repositório
    +-----------------------------------v-----------------------------------+
    |                     CAMADA DE DADOS (MVP In-Memory DB)                |
    |      [Campanhas & Métricas]   [Trajetórias de Pedidos & Creators]     |
    +-----------------------------------------------------------------------+

### Princípios de Design Aplicados
* **Zero Alucinação Matemática:** Modelos de Linguagem (LLMs) não executam cálculos financeiros ou estatísticos. Toda inferência numérica é delegada a funções puras em Python/NumPy.
* **Contratos Fortemente Tipados:** Uso de *type hints* e docstrings estruturadas no `MCPServer` para geração automática de *JSON Schemas* consumíveis por qualquer agente compatível com MCP.
* **Reprodutibilidade:** Simulações estocásticas utilizam gerador pseudoaleatório com *seed* controlada (`np.random.default_rng`), garantindo auditabilidade em testes e validação de QA.

---

## 3. Fundamentação Matemática e Modelagem

### 3.1. Propagação de Conversão via *Continuous-Time Random Walks* (CTRW)
Inspirado na modelagem de difusão anômala em sistemas complexos, o comportamento de hesitação do consumidor entre o clique no link do *creator* e a finalização do pagamento é modelado com tempos de espera ($\tau$) seguindo uma distribuição de cauda pesada (*Power-Law / Pareto*):

$$\tau = \tau_0 \cdot (U^{-1/\alpha} - 1) + \tau_0, \quad \text{onde } \tau_0 = \bar{t}_{\text{checkout}} \cdot \left(\frac{\alpha - 1}{\alpha}\right)$$

* $\alpha \in (1, 2]$ representa o expoente de cauda pesada: valores menores indicam maior heterogeneidade no tempo de decisão (consumidores pesquisando múltiplos *creators* antes de converter).
* Através de simulação de **Monte Carlo** ($N = 1.000$ realizações), o sistema estima a média de conversões e o **percentil 95 ($P_{95}$)** no horizonte $H$, dimensionando preventivamente a capacidade de estoque e atendimento.

### 3.2. Atribuição Dinâmica Multi-Touch
Para cada evento $i$ na trajetória de um pedido concluído, o peso de influência $w_i$ de cada *creator* combina **recência temporal** (decaimento exponencial) e **profundidade de engajamento** (escala logarítmica para mitigar *outliers*):

$$S_i = \exp\left(-\frac{\Delta t_i}{\lambda}\right) \cdot \ln(1 + E_i), \qquad w_i = \frac{S_i}{\sum_{k=1}^{n} S_k}$$

Onde $\Delta t_i$ é o intervalo (em horas) entre a interação e a compra, $\lambda = 48\text{h}$ é a constante característica de decaimento e $E_i$ é o tempo de retenção/engajamento (em segundos) no conteúdo.

---

## 4. Requisitos do Sistema (RF e RNF)

### Requisitos Funcionais (RF)
* **RF01 — Predição de Ondas de Lançamento:** Estimar volume médio e cenário de pico ($P_{95}$) de conversões e tickets de suporte a partir da taxa horária de cliques.
* **RF02 — Cálculo de Split Dinâmico:** Reconstruir jornadas multi-creator e calcular a distribuição percentual e monetária da comissão total definida pela marca.
* **RF03 — Detecção de Anomalias no Funil:** Identificar desvios significativos ($\ge 1.3\times$ e $\ge 1.8\times$) no tempo médio entre clique e checkout em relação à linha de base histórica.
* **RF04 — Exposição de Políticas Auditáveis:** Disponibilizar via `MCP Resource` a documentação formal das regras de atribuição para consulta transparente pelos agentes.

### Requisitos Não Funcionais (RNF)
* **RNF01 — Interoperabilidade:** Conformidade total com a especificação aberta **Model Context Protocol (MCP)** via transporte `stdio` (extensível para `SSE` / `Streamable HTTP`).
* **RNF02 — Baixa Latência:** Execução vetorizada em `NumPy` garantindo resposta das simulações de Monte Carlo em tempo inferior a $100\text{ ms}$.
* **RNF03 — Auditabilidade e Rastreabilidade:** Retorno estruturado em JSON contendo métricas intermediárias, diagnóstico operacional e *flag* explícita de necessidade de intervenção humana (`requer_intervencao_humana`).

---

## 5. Contratos de Interface (MCP Tools & Resources)

### Tools Expostas

| Tool | Parâmetros de Entrada | Retorno Principal | Domínio Atendido |
| :--- | :--- | :--- | :--- |
| `simular_onda_lancamento` | `campanha_id: str`<br>`horizonte_horas: int = 24`<br>`num_simulacoes: int = 1000` | Média de conversões, cenário $P_{95}$, alertas booleanos de ruptura de estoque e saturação de suporte. | Operações & Atendimento |
| `rastrear_trajetoria_atribuicao` | `pedido_id: str` | Lista ordenada de *creators* na jornada, peso percentual ($w_i$), comissão calculada (BRL) e comparativo com *last-click*. | Comercial & Creators |
| `detectar_anomalia_funil` | `campanha_id: str`<br>`tempo_medio_observado_horas: float` | Fator de desaceleração ($\text{observado}/\text{histórico}$), classificação de severidade e hipótese técnica de falha. | Produto, Dev & QA |

### Resources Expostos
* **`youshop://modelos/atribuicao-dinamica`**: Documento textual que descreve as regras de negócio e o racional matemático da divisão multi-touch, permitindo que o agente responda dúvidas de *creators* e produtores com base na política oficial.

---

## 6. Decisões Arquiteturais e Trade-offs

| Decisão | Alternativa Descartada | Justificativa Técnica |
| :--- | :--- | :--- |
| **Motor NumPy + MCP Tools** | RAG puro sobre documentação estática | RAG não acessa estado transacional vivo nem executa inferência estatística sobre séries temporais de cliques. |
| **Peso por Recência + Engajamento** | Split fixo 50% primeiro / 50% último clique | Divisões estáticas ignoram a qualidade do conteúdo e incentivam *clickbait* superficial de topo de funil. |
| **Arquitetura *Human-in-the-Loop*** | Execução autônoma de repasses financeiros pelo LLM | Operações financeiras e alterações de regras de comissão exigem validação humana e trilhas de auditoria para mitigar riscos de fraude e *chargeback*. |

---

## 7. Segurança, Governança e Limites Éticos

* **Privacidade by Design (LGPD):** A reconstrução de trajetória opera exclusivamente sobre identificadores de sessão anonimizados (*hashes*), sem trafegar PII (dados pessoais identificáveis) do comprador final no contexto do LLM.
* **Explicabilidade Algorítmica:** Cada *creator* visualiza no painel o detalhamento objetivo do seu peso de influência (etapa, canal e janela temporal), eliminando opacidade algorítmica.
* **Controle de Acesso Baseado em Papel (RBAC):** Em produção, o servidor MCP segrega escopos de *tools* por perfil de token (ex.: *creators* acessam apenas suas próprias métricas; times internos acessam visão agregada).

---

## 8. Instalação e Execução Local

### Pré-requisitos
* Python `3.11+`
* Gerenciador de pacotes `pip`

### Passo a Passo

    # 1. Clone o repositório
    git clone https://github.com/rayresend/youflow-mcp.git
    cd youflow-mcp

    # 2. Crie e ative o ambiente virtual
    python -m venv .venv
    # Windows (PowerShell):
    .venv\Scripts\activate
    # Linux/macOS:
    source .venv/bin/activate

    # 3. Instale as dependências
    pip install -r requirements.txt

    # 4. Inicie o servidor com o MCP Inspector oficial
    npx @modelcontextprotocol/inspector .venv/Scripts/python.exe server.py

Após iniciar, acesse o endereço exibido no terminal (ex.: `http://127.0.0.1:6274`), conecte o servidor e teste as ferramentas na aba **Tools** utilizando os registros pré-carregados:
* `campanha_id`: `CAMP_GLOW_01` ou `CAMP_TECH_02`
* `pedido_id`: `PED-9042`

---

## 9. Roadmap para Ambiente de Produção

* [ ] **Persistência & Event Streaming:** Substituir o repositório em memória (`*_DB`) por **PostgreSQL** (dados transacionais) e **AWS Kinesis / SQS** ou **Apache Kafka** para ingestão de eventos de clique em tempo real.
* [ ] **Autenticação & Transporte Remoto:** Migrar transporte para *Streamable HTTP* com autenticação **OAuth 2.1 / JWT** e escopos granulares por área da YouShop.
* [ ] **Observabilidade:** Instrumentar chamadas das *MCP Tools* com **OpenTelemetry** para monitorar latência de inferência, taxa de erro e auditoria de prompts.
* [ ] **Testes Automatizados:** Adicionar suíte de testes unitários e de propriedade (`pytest` + `hypothesis`) validando invariantes matemáticas (ex.: $\sum w_i = 1.0$ em qualquer trajetória).