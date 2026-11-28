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

```text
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