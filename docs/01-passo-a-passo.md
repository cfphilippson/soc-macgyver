# Passo a passo: como o MacGyver foi construído

Ordem real em que tudo foi montado, com os comandos usados. Tudo no Kibana foi feito pelo **Dev Tools** (sem clicar em UI), exceto o mapa e a foto do painel. Dados e nomes são fictícios.

> Convenção: `kbn:/api/...` roda na API do Kibana a partir do Dev Tools; o resto é API do Elasticsearch.

---

## Parte 1 · Dashboard (WAF + Netskope)

1. **Geolocalização da fila do WAF** — mapping `geo.*`, pipeline `geoip` e `default_pipeline` no índice, depois `_update_by_query` para reprocessar o que já existia: [`dashboard/waf-geoip.http`](../dashboard/waf-geoip.http).
   - Validação: IPs públicos ganham país/cidade/ponto; IPs de documentação (`192.0.2.x`, `203.0.113.x`) ficam sem `geo`, como esperado.
2. **Dashboard via API** — `PUT kbn:/api/dashboards/soc-projeto-macgyver` ([`dashboard/macgyver-dashboard.http`](../dashboard/macgyver-dashboard.http)). Tipos de painel usados: `markdown`, `links`, `metric` (cor estática + subtítulo), `pie`, `data_table`.
3. **Mapa** — o choropleth (`region_map`) ficou feio e o painel `map` **é descartado pela API**. Solução:
   - App **Maps** → *Add layer* → **ES|QL** → `FROM soc-autoblock-queue | WHERE status IN ("bloqueado","renovado") AND geo.location IS NOT NULL | KEEP geo.location, ip, geo.city_name`;
   - pontos vermelhos `#E7664C`, borda branca, tamanho 10;
   - salvar na biblioteca como **"MacGyver · Mapa WAF"**;
   - no dashboard: *Edit → Add from library*. **Repita depois de todo `PUT`.**
4. **Foto** — adicionada pela UI (*Add → Image*). Não vai no JSON público.

![Dashboard](img/01-dashboard.svg)

## Parte 2 · Cortex XDR (hashes)

1. **Connector** com a API key em `secretHeaders` — [`modules/cortex-hash/elastic/connector/02-create-connector.http`](../modules/cortex-hash/elastic/connector/02-create-connector.http).
2. **Healthcheck** do connector antes de qualquer execução — [`00-healthcheck.yaml`](../modules/cortex-hash/elastic/workflows/00-healthcheck.yaml). Esperado: execução `completed`.
3. **Migração do workflow legado** que tinha a API key **hardcoded** nos `consts`: trocado para `connector-id` + `path`, chave antiga **revogada** no Cortex.
4. **Índice** `soc-cortex-hash-requests` e **workflow** de execução — [`modules/cortex-hash/elastic`](../modules/cortex-hash/elastic).
5. **Testes** — [`05-tests.http`](../modules/cortex-hash/elastic/05-tests.http): as 4 ações + idempotência + recusa.
6. **Tools e agente** — `03-tools.http` e `04-agent.http`. Teste no chat do Agent Builder.

![Agente Cortex](img/02-agente-cortex.svg)

## Parte 3 · EDL para o firewall

### 3.1 Elastic
1. Índices `soc-edl-active` (lista viva) e `soc-edl-requests` (auditoria).
2. Workflow — validações em Liquid, `elasticsearch.index` para incluir (id `tipo_valor`) e `elasticsearch.request DELETE` para remover.
3. Testes — [`05-tests.http`](../modules/edl-firewall/elastic/05-tests.http).
4. Tools + agente.

![Agente EDL](img/03-agente-edl.svg)

### 3.2 Coletor
1. API key **só leitura** em `soc-edl-active`.
2. Levantamento do padrão já usado no coletor (outro serviço rodava como `systemd timer` com `.env` e key em arquivo `600`) e replicação do mesmo padrão em `/opt/edl`.
3. Script, timer de 1 min, nginx HTTPS — [`modules/edl-firewall/docs/collector-install.md`](../modules/edl-firewall/docs/collector-install.md).

![Coletor](img/04-coletor.svg)

### 3.3 Firewall (Panorama)
1. Objetos EDL em **Shared** (IP List e Domain List, *Every five minutes*).
2. **Global Find** pelo nome da EDL antiga → inclusão da nova **nas regras de bloqueio que já existiam** (origem na regra de entrada, destino na de saída). Nenhuma regra nova.
3. Domain List entrou sozinha nas DNS Policies dos perfis de Anti-Spyware com `allow` — mantido igual à EDL antiga.
4. **Commit to Panorama** só com as próprias mudanças; **push** deixado para o time de firewall (ver perrengues).
5. Validação de rede pelo CLI do firewall (`ping` + `ssh port 443`).

Detalhes: [`modules/edl-firewall/docs/firewall-setup.md`](../modules/edl-firewall/docs/firewall-setup.md).

![Panorama](img/05-panorama-edl.svg)

## Parte 4 · Painel final e limpeza

1. Dashboard v4 com o 4º assistente: atalhos, card "EDL ativos", pizza da EDL e linha do tempo unificada com `METADATA _index`.
2. Limpeza dos dados de teste — [`dashboard/cleanup-test-data.http`](../dashboard/cleanup-test-data.http): listar, separar teste × real, `_delete_by_query` só do que é teste.
