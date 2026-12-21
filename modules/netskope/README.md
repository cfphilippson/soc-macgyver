# Netskope URL Blocklist · Elastic Workflows + Agent Builder

Bloqueio e desbloqueio de URLs, domínios e IPs nos **Destination Profiles do Netskope** a partir do **Elastic SIEM**: um agente conversacional no Kibana (Agent Builder) consulta as listas, pede bloqueio ou desbloqueio, exige o número do chamado e executa via Elastic Workflows. Todo pedido é auditado num índice e acompanhado num dashboard.

> **EN:** Block/unblock URLs in Netskope Destination Profiles from Elastic SIEM through a Kibana Agent Builder assistant backed by Elastic Workflows, with mandatory ticket number, pre-check across lists, a restricted CSIRT list guard, audit index and dashboard.

---

## Como funciona

```
Analista ──► 💬 Agente (Agent Builder)
               │ 1. consulta em quais listas a URL já está   ──► Workflow 01 (somente leitura)
               │ 2. bloqueio ou desbloqueio?                         │ GET /api/v2/profiles/destinations/{id}
               │ 3. qual lista?  (aviso se for a do CSIRT)           ▼
               │ 4. número do chamado (validado)               Netskope API v2
               │ 5. resumo + confirmação                             ▲
               └──────────────────────────────────────────► Workflow 02 (execução)
                                                              │ PATCH /api/v2/profiles/destinations/{id}/values
                                                              ▼
                                                   índice soc-netskope-requests ──► 📊 Dashboard
```

| Peça | Arquivo | O que faz |
|---|---|---|
| Índice de auditoria | `elastic/index/01-create-index.http` | Um documento por URL processada (status, chamado, solicitante) |
| Connector HTTP | `elastic/connector/02-create-connector.http` | Base URL do tenant + token em `secretHeaders` (fora do YAML) |
| Workflow 01 | `elastic/workflows/01-netskope-consulta-url.yaml` | Somente leitura: em quais listas cada URL já está |
| Workflow 02 | `elastic/workflows/02-netskope-bloqueio-desbloqueio-url.yaml` | Valida chamado e trava do CSIRT, deduplica, aplica e audita |
| Ferramentas | `elastic/agent-builder/04-tools.http` | `consulta_url`, `bloqueio_url` (confirmação sempre) e `status` (ES\|QL) |
| Agente | `elastic/agent-builder/05-agent.http` | Conversa guiada, uma pergunta por vez |
| Dashboard | `elastic/dashboard/dashboard.json` | Cards por status, URLs por lista e últimos pedidos com ícones |

## Regras de negócio

- **Chamado obrigatório:** `INC`, `RITM`, `REQ`, `CHG` ou `SCTASK` + 7 dígitos. Fora do formato, o pedido é **recusado** e registrado, sem tocar no Netskope.
- **Consulta prévia:** o agente sempre mostra em quais listas a URL já está antes de agir.
- **Allow List inverte a lógica:** *desbloquear* = adicionar na Allow List; *bloquear* = retirar dela.
- **Lista restrita do CSIRT:** o agente exibe o aviso de uso exclusivo e só segue com "confirmo" (`ciente_csirt=true`). Sem isso, o workflow recusa.
- **Idempotência:** o Destination Profile **não deduplica** no `append`; o workflow lê o profile antes e marca `ja_existia` / `nao_estava` em vez de duplicar ou falhar.
- **Status gravados:** `bloqueado`, `desbloqueado`, `ja_existia`, `nao_estava`, `recusado`, `erro`.

## Pré-requisitos

- Elastic Stack / Elastic Cloud com **Workflows** e **Agent Builder** (Kibana 9.4+).
- Netskope com **Destination Profiles** e **REST API v2**.
- Service account no Netskope com permissão mínima — ver [`docs/netskope-setup.md`](docs/netskope-setup.md).

## Instalação

1. Crie a service account e a role no Netskope (`docs/netskope-setup.md`).
2. Kibana Dev Tools: rode `01-create-index.http` e `02-create-connector.http` (troque `<tenant>` e `<NETSKOPE_API_TOKEN>`).
3. Em cada YAML de `elastic/workflows/`, troque `<BLOCKLIST_PROFILE_UUID>`, `<ALLOWLIST_PROFILE_UUID>` e `<CSIRT_PROFILE_UUID>` pelos UUIDs dos seus profiles (aparecem na URL: `.../destination-profile?id=<uuid>`) e ajuste os nomes das listas.
4. Kibana → **Workflows** → crie os dois workflows colando os YAMLs. Os IDs gerados viram `soc-netskope-consulta-de-url-nas-listas` e `soc-netskope-bloqueio-desbloqueio-de-url`; se forem diferentes, ajuste `workflow_id` em `04-tools.http`.
5. Dev Tools: rode `04-tools.http` (uma requisição por vez) e `05-agent.http`.
6. Dev Tools: `PUT kbn:/api/dashboards/soc-netskope-bloqueio-url` com o conteúdo de `dashboard.json` (troque `<your-kibana-url>` nos links).

## Testes sugeridos

| Teste | Esperado |
|---|---|
| Chamado `123` | `recusado` — nada muda no Netskope |
| Bloqueio de domínio fictício com chamado válido | `bloqueado` |
| Repetir o mesmo bloqueio | `ja_existia` |
| Desbloqueio | `desbloqueado` |
| Lista do CSIRT sem "confirmo" | `recusado` |

## Lições aprendidas da API

- `PATCH /api/v2/profiles/destinations/{id}/values` com `op: append|remove` aceita **1 a 10 valores por chamada**; o `remove` compara o valor **exato e case-sensitive**.
- No tenant testado o `PATCH /values` **aplica na hora** (`status: applied`); o `POST /deploy` aceita `ids` (até 50) para deploy granular, mas não foi necessário.
- Rate limit observado: **4 requisições/segundo** (`x-ratelimit-limit-second`).
- `/api/v2/policy/urllist` continua respondendo, mas altera a **URL List legada**; em tenants migrados as políticas usam os Destination Profiles.
- Liquid nos workflows: filtros não são aceitos na expressão do `for` — faça `assign` antes.

