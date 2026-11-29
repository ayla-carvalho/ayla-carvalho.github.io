"""Gera o site da Ayla na pasta _site/.

Uso:
    python build.py            # gera o site
    python build.py --ver      # gera e abre em http://localhost:8000

Lê:
    config.toml         textos gerais (nome, descrição, sobre, nomes das seções)
    obras.csv           uma linha por obra (tipo 3D ou pintura)
    participacoes.csv   uma linha por participação especial
    desenhos/           fotos originais das obras
    modelo.html         esqueleto da página
    assets/             estilo, script e fontes

Requer: Python 3.11+, Pillow e fontTools  (pip install -r requirements.txt)
"""

from __future__ import annotations

import csv
import html
import re
import shutil
import sys
import tomllib
import unicodedata
from urllib.parse import quote
from datetime import date
from pathlib import Path

from PIL import Image, ImageOps

RAIZ = Path(__file__).resolve().parent
SAIDA = RAIZ / "_site"
DESENHOS = RAIZ / "desenhos"

LADO_GRANDE = 1800        # maior lado da imagem ampliada (px)
LARGURA_MINIATURA = 720
QUALIDADE = 84

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]

avisos: list[str] = []


def esc(texto) -> str:
    return html.escape(str(texto or ""), quote=True)


def simplificar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    t = "".join(c.lower() if c.isalnum() else "-" for c in t)
    while "--" in t:
        t = t.replace("--", "-")
    return t.strip("-") or "obra"


# ---------------------------------------------------------------- datas

def ler_data(texto: str, onde: str) -> tuple[int, int, int] | None:
    """Aceita 26/11/2026, 11/2026, 2026 ou 2026-11-26. Devolve (ano, mês, dia); 0 = não informado."""
    t = (texto or "").strip()
    if not t:
        return None
    formatos = [
        (r"(\d{1,2})/(\d{1,2})/(\d{4})", lambda m: (int(m[3]), int(m[2]), int(m[1]))),
        (r"(\d{4})-(\d{1,2})-(\d{1,2})", lambda m: (int(m[1]), int(m[2]), int(m[3]))),
        (r"(\d{1,2})/(\d{4})", lambda m: (int(m[2]), int(m[1]), 0)),
        (r"(\d{4})", lambda m: (int(m[1]), 0, 0)),
    ]
    for padrao, montar in formatos:
        m = re.fullmatch(padrao, t)
        if m:
            ano, mes, dia = montar(m)
            try:
                if mes:
                    date(ano, mes, dia or 1)
                return ano, mes, dia
            except ValueError:
                break
    avisos.append(f"{onde}: data '{t}' não reconhecida (use 26/11/2026, 11/2026 ou 2026)")
    return None


def data_por_extenso(d: tuple[int, int, int] | None) -> str:
    if not d:
        return ""
    ano, mes, dia = d
    if not mes:
        return str(ano)
    if not dia:
        return f"{MESES[mes - 1]} de {ano}"
    return f"{'1º' if dia == 1 else dia} de {MESES[mes - 1]} de {ano}"


def data_curta(d: tuple[int, int, int] | None) -> str:
    """Versão compacta para os cards: 26 nov. 2026, nov. 2026 ou 2026."""
    if not d:
        return ""
    ano, mes, dia = d
    if not mes:
        return str(ano)
    abrev = MESES[mes - 1] if mes == 5 else MESES[mes - 1][:3] + "."
    return f"{dia} {abrev} {ano}" if dia else f"{abrev} {ano}"


def data_iso(d: tuple[int, int, int] | None) -> str:
    if not d:
        return ""
    ano, mes, dia = d
    return f"{ano:04d}" + (f"-{mes:02d}" if mes else "") + (f"-{dia:02d}" if mes and dia else "")


def ordem_por_data(item: dict):
    """Mais recentes primeiro; sem data vão para o fim (na ordem da planilha)."""
    d = item["data"]
    return (0, -d[0], -d[1], -d[2]) if d else (1,)


def html_data(d, curta: bool = False) -> str:
    texto = data_curta(d) if curta else data_por_extenso(d)
    return f'<time datetime="{data_iso(d)}">{texto}</time>' if d else ""


# ---------------------------------------------------------------- planilhas e imagens

def ler_planilha(nome: str) -> list[tuple[int, dict]]:
    caminho = RAIZ / nome
    if not caminho.exists():
        return []
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return [
            (n, {k.strip().lower(): (v or "").strip() for k, v in linha.items() if k})
            for n, linha in enumerate(csv.DictReader(f), start=2)
        ]


imagens: dict[str, dict] = {}


def preparar_imagem(arquivo: str) -> dict | None:
    """Cria a versão grande e a miniatura de desenhos/<arquivo> (uma vez só)."""
    if arquivo in imagens:
        return imagens[arquivo]
    origem = DESENHOS / arquivo
    if not origem.exists():
        return None
    destino = SAIDA / "obras"
    destino.mkdir(parents=True, exist_ok=True)
    base = simplificar(Path(arquivo).stem)
    with Image.open(origem) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        grande = im.copy()
        grande.thumbnail((LADO_GRANDE, LADO_GRANDE), Image.LANCZOS)
        grande.save(destino / f"{base}-g.jpg", quality=QUALIDADE, optimize=True, progressive=True)
        mini = im.copy()
        mini.thumbnail((LARGURA_MINIATURA, LARGURA_MINIATURA * 3), Image.LANCZOS)
        mini.save(destino / f"{base}-p.jpg", quality=QUALIDADE - 4, optimize=True, progressive=True)
    imagens[arquivo] = {
        "grande": f"obras/{base}-g.jpg", "gw": grande.width, "gh": grande.height,
        "mini": f"obras/{base}-p.jpg", "pw": mini.width, "ph": mini.height,
    }
    return imagens[arquivo]


# ---------------------------------------------------------------- nome em destaque

def assinatura_svg(linhas: list[str], nome: str) -> str:
    """Desenha o nome como SVG, medindo a largura real de cada linha na fonte."""
    from fontTools.ttLib import TTFont

    fonte = TTFont(RAIZ / "assets" / "fontes" / "archivo-black.woff")
    unidades = fonte["head"].unitsPerEm
    mapa = fonte.getBestCmap()
    larguras = fonte["hmtx"].metrics
    tamanho, entrelinha, margem = 200, 178, 8

    def largura(texto: str) -> float:
        return sum(larguras[mapa[ord(c)]][0] for c in texto if ord(c) in mapa) * tamanho / unidades

    maior = max(largura(l) for l in linhas)
    altura = entrelinha * (len(linhas) - 1) + tamanho * 0.74 + margem * 2 + 4
    partes = "".join(
        f'<text x="{margem}" y="{margem + tamanho * 0.72 + i * entrelinha:.0f}" '
        f'class="linha linha-{i + 1}">{esc(l)}</text>'
        for i, l in enumerate(linhas)
    )
    return (
        f'<svg class="assinatura" viewBox="0 0 {maior + margem * 2:.0f} {altura:.0f}" '
        f'role="img" aria-labelledby="titulo-nome">'
        f'<title id="titulo-nome">{esc(nome)}</title>{partes}</svg>'
    )


# ---------------------------------------------------------------- partes da página

def html_obras(obras: list[dict], vazio: str) -> str:
    if not obras:
        return f'<p class="vazio">{esc(vazio)}</p>'
    itens = []
    for o in obras:
        img = o["img"]
        extenso = data_por_extenso(o["data"])
        legenda = ", ".join(p for p in (o["tecnica"], extenso) if p)
        titulo = f"<h3>{esc(o['titulo'])}</h3>" if o["titulo"] else ""
        tecnica = f'<p class="tecnica">{esc(o["tecnica"])}</p>' if o["tecnica"] else ""
        quando = f'<p class="data">{html_data(o["data"], curta=True)}</p>' if o["data"] else ""
        alt = ", ".join(p for p in (o["titulo"], o["tecnica"].lower()) if p) or "Obra da artista"
        itens.append(f"""
        <li class="obra">
          <a class="obra-link" href="{img['grande']}"
             data-titulo="{esc(o['titulo'])}" data-legenda="{esc(legenda)}"
             data-descricao="{esc(o['descricao'])}"
             data-largura="{img['gw']}" data-altura="{img['gh']}">
            <img src="{img['mini']}" width="{img['pw']}" height="{img['ph']}"
                 alt="{esc(alt)}" loading="lazy" decoding="async">
          </a>
          {titulo}{tecnica}{quando}
        </li>""")
    return f'<ul class="obras">{"".join(itens)}\n      </ul>'


def html_participacoes(itens: list[dict]) -> str:
    blocos = []
    for p in itens:
        img = p["img"]
        figura = (
            f'<img src="{img["mini"]}" width="{img["pw"]}" height="{img["ph"]}" alt="" loading="lazy">'
            if img else ""
        )
        quando = f'<p class="data">{html_data(p["data"])}</p>' if p["data"] else ""
        link = f'<a class="botao" href="{esc(p["link"])}" target="_blank" rel="noopener">Ver no site</a>' if p["link"] else ""
        blocos.append(f"""
      <article class="participacao{' com-imagem' if figura else ''}">
        {figura}
        <div>
          <h3>{esc(p['onde'])}</h3>
          {quando}
          <p>{esc(p['descricao'])}</p>
          {link}
        </div>
      </article>""")
    return "".join(blocos)


def secao(id_: str, titulo: str, conteudo: str) -> str:
    return f"""
    <section class="secao" id="{id_}" aria-labelledby="t-{id_}">
      <h2 id="t-{id_}">{esc(titulo)}</h2>
      {conteudo}
    </section>"""


def html_paragrafos(texto: str) -> str:
    partes = [p.strip() for p in (texto or "").strip().split("\n\n") if p.strip()]
    return "".join(f"<p>{esc(' '.join(p.split()))}</p>" for p in partes)


# ---------------------------------------------------------------- principal

def main() -> int:
    config = tomllib.loads((RAIZ / "config.toml").read_text(encoding="utf-8"))
    site, nomes = config["site"], config.get("secoes", {})

    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    shutil.copytree(RAIZ / "assets", SAIDA / "assets")

    # Obras
    obras_3d, pinturas = [], []
    for n, linha in ler_planilha("obras.csv"):
        arquivo = linha.get("arquivo", "")
        if not arquivo:
            continue
        img = preparar_imagem(arquivo)
        if not img:
            avisos.append(f"obras.csv linha {n}: '{arquivo}' não está na pasta desenhos/ (obra pulada)")
            continue
        tipo = simplificar(linha.get("tipo", ""))
        if tipo not in ("3d", "pintura", "pinturas", "obra"):
            avisos.append(f"obras.csv linha {n}: tipo '{linha.get('tipo')}' desconhecido; use 3D ou pintura (considerei 3D)")
        obra = {
            "titulo": linha.get("titulo", ""),
            "tecnica": linha.get("tecnica", ""),
            "data": ler_data(linha.get("data", ""), f"obras.csv linha {n}"),
            "descricao": linha.get("descricao", ""),
            "img": img,
        }
        (pinturas if tipo.startswith("pintura") else obras_3d).append(obra)
    obras_3d.sort(key=ordem_por_data)
    pinturas.sort(key=ordem_por_data)

    # Participações
    participacoes = []
    for n, linha in ler_planilha("participacoes.csv"):
        if not (linha.get("onde") or linha.get("descricao")):
            continue
        arquivo = linha.get("imagem", "")
        img = preparar_imagem(arquivo) if arquivo else None
        if arquivo and not img:
            avisos.append(f"participacoes.csv linha {n}: imagem '{arquivo}' não está na pasta desenhos/")
        participacoes.append({
            "onde": linha.get("onde", ""),
            "descricao": linha.get("descricao", ""),
            "link": linha.get("link", ""),
            "data": ler_data(linha.get("data", ""), f"participacoes.csv linha {n}"),
            "img": img,
        })
    participacoes.sort(key=ordem_por_data)

    # Seções e menu
    t3d = nomes.get("obras_3d", "Obras em 3D")
    tpin = nomes.get("pinturas", "Pinturas")
    tpart = nomes.get("participacoes", "Participações especiais")
    tsobre = nomes.get("sobre", "Sobre")
    contato = site.get("contato", "").strip()
    sobre = f'<div class="texto">{html_paragrafos(site.get("sobre", ""))}</div>'
    whatsapp = re.sub(r"\D", "", site.get("whatsapp", ""))
    if whatsapp or contato:
        botoes = ""
        if whatsapp:
            texto = quote(site.get("mensagem_whatsapp", ""))
            botoes += (f'<a class="botao" href="https://wa.me/{whatsapp}?text={texto}" '
                       f'target="_blank" rel="noopener">Conversar pelo WhatsApp</a>')
        if contato:
            botoes += f'<p class="email">Ou escreva para <a href="mailto:{esc(contato)}">{esc(contato)}</a></p>'
        sobre += f'<div class="fale"><h3>Fale conosco</h3>{botoes}</div>'

    secoes = [
        ("obras-3d", t3d, html_obras(obras_3d, nomes.get("vazio_obras_3d", "Em breve."))),
        ("pinturas", tpin, html_obras(pinturas, nomes.get("vazio_pinturas", "Em breve."))),
    ]
    if participacoes:
        secoes.append(("participacoes", tpart, html_participacoes(participacoes)))
    secoes.append(("sobre", tsobre, sobre))

    menu = "".join(f'<a href="#{i}">{esc(t)}</a>' for i, t, _ in secoes)
    endereco = site.get("endereco", "").strip().rstrip("/")
    capa = (obras_3d or pinturas)[0]["img"]["mini"] if (obras_3d or pinturas) else ""

    trocas = {
        "{{nome}}": esc(site["nome"]),
        "{{descricao}}": esc(site.get("descricao", "")),
        "{{assinatura}}": assinatura_svg(site.get("nome_linhas") or [site["nome"]], site["nome"]),
        "{{menu}}": menu,
        "{{secoes}}": "".join(secao(*s) for s in secoes),
        "{{og_imagem}}": (
            f'<meta property="og:image" content="{esc(endereco + "/" + capa)}">' if endereco and capa else ""
        ),
        "{{ano}}": str(date.today().year),
    }
    pagina = (RAIZ / "modelo.html").read_text(encoding="utf-8")
    for chave, valor in trocas.items():
        pagina = pagina.replace(chave, valor)
    (SAIDA / "index.html").write_text(pagina, encoding="utf-8")
    (SAIDA / ".nojekyll").write_text("")

    print(f"Site gerado em {SAIDA}: {len(obras_3d)} obra(s) em 3D, {len(pinturas)} pintura(s), "
          f"{len(participacoes)} participação(ões).")
    for a in avisos:
        print("  aviso:", a)
    return 0


if __name__ == "__main__":
    codigo = main()
    if "--ver" in sys.argv:
        import functools
        import http.server
        import webbrowser

        manipulador = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(SAIDA))
        print("Abrindo http://localhost:8000  (Ctrl+C para parar)")
        webbrowser.open("http://localhost:8000")
        http.server.ThreadingHTTPServer(("localhost", 8000), manipulador).serve_forever()
    sys.exit(codigo)
