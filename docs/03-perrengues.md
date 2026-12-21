# Perrengues (e como foram resolvidos)

Registro honesto do que deu errado no caminho. Cada item: **sintoma → causa → solução**.

## Kibana / Dashboards API

**1. Mapa feio e, depois, sumindo.**
O choropleth por país ficou ilegível; ao trocar por um painel `map` no JSON, o `PUT` respondeu com `dropped_panel` (tipo `map`).
→ A Dashboards API (9.x) não persiste painéis `map`.
→ Mapa criado no app Maps com camada **ES|QL de pontos**, salvo na biblioteca e re-adicionado com *Add from library* após cada `PUT`.

**2. "Apliquei o PUT e o painel continua igual".**
→ A aba estava em modo de edição com o estado antigo em memória.
→ *Exit edit → Discard changes* e F5. Confirme pela resposta do `PUT` (ela devolve o JSON gravado).

**3. Console: "The selected request contains errors".**
→ Restos de requisições anteriores no editor / JSON multilinha colado pela metade.
→ Limpar o editor e colar o JSON em **uma linha**.

**4. `filter_path` não funciona na API de execuções de workflow.**
→ É API do Kibana, não do Elasticsearch. Leia a execução inteira.

## Workflows

**5. Step HTTP falha mesmo com `fallback`.**
API do Cortex respondeu HTTP 500 ("already added") e o workflow terminou `failed`.
→ `on-failure.fallback` sozinho não impede o step de ser marcado como falho.
→ `continue: true` + fallback que **guarda o erro** em variável + step seguinte que **classifica** (`ja_existia`, `nao_estava`, `erro`). Nunca assumir sucesso quando o erro não é reconhecido.

**6. Remover hash que não está na lista = `erro`.**
→ A API devolve `Could not update - invalid filter`.
→ Mapeado para `nao_estava`, **somente** nas ações de remoção.

**7. Testei e a execução mostrava a versão antiga do workflow.**
→ O teste rodou antes do `PUT` com a correção.
→ Confira o campo de versão da execução; aplique o `PUT` antes de testar.

**8. Liquid: filtro dentro do `for` dá erro.**
→ `{% for x in lista | split: ',' %}` não é aceito.
→ `{% assign arr = lista | split: ',' %}{% for x in arr %}`. Expressões complexas foram validadas localmente com **liquidjs** antes de subir.

**9. Não existe step para apagar documento.**
→ Sem `elasticsearch.delete`.
→ `elasticsearch.request` com `method: DELETE` e `path: /<index>/_doc/<id>?refresh=true`. O `*` de domínios wildcard foi normalizado no id (`*` → `wildcard`) para não quebrar o path.

**10. `@timestamp` gravado errado.**
→ `{{ 'now' | date: '%s' | times: 1000 }}` (epoch em milissegundos).

## Agent Builder

**11. Agente "anuncia e trava".**
Respondia "Consultando o histórico…" e parava; o analista tinha que mandar outra mensagem.
→ Instruções genéricas ("chame as tools") não bastaram.
→ Regra no **topo** das instruções: *a primeira ação é chamar a tool, sem texto antes; proibido escrever "consultando"; a próxima pergunta vem na mesma resposta*. Testar sempre em **conversa nova** após o `PUT` do agente.

**12. Agente preenchendo campos que o usuário não deu.**
→ Inventou um comentário ("bloqueio solicitado via chat").
→ Regra explícita: campo opcional não informado fica vazio.

## Segredos

**13. API key hardcoded no YAML de um workflow legado.**
→ Rotacionada, movida para connector (`secretHeaders`), chave antiga revogada.

**14. API key colada no chat / terminal.**
→ Tratar como vazada: invalidar (`DELETE /_security/api_key {"ids":[...]}`) e criar outra. O impacto era baixo (só leitura em um índice), mas a regra vale igual.

**15. `Illegal base64 character 20` / `2e` na API key.**
→ O `read -rsp` foi colado **junto** com a linha seguinte: o `read` consumiu o comando seguinte como se fosse a key (o `20` é espaço, o `2e` é ponto).
→ Rodar o `read` **sozinho**, colar só a key, e gravar com `tr -d '[:space:]'`. Conferir o tamanho com `wc -c`.

## Coletor

**16. Onde ficava o padrão do coletor?**
Não havia nada em `/opt/soc*` nem no crontab; um `grep -rl` achou o serviço existente em `/etc/systemd/system`.
→ `systemctl cat <serviço>` mostrou o padrão (script em `/opt/<projeto>`, `.env` e key em arquivos `600`, timer de 1 min), que foi replicado.

**17. `sed` para trocar autenticação do nginx não pegou.**
→ Regex frágil (indentação/escape). Em config pequena, **reescreva o arquivo inteiro** com heredoc e valide com `nginx -t`.

**18. IP de teste sumindo da EDL.**
`203.0.113.10` foi aceito pelo workflow mas não apareceu no `ip.txt`.
→ Não é bug: o coletor revalida com `ipaddress.is_global` e descarta faixas de documentação. Para teste ponta a ponta, use um domínio `.example`.

## Firewall / Panorama

**19. API do Panorama x EDL.**
→ A API exigiria commit+push a cada bloqueio e credencial administrativa no automatismo. EDL elimina os dois.

**20. "Certificate profile must be configured before enabling username and password".**
→ O PAN-OS não aceita Client Authentication na EDL sem Certificate Profile, e o profile usado pelos firewalls vive em Templates (outro time).
→ EDL sem autenticação, HTTPS, e **restrição por IP de origem** no nginx.

**21. Sem "Test Source URL" no Panorama.**
→ Em objetos Shared do Panorama o botão não aparece.
→ Teste pelo CLI de um firewall: `ping host <coletor>` e o truque `ssh port 443 host teste@<coletor>` (abre o TCP; o nginx loga `"SSH-2.0-..." 400` com o IP de origem). Atenção à ordem: `ssh host x port 443` dá *Invalid syntax*.

**22. Onde a EDL antiga era usada?**
Buscas por regra em device groups específicos não achavam nada.
→ **Global Find** (lupa no canto superior direito) pelo nome do objeto mostra todas as regras e perfis, em qualquer device group.

**23. Domain List "bloqueando" só no papel.**
→ Toda Domain List entra automaticamente nas DNS Policies de Anti-Spyware com ação `allow` (só log). A EDL antiga também estava assim. Decisão: manter o padrão existente; para bloquear de fato, `sinkhole`.

**24. O push que quase levou mudanças de outras pessoas.**
No Push Scope, 63 de 69 firewalls estavam **Out of Sync**, e o *Preview Changes* mostrava exclusões de objetos que não eram nossas. "Include Device and Network Templates" também vinha marcado.
→ **Não fazer o push.** Fazer só *Commit to Panorama* com as próprias mudanças e deixar o push com o time de firewall, que conhece as pendências (e respeitando o freezing).

## Dados

**25. Painel com dados de teste.**
→ Antes de divulgar, listar tudo por índice/alvo/chamado e apagar **só** o que é teste (`_delete_by_query` com filtro explícito). Registro de auditoria real não se apaga.
