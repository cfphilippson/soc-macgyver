#!/usr/bin/python3
# EDL export - le soc-edl-active no Elastic e publica ip.txt / domain.txt para o Panorama.
# Compativel com Python 3.6 (somente stdlib). Roda via systemd timer a cada 1 min.
import fcntl, ipaddress, json, logging, os, re, socket, sys, tempfile, time
import urllib.request, urllib.error

BASE_DIR = os.environ.get("EDL_BASE_DIR", "/opt/edl")
ENV_FILE = os.path.join(BASE_DIR, "edl.env")
if os.path.exists(ENV_FILE):
    for linha in open(ENV_FILE):
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            k, v = linha.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

ES_URL = os.environ["EDL_ES_URL"].rstrip("/")
ES_INDEX = os.environ.get("EDL_ES_INDEX", "soc-edl-active")
ES_KEY_FILE = os.environ.get("EDL_ES_KEY_FILE", os.path.join(BASE_DIR, ".es_api_key"))
OUT_DIR = os.environ.get("EDL_OUT_DIR", "/var/www/edl")
LOG_FILE = os.environ.get("EDL_LOG", "/var/log/edl.log")
LOCK_FILE = os.environ.get("EDL_LOCK", "/run/edl.lock")
MAX_ITENS = int(os.environ.get("EDL_MAX_ITENS", "10000"))
NODE = socket.gethostname()

logging.basicConfig(filename=LOG_FILE, level=logging.INFO,
                    format="%(asctime)s " + NODE + " %(levelname)s %(message)s")
log = logging.getLogger("edl")

DOMINIO_RE = re.compile(r"^(\*\.)?([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def busca():
    key = open(ES_KEY_FILE).read().strip()
    corpo = json.dumps({"size": MAX_ITENS, "track_total_hits": True,
                        "_source": ["tipo", "valor"], "sort": [{"valor": "asc"}]}).encode()
    req = urllib.request.Request(ES_URL + "/" + ES_INDEX + "/_search", data=corpo, method="POST",
                                 headers={"Authorization": "ApiKey " + key,
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def ip_ok(v):
    try:
        ip = ipaddress.ip_address(v)
    except ValueError:
        return False
    return ip.version == 4 and ip.is_global


def grava(nome, linhas):
    destino = os.path.join(OUT_DIR, nome)
    fd, tmp = tempfile.mkstemp(dir=OUT_DIR, prefix="." + nome)
    with os.fdopen(fd, "w") as f:
        f.write("".join(l + "\n" for l in linhas))
    os.chmod(tmp, 0o644)
    os.replace(tmp, destino)  # troca atomica: o Panorama nunca le arquivo pela metade


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    lock = open(LOCK_FILE, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log.warning("execucao anterior ainda em andamento, pulando")
        return 0

    try:
        res = busca()
    except (urllib.error.URLError, OSError, ValueError) as e:
        # Falha na consulta: mantem os arquivos atuais (nao zera a EDL do Panorama).
        log.error("falha ao consultar %s: %s - arquivos mantidos", ES_INDEX, e)
        return 1

    total = res["hits"]["total"]["value"]
    if total > MAX_ITENS:
        log.warning("indice tem %d itens, exportando apenas %d", total, MAX_ITENS)

    ips, dominios, descartados = set(), set(), 0
    for h in res["hits"]["hits"]:
        s = h.get("_source", {})
        tipo, valor = s.get("tipo"), str(s.get("valor", "")).strip().lower()
        if tipo == "ip" and ip_ok(valor):
            ips.add(valor)
        elif tipo == "dominio" and DOMINIO_RE.match(valor):
            dominios.add(valor)
        else:
            descartados += 1
            log.warning("item descartado (defesa em profundidade): id=%s tipo=%s valor=%s",
                        h.get("_id"), tipo, valor)

    grava("ip.txt", sorted(ips, key=lambda x: ipaddress.ip_address(x)))
    grava("domain.txt", sorted(dominios))
    grava("status.json", [json.dumps({"node": NODE, "atualizado_em": int(time.time()),
                                      "ips": len(ips), "dominios": len(dominios),
                                      "descartados": descartados})])
    log.info("EDL publicada: %d IPs, %d dominios, %d descartados", len(ips), len(dominios), descartados)
    return 0


if __name__ == "__main__":
    sys.exit(main())
