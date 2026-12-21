# 🔧 Projeto MacGyver · canivete suíço de contenção do SOC

Um painel no Kibana e **quatro assistentes de IA** (Elastic Agent Builder + Elastic Workflows) para o SOC **conter rápido**, num lugar só: bloquear IP no WAF, URL no SSE, hash no EDR e IP/domínio nos firewalls — sempre com histórico, número de chamado, confirmação e auditoria.

> **EN:** A Kibana dashboard plus four AI assistants (Elastic Agent Builder + Elastic Workflows) that let a SOC contain threats across WAF (Akamai), SSE (Netskope), EDR (Cortex XDR) and firewalls (PAN-OS EDL) with mandatory ticket, confirmation and a unified audit trail.

![Dashboard MacGyver (ilustração com dados fictícios)](docs/img/01-dashboard.svg)

## Documentação

| Documento | Conteúdo |
|---|---|
| [`docs/01-passo-a-passo.md`](docs/01-passo-a-passo.md) | Como tudo foi construído, na ordem real, com os comandos usados |
| [`docs/02-validacoes.md`](docs/02-validacoes.md) | Checklist de validação de cada etapa e o resultado esperado |
| [`docs/03-perrengues.md`](docs/03-perrengues.md) | 25 problemas reais encontrados: sintoma, causa e solução |

> As imagens em `docs/img/` são **ilustrações com dados fictícios**.

---

## Arquitetura

```
                         📊 Dashboard MacGyver (Kibana)
          atalhos · cards · mapa · pizzas · linha do tempo unificada
                                    │ ES|QL
     ┌──────────────────┬───────────┴──────────┬──────────────────────┐
soc-autoblock-queue  soc-netskope-requests  soc-cortex-hash-requests  soc-edl-requests
     ▲                  ▲                      ▲                        ▲
     │ Workflow         │ Workflow             │ Workflow               │ Workflow
💬 Assistente WAF   💬 Assistente Netskope  💬 Assistente Cortex     💬 Assistente EDL
     │                  │                      │                        │
 coletor (EdgeGrid)  API v2 Destination     API hash_exceptions      soc-edl-active ─► coletor ─► EDL HTTPS
     ▼                  ▼ Profiles             ▼                                                   ▲
 Akamai client list   Netskope               Cortex XDR                          Firewalls PAN-OS ─┘ (sem commit)
```

## Módulos

| Módulo | Ferramenta | O que o assistente faz | Onde |
|---|---|---|---|
| 🛡️ WAF | Akamai | Bloqueio/desbloqueio de IPs (temporário ou permanente) + autoblock por alerta | [`modules/waf-akamai`](modules/waf-akamai) (código no repositório próprio) |
| 🌐 SSE | Netskope | Bloqueio/desbloqueio de URLs, domínios e IPs em Destination Profiles | [`modules/netskope`](modules/netskope) |
| 🧬 EDR | Cortex XDR | Block list / allow list de hashes SHA256 | [`modules/cortex-hash`](modules/cortex-hash) |
| 🔥 Firewall | PAN-OS (EDL) | Bloqueio/desbloqueio de IPs e domínios **sem commit** | [`modules/edl-firewall`](modules/edl-firewall) |

## Princípios comuns

- **Chamado obrigatório** (`INC`, `RITM`, `REQ`, `CHG`, `SCTASK` + 7 dígitos). Fora do formato, o pedido é **recusado e registrado**.
- **Consulta antes de agir:** o agente mostra o histórico do alvo antes de propor a ação.
- **Confirmação sempre:** a tool de execução usa `confirmation.askUser: always`.
- **Idempotência:** repetir uma ação vira `ja_existia` / `nao_estava`, nunca duplica nem falha.
- **Guardas:** IP privado, domínio corporativo, lista restrita e liberações exigem regra explícita.
- **Segredos fora do YAML:** credenciais em connectors (`secretHeaders`) ou em arquivos `600` nos coletores; API keys com privilégio mínimo.
- **Auditoria:** um documento por item processado, com quem pediu, chamado, status e execução do workflow.

## Dashboard

[`dashboard/macgyver-dashboard.json`](dashboard/macgyver-dashboard.json) — Kibana 9.4+ (Dashboards API):

1. Troque `<your-kibana-url>` nos atalhos e `<BLACKLIST_LIST_ID>` na linha do tempo.
2. `PUT kbn:/api/dashboards/soc-projeto-macgyver` com o conteúdo do arquivo.
3. **Mapa:** a Dashboards API descarta painéis do tipo `map`. Crie no app **Maps** uma camada ES|QL (`FROM soc-autoblock-queue | WHERE status IN ("bloqueado","renovado") AND geo.location IS NOT NULL | KEEP geo.location, ip, geo.city_name`), salve na biblioteca e adicione ao dashboard com **Add from library** — refaça esse passo depois de cada `PUT`.
4. Geolocalização da fila do WAF: [`dashboard/waf-geoip.http`](dashboard/waf-geoip.http).

## Lições aprendidas

- **Agent Builder:** agentes às vezes escrevem "vou consultar…" e param. Uma regra no topo das instruções ("a primeira ação é chamar a tool, sem texto antes; a próxima pergunta vem na mesma resposta") resolveu nos quatro assistentes.
- **Workflows:** `on-failure` sem `continue: true` marca o step como falho mesmo com fallback; não existe step de delete de documento (use `elasticsearch.request`); filtros Liquid não são aceitos na expressão do `for`.
- **Dashboards API:** painéis `map` não sobrevivem ao `PUT` — mantenha o mapa na biblioteca.
- **EDL vs. API do firewall:** para listas dinâmicas, EDL evita commit/push a cada mudança e dispensa credencial administrativa no automatismo.

## Licença

MIT — veja [LICENSE](LICENSE).
