# Validações

Checklist usado em cada etapa, com o resultado esperado.

| # | Onde | Comando / ação | Esperado |
|---|---|---|---|
| 1 | Dev Tools | `GET soc-autoblock-queue/_mapping` | `geo.location` = `geo_point` |
| 2 | Dev Tools | `POST soc-autoblock-queue/_update_by_query?refresh=true` | `failures: []` |
| 3 | Dev Tools | Healthcheck do connector Cortex | execução `completed` |
| 4 | Dev Tools | Workflow Cortex: bloquear → bloquear → desbloquear → desbloquear → liberar → remover | `bloqueado`, `ja_existia`, `desbloqueado`, `nao_estava`, `liberado`, `liberacao_removida` |
| 5 | Dev Tools | Workflow EDL com 5 valores (público, domínio, privado, corporativo, URL) | 2 `bloqueado`, 3 `recusado` com mensagem |
| 6 | Dev Tools | Repetir bloqueio / desbloquear / `GET soc-edl-active/_count` | `ja_existia` ×2, `desbloqueado` ×2, `count: 0` |
| 7 | Dev Tools | `POST kbn:/api/agent_builder/tools` | resposta com `confirmation.askUser: always` na tool de execução |
| 8 | Chat do agente | "bloquear 203.0.113.10 chamado INC0001234" | histórico → confirmação → `bloqueado` na mesma conversa, sem precisar "cobrar" |
| 9 | Coletor | `curl .../soc-edl-active/_count` com a key do coletor | `{"count":...}` |
| 10 | Coletor | mesma key em outro índice | `403` |
| 11 | Coletor | `/opt/edl/edl_export.py; echo rc=$?` | `rc=0`, `ip.txt`, `domain.txt`, `status.json` |
| 12 | Coletor | `systemctl list-timers edl-export.timer` + log | uma linha `EDL publicada` por minuto |
| 13 | Coletor | `curl -sk https://localhost/ip.txt` | `200` |
| 14 | Coletor | `curl -sk https://localhost/etc` | `404` |
| 15 | Firewall CLI | `ping count 3 host <coletor>` | nome resolve, resposta ICMP |
| 16 | Firewall CLI | `ssh port 443 host teste@<coletor>` + `tail` do `edl_access.log` | linha `"SSH-2.0-..." 400` com o IP do firewall |
| 17 | Panorama | Commit and Push → **Validate Commit** | `Configuration is valid` |
| 18 | Panorama | Push Scope → **Preview Changes** | só as suas mudanças (senão, não faça o push) |
| 19 | Firewall CLI (após push) | `request system external-list refresh type ip name <EDL>` + `show external-list detail name <EDL>` | lista válida, sem erro de conexão |
| 20 | Dashboard | F5 depois do PUT | painéis novos visíveis; re-adicionar o mapa |
