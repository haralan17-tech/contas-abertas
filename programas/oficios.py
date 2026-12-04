"""Ofícios enviados pelo OSB: baixa a planilha "Controle de Protocolos" (link do OneDrive/SharePoint
do OSB) e atualiza a lista de ofícios no dados.json do site.

  python programas/oficios.py baixar URL   # baixa e grava programas/fontes_osb/oficios.xlsx
  python programas/oficios.py dados        # relê oficios.xlsx e atualiza osb.oficios no dados.json
"""
import io, json, os, sys, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
FO = os.path.join(AQUI, "fontes_osb")
XLSX = os.path.join(FO, "oficios.xlsx")
DADOS = os.path.join(os.path.dirname(AQUI), "dados.json")


def url_download(url):
    """Link de compartilhamento do OneDrive/SharePoint → download direto do arquivo."""
    if "sharepoint.com" in url or "1drv.ms" in url or "onedrive" in url:
        base = url.split("?")[0]
        return base + "?download=1"
    return url


def _get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (OSB Foz Contas Abertas)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(), r.headers.get("Content-Type", ""), r.geturl()


def baixar(url):
    import re
    tentativas = [url_download(url), url + ("&" if "?" in url else "?") + "download=1"]
    for u in tentativas:
        bruto, tipo, final = _get(u)
        if bruto[:2] == b"PK":
            break
        t = re.search(rb"<title>(.*?)</title>", bruto, re.S | re.I)
        print(f"tentativa sem planilha: {tipo}; {len(bruto)} bytes; destino {final.split('?')[0]}; título: {t.group(1)[:120].decode(errors='ignore').strip() if t else '-'}")
    else:
        raise SystemExit("o link não devolveu uma planilha .xlsx. Confira se o compartilhamento está como 'Qualquer pessoa com o link'.")
    import openpyxl
    ws = openpyxl.load_workbook(io.BytesIO(bruto), data_only=True).active
    cab = " ".join(str(c or "").lower() for c in next(ws.iter_rows(values_only=True)))
    if "assunto" not in cab or "protocolo" not in cab:
        raise SystemExit("a planilha baixada não tem as colunas esperadas (Assunto, data protocolo…): " + cab)
    with open(XLSX, "wb") as f:
        f.write(bruto)
    print(f"planilha baixada: {len(bruto)} bytes")


def dados():
    sys.path.insert(0, AQUI)
    from temas import ler_oficios
    of = ler_oficios(FO)
    with open(DADOS, encoding="utf-8") as f:
        d = json.load(f)
    if d.get("osb", {}).get("oficios") == of:
        print(f"ofícios: {len(of)} (sem mudança)")
        return
    d.setdefault("osb", {})["oficios"] = of
    with open(DADOS, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"ofícios: {len(of)} (atualizado); com aviso: {sum(1 for o in of if o['obs'])}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "baixar" and len(sys.argv) > 2:
        baixar(sys.argv[2])
    elif cmd == "dados":
        dados()
    else:
        print(__doc__)
