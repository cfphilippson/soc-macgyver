# Configuração no Panorama / PAN-OS

A EDL inverte o modelo de integração: **o SIEM não acessa o firewall — o firewall busca a lista no coletor.** Depois da configuração inicial, nenhum bloqueio ou desbloqueio exige commit.

## Por que EDL e não a API do Panorama

| | EDL hospedada | API (objetos + commit) | API User-ID (DAG) |
|---|---|---|---|
| Domínios | ✅ | ✅ | ❌ só IP |
| Commit/push por mudança | ❌ | ✅ **sempre** | ❌ |
| Latência | refresh da EDL (mín. 5 min) | commit + push | segundos |
| Credencial no coletor | só leitura no SIEM | admin com commit | role User-ID |

Commit automatizado disputa o lock com o time de firewall e pode empurrar mudanças pendentes de outros admins.

## 1. Objetos EDL (em Shared)

*Objects → External Dynamic Lists → Add*, com **Shared** marcado — um objeto em Shared vale para todos os device groups:

| Name | Type | Source | Check for updates |
|---|---|---|---|
| `EDL-SIEM-IP-01` | IP List | `https://edl-collector-01.corp.example/ip.txt` | Every five minutes |
| `EDL-SIEM-DOM-01` | Domain List | `https://edl-collector-01.corp.example/domain.txt` | Every five minutes |

> **Client Authentication exige Certificate Profile.** O PAN-OS recusa usuário/senha sem profile (`certificate profile must be configured before enabling username and password`). Como o profile usado pelos firewalls vive em **Templates**, a alternativa sem depender disso é deixar a EDL sem autenticação e **restringir por IP de origem** no nginx (a lista é uma blocklist, não um segredo).

## 2. Usar a EDL onde já se bloqueia

Não precisa de regra nova. Ache onde a EDL atual é usada (**Global Find** pelo nome do objeto) e inclua a nova ao lado:

- **IP List** → regras de bloqueio existentes: na **origem** da regra de entrada e no **destino** da regra de saída.
- **Domain List** → entra **automaticamente** nas *DNS Policies* de todos os perfis de Anti-Spyware, com ação padrão `allow` (só log). Para bloquear via DNS, troque para `sinkhole`. Mantenha o padrão que já funciona no seu ambiente.

## 3. Commit e push com segurança

- **Commit and Push → Commit Changes Made By:** só o seu usuário.
- **Validate Commit** antes.
- No **Push Scope**, olhe a coluna *Last Commit State*. Firewalls **Out of Sync** já têm mudanças pendentes de outras pessoas: o **Preview Changes** mostra tudo o que vai junto. Se aparecer algo que não é seu, faça só **Commit to Panorama** e combine o push com o dono das pendências.
- Desmarque **Include Device and Network Templates** se você não alterou templates.

## 4. Validação

Antes do push (o objeto ainda não existe no firewall), teste o caminho pelo CLI de um firewall:

```
ping count 3 host edl-collector-01.corp.example
ssh port 443 host teste@edl-collector-01.corp.example
```

O `ssh` na 443 não fecha o TLS, mas **abre o TCP**: se aparecer uma linha `"SSH-2.0-..." 400` no `edl_access.log` do coletor (com o IP do firewall), a porta está liberada — e você já descobre o IP de origem para fechar o `allow` do nginx.

Depois do push:

```
request system external-list refresh type ip name EDL-SIEM-IP-01
show external-list detail name EDL-SIEM-IP-01
```
