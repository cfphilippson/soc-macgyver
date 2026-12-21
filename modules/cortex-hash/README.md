# Cortex XDR · Block list / Allow list de hashes

Assistente no Kibana para incluir e remover hashes SHA256 da **block list** e da **allow list** do Cortex XDR, com histórico, chamado obrigatório, aviso de risco em liberações e auditoria em `soc-cortex-hash-requests`.

| Peça | Arquivo |
|---|---|
| Índice de auditoria | `elastic/index/01-create-index.http` |
| Connector HTTP (API key fora do YAML) | `elastic/connector/02-create-connector.http` |
| Workflow | `elastic/workflows/01-cortex-hash-block-allow.yaml` |
| Ferramentas e agente | `elastic/agent-builder/03-tools.http`, `04-agent.http` |

## Ações e status

| Ação | Endpoint (`/public_api/v1/hash_exceptions/...`) | Status de sucesso |
|---|---|---|
| `bloquear` | `blocklist` | `bloqueado` |
| `desbloquear` | `blocklist/remove` | `desbloqueado` |
| `liberar` | `allowlist` | `liberado` |
| `remover_liberacao` | `allowlist/remove` | `liberacao_removida` |

Outros status: `ja_existia`, `nao_estava`, `recusado` (chamado ou hash inválido), `erro`.

## Lições aprendidas da API

- Incluir um hash que já está em qualquer lista devolve **HTTP 500** com `All hashes have already been added to the allow or block list` → tratado como `ja_existia`.
- Remover um hash que não está na lista devolve **HTTP 500** com `Could not update - invalid filter` → tratado como `nao_estava` (só nas ações de remoção).
- Por isso o step HTTP usa `on-failure` com `continue: true` + `fallback` que guarda o erro, e um step seguinte classifica — sem `continue`, o fallback ainda marca o step como falho.
- Nunca deixe a API key no YAML do workflow: use connector `.http` com `secretHeaders`.
