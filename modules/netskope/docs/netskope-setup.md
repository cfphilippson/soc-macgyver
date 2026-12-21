# Netskope — service account com privilégio mínimo (RBAC v3)

Com RBAC v3 ativo, tokens não são mais criados em *Settings → Tools → REST API v2*; eles saem de uma **service account**.

## 1. Role dedicada

**Settings → Administration → Roles → New Role**

- **Role Name:** `SIEM-URLList-Automation`
- **Não marque nenhum card** de área funcional (cada card libera um pacote inteiro de permissões).
- Marque um card qualquer só para a tabela granular aparecer, clique em **None** em todas as linhas de grupo e deixe apenas:
  - **Objects → Destination Profile:** `Manage And Apply`
  - **Objects → URL List:** `Manage And Apply` *(opcional, só se ainda usar URL Lists legadas)*
- **Save**.

## 2. Service account

**Settings → Administration → Admin Users → New → Service Account**

- **Name:** `elastic-siem-workflow-urllist`
- **Role:** `SIEM-URLList-Automation`
- **REST API Token:** gerar agora, com validade alinhada à sua política (ex.: 1 ano + lembrete de renovação).
- Copie o token (aparece uma única vez) direto para o connector do Kibana. Não cole em chats, tickets ou no repositório.

## 3. Validação rápida

Depois de criar o connector e o Workflow 01, rode o step `get_profile` (botão **Run step**) — é só leitura. Esperado: `200` com `name`, `values` e `values_count` do profile.

Toda alteração feita pela automação aparece no Netskope com `modify_by: elastic-siem-workflow-urllist`, separando a trilha de auditoria das ações humanas.
