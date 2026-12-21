# SIEM EDL Firewall Blocklist · Elastic Workflows + Agent Builder + PAN-OS EDL

Bloqueio e desbloqueio de **IPs e domínios nos firewalls Palo Alto sem nenhum commit**: um agente no Kibana (Agent Builder) recebe o pedido, exige o número do chamado e grava a lista no Elasticsearch via Elastic Workflows; um coletor Linux publica essa lista como **External Dynamic List (EDL)** em HTTPS, e os firewalls a consomem a cada 5 minutos. Todo pedido é auditado.

> **EN:** Block/unblock IPs and domains on Palo Alto firewalls with zero commits. A Kibana Agent Builder assistant backed by Elastic Workflows writes the list to Elasticsearch (mandatory ticket, private-IP and corporate-domain guards, audit index); a Linux collector publishes it as a PAN-OS External Dynamic List over HTTPS.

---

## Como funciona

```
Analista ──► 💬 Agente (Agent Builder)
               │ 1. histórico do IP/domínio            ──► tool ES|QL (soc-edl-requests)
               │ 2. ação + chamado + confirmação
               └──────────────────────────────────────► Workflow (Elastic Workflows)
                                                         │ valida chamado, IP privado, domínio corporativo, URL
                                                         │ grava/remove em soc-edl-active  (id = tipo_valor)
                                                         │ audita em soc-edl-requests
                                                         ▼
                      Coletor Linux (systemd timer, 1 min) ── lê soc-edl-active (API key só leitura)
                                                         │ ip.txt / domain.txt (troca atômica)
                                                         ▼
                                        nginx HTTPS (restrito por IP de origem)
                                                         ▲
                                  Firewalls PAN-OS ──────┘  EDL "Every five minutes" — sem commit
```

| Peça | Arquivo | O que faz |
|---|---|---|
| Índices | `elastic/index/01-create-indices.http` | Lista ativa (`soc-edl-active`) e auditoria (`soc-edl-requests`) |
| API key do coletor | `elastic/security/02-collector-api-key.http` | Somente `read` em `soc-edl-active` |
| Workflow | `elastic/workflows/01-edl-bloqueio-desbloqueio.yaml` | Validações, inclusão/remoção idempotente e auditoria |
| Ferramentas | `elastic/agent-builder/03-tools.http` | `edl_historico`, `edl_ativos` (ES\|QL) e `edl_acao` (workflow, confirmação sempre) |
| Agente | `elastic/agent-builder/04-agent.http` | Conversa guiada; chama a tool antes de escrever |
| Coletor | `collector/` | Script Python (stdlib), systemd timer e nginx |
| Firewall | [`docs/firewall-setup.md`](docs/firewall-setup.md) | Objetos EDL, uso nas regras existentes, push seguro e validação |

## Regras de negócio

- **Chamado obrigatório:** `INC`, `RITM`, `REQ`, `CHG` ou `SCTASK` + 7 dígitos.
- **Somente IPv4 público e domínio** (`malicioso.example`, `*.malicioso.example`). URL com caminho é recusada — EDL de domínio não usa caminho.
- **Guardas:** IP privado/reservado (RFC1918, loopback, link-local, CGNAT, multicast) e domínios corporativos (`consts.dominios_protegidos`) são **recusados** e registrados.
- **Idempotência:** o documento ativo tem id `tipo_valor`; bloquear de novo vira `ja_existia`, desbloquear o que não está vira `nao_estava`.
- **Status gravados:** `bloqueado`, `desbloqueado`, `ja_existia`, `nao_estava`, `recusado`.
- **Defesa em profundidade:** o coletor revalida cada item antes de publicar.

## Instalação

1. Kibana Dev Tools: `01-create-indices.http` e `02-collector-api-key.http` (guarde o `encoded` num cofre).
2. Ajuste `consts.dominios_protegidos` no YAML e crie o workflow (UI de Workflows ou `01-edl-bloqueio-desbloqueio.http`).
3. Dev Tools: `03-tools.http` (uma requisição por vez) e `04-agent.http`.
4. Coletor: [`docs/collector-install.md`](docs/collector-install.md).
5. Firewall: [`docs/firewall-setup.md`](docs/firewall-setup.md).

## Testes sugeridos

Dispare o workflow com `bloquear` e a lista `["203.0.113.10","*.teste.example","10.1.2.3","vpn.corp.example","http://evil.example/x"]`:

| Valor | Esperado |
|---|---|
| `203.0.113.10` | `bloqueado` no workflow; **descartado pelo coletor** (TEST-NET não é IP global) |
| `*.teste.example` | `bloqueado` |
| `10.1.2.3` | `recusado` — IP privado |
| `vpn.corp.example` | `recusado` — domínio corporativo |
| `http://evil.example/x` | `recusado` — URL |

Repita o bloqueio (`ja_existia`), desbloqueie (`desbloqueado`) e confira `soc-edl-active/_count` = 0.

## Lições aprendidas

- **Agent Builder:** agentes tendem a escrever "vou consultar…" e parar sem chamar a tool. Uma regra explícita no topo das instruções ("primeira ação é chamar a tool, sem texto antes") resolveu.
- **Workflows:** não há step `elasticsearch.delete`; use `elasticsearch.request` com `DELETE /<index>/_doc/<id>`. Caracteres como `*` no id: normalize antes (aqui, `*` → `wildcard`).
- **Liquid:** filtros não são aceitos dentro da expressão do `for` — faça `assign` antes.
- **PAN-OS:** Client Authentication em EDL exige Certificate Profile; Domain Lists entram sozinhas nas DNS Policies com `allow`.
- **Push no Panorama:** confira *Out of Sync* e *Preview Changes* — o push leva tudo o que está pendente, não só o seu commit.

