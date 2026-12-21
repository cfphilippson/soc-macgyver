# Instalação do coletor (Linux)

Testado em Oracle Linux 8 com Python 3.6 (o script usa só a biblioteca padrão). Rode como root.

## 1. Diretório, URL e API key

```bash
mkdir -p /opt/edl && chmod 755 /opt/edl
cp edl.env.example /opt/edl/edl.env && vi /opt/edl/edl.env && chmod 600 /opt/edl/edl.env
```

Grave a API key **numa linha só, sozinha** (o `read -s` não ecoa nem vai para o histórico):

```bash
read -rsp "API key (encoded): " K; echo; printf '%s' "$K" | tr -d '[:space:]' > /opt/edl/.es_api_key; chmod 600 /opt/edl/.es_api_key; unset K
```

> Rode o `read` sozinho. Se você colar o `read` junto com outros comandos, a linha seguinte vira a "key" e o Elasticsearch responde `Illegal base64 character`.

Teste (o primeiro deve dar `{"count":...}`, o segundo `403` — a key não enxerga mais nada):

```bash
source /opt/edl/edl.env
curl -s -H "Authorization: ApiKey $(cat /opt/edl/.es_api_key)" "$EDL_ES_URL/soc-edl-active/_count"; echo
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: ApiKey $(cat /opt/edl/.es_api_key)" "$EDL_ES_URL/qualquer-outro-indice/_count"
```

## 2. Script e agendamento

```bash
install -m 700 edl_export.py /opt/edl/edl_export.py
/opt/edl/edl_export.py; echo rc=$?; ls -l /var/www/edl/; cat /var/www/edl/status.json
cp systemd/edl-export.* /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now edl-export.timer
```

O que o script garante:

- **Troca atômica** de `ip.txt` / `domain.txt` — o firewall nunca lê arquivo pela metade.
- **Falha de consulta não zera a EDL** — se o Elasticsearch não responder, os arquivos atuais são mantidos.
- **Defesa em profundidade** — revalida cada item (IPv4 público, domínio bem formado) e descarta o resto com log.
- `status.json` com nó, horário e contagens, para monitoração.

## 3. nginx (HTTPS)

```bash
dnf install -y nginx
mkdir -p /etc/nginx/edl && H=$(hostname -f)
openssl req -x509 -nodes -newkey rsa:2048 -days 365 -keyout /etc/nginx/edl/edl.key -out /etc/nginx/edl/edl.crt -subj "/CN=$H" -addext "subjectAltName=DNS:$H"
chmod 600 /etc/nginx/edl/edl.key
cp nginx/edl.conf /etc/nginx/conf.d/edl.conf
nginx -t && systemctl enable --now nginx
curl -sk -o /dev/null -w '%{http_code}\n' https://localhost/ip.txt   # 200
```

Prefira um certificado da sua CA interna no lugar do autoassinado.

## Ativo-ativo

Dois coletores podem servir a mesma lista: os dois só **leem** o índice, então não há conflito. No firewall, cada coletor vira um objeto EDL (a EDL não tem URL de failover) — ou use um nome DNS único apontando para os dois.
