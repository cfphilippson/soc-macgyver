# WAF Akamai · autoblock e bloqueio manual de IPs

Módulo publicado em repositório próprio: **[cfphilippson/akamai-waf-auto-blocklist](https://github.com/cfphilippson/akamai-waf-auto-blocklist)**.

Modelo *pull*: o Elastic grava pedidos numa fila (`soc-autoblock-queue`) e um script no coletor assina EdgeGrid e atualiza a client list do Akamai. Suporta ativo-ativo (claim do pedido antes da chamada), lista temporária (7 dias) e permanente, e um agente no Kibana para bloqueio manual.

O MacGyver usa a fila para os cards, a pizza, a tabela de origem e o mapa. Para a geolocalização, aplique [`../../dashboard/waf-geoip.http`](../../dashboard/waf-geoip.http).
