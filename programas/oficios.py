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
    return url.split("?")[0] + "?download=1" if ("sharepoint.com" in url or "1drv.ms" in url) else url


def baixar(url):
    """Como o navegador: abre o link de compartilhamento (recebe o cookie de visitante) e depois baixa."""
    import re, http.cookiejar, urllib.parse
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    op.addheaders = [("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"),
                     ("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"),
                     ("Accept-Language", "pt-BR,pt;q=0.9")]
    def get(u):
        with op.open(u, timeout=60) as r:
            return r.read(), r.headers.get("Content-Type", ""), r.geturl()
    pag, tipo, final = get(url)
    print(f"link aberto: {final.split('?')[0]} ({tipo}, {len(pag)} bytes); cookies: {sorted(c.name for c in jar)}")
    cand = [url_download(url), url + ("&" if "?" in url else "?") + "download=1"]
    if "/_layouts/15/" in final:  # link anônimo: Doc.aspx?sourcedoc={guid}&... → download.aspx?UniqueId={guid}
        q = urllib.parse.parse_qs(urllib.parse.urlparse(final).query)
        site = final.split("/_layouts/15/")[0]
        g = (q.get("sourcedoc") or q.get("UniqueId") or [""])[0].strip("{}")
        if g:
            cand.insert(0, f"{site}/_layouts/15/download.aspx?UniqueId={g}")
    m = re.search(rb'"FileGetUrl"\s*:\s*"([^"]+)"', pag) or re.search(rb'"downloadUrl"\s*:\s*"([^"]+)"', pag) or re.search(rb'"\.downloadUrl"\s*:\s*"([^"]+)"', pag)
    if m:
        cand.insert(0, m.group(1).decode().replace("\\u0026", "&").replace("\\/", "/"))
    for u in cand:
        bruto, tipo, fim = get(u)
        if bruto[:2] == b"PK":
            print("baixado de:", u.split("?")[0])
            break
        t = re.search(rb"<title>(.*?)</title>", bruto, re.S | re.I)
        print(f"tentativa sem planilha: {u.split('?')[0]} → {fim.split('?')[0]}; {tipo}; título: {t.group(1)[:80].decode(errors='ignore').strip() if t else '-'}")
    else:
        raise SystemExit("o link não devolveu uma planilha .xlsx.")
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
