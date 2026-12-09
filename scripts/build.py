"""Gera os SVGs do README de perfil com a identidade visual do portfólio.

    python scripts/build.py            # tudo (cards estáticos + atividade)
    python scripts/build.py static     # só os cards estáticos
    python scripts/build.py metrics    # só atividade (stats, linguagens e calendário)

A parte de atividade consulta a API GraphQL do GitHub usando o token da
variável GITHUB_TOKEN (na Action ele já existe automaticamente). Com o secret
METRICS_TOKEN (token pessoal com acesso de leitura) os repositórios privados
também entram nos números e nas linguagens. Se a consulta
falhar, os SVGs de atividade que já existem são mantidos.
Para testar o visual sem internet: METRICS_FIXTURE=arquivo.json.

Usa só a biblioteca padrão do Python.
"""
import base64
import json
import os
import sys
import urllib.request
from datetime import date, datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
IMG = ROOT / "assets" / "img"
OUT = ROOT / "profile"
USER = "MirelaBerto"
SITE = "mirelaberto.github.io/portfolio-mirela"

# ───────────────────────── paleta do portfólio ─────────────────────────
BG = "#020617"
BG2 = "#0a0f1e"
BG3 = "#0d1224"
PURPLE = "#8B5CF6"
PURPLE_L = "#a78bfa"
BLUE = "#38BDF8"
PINK = "#EC4899"
TEXT = "#F8FAFC"
TEXT2 = "#94A3B8"
TEXT3 = "#64748B"
BORDER = "#1e293b"

W = 900          # largura das peças de largura total
CW = 440         # largura dos cards (2 por linha)


# ───────────────────────── utilidades ─────────────────────────

def b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def font_css(weights=(400, 600, 800), mono=True) -> str:
    """As fontes vão embutidas: SVG dentro de <img> não carrega fontes externas."""
    css = ""
    for w in weights:
        css += ("@font-face{font-family:'InterP';font-weight:%d;"
                "src:url(data:font/woff2;base64,%s) format('woff2');}"
                % (w, b64(FONTS / f"inter-latin-{w}-normal.woff2")))
    if mono:
        css += ("@font-face{font-family:'MonoP';font-weight:500;"
                "src:url(data:font/woff2;base64,%s) format('woff2');}"
                % b64(FONTS / "jetbrains-mono-latin-500-normal.woff2"))
    css += (".s{font-family:'InterP',Inter,'Segoe UI',system-ui,sans-serif;}"
            ".m{font-family:'MonoP','JetBrains Mono',Consolas,monospace;font-weight:500;}")
    return css


def defs_grad() -> str:
    return (
        '<linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{PURPLE_L}"/><stop offset=".5" stop-color="{BLUE}"/>'
        f'<stop offset="1" stop-color="{PINK}"/></linearGradient>'
        '<linearGradient id="gh" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{PURPLE}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>'
    )


def svg(width, height, body, css="", label=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">'
        f'<defs>{defs_grad()}</defs><style>{css}</style>{body}</svg>'
    )


def text_width(s: str, size: float, bold=False) -> float:
    """Largura aproximada de um texto em Inter (suficiente para quebrar linhas)."""
    w = 0.0
    for ch in s:
        if ch in "il.,:;'|!·":
            w += 0.28
        elif ch in "fjrt() ":
            w += 0.34
        elif ch in "mwMW":
            w += 0.86
        elif ch.isupper() or ch.isdigit():
            w += 0.66
        else:
            w += 0.54
    return w * size * (1.05 if bold else 1.0)


def wrap(texto: str, size: float, max_w: float, bold=False):
    linhas, atual = [], ""
    for palavra in texto.split():
        tentativa = (atual + " " + palavra).strip()
        if text_width(tentativa, size, bold) <= max_w or not atual:
            atual = tentativa
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def chip(x, y, label, size=11):
    w = text_width(label, size) * 1.08 + 18
    return (w, f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{size + 11}" rx="{(size + 11) / 2}" '
               f'fill="rgba(139,92,246,0.12)" stroke="rgba(139,92,246,0.35)"/>'
               f'<text x="{x + w / 2:.1f}" y="{y + size + 4.5:.1f}" text-anchor="middle" '
               f'class="m" font-size="{size}" fill="{PURPLE_L}">{escape(label)}</text>')


def chips_row(x, y, labels, max_w, size=11, gap=6):
    out, cx, cy = "", x, y
    for lb in labels:
        w = text_width(lb, size) * 1.08 + 18
        if cx + w > x + max_w and cx > x:
            cx, cy = x, cy + size + 17
        _, el = chip(cx, cy, lb, size)
        out += el
        cx += w + gap
    return out, cy + size + 11


def write(name, content):
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(content, encoding="utf-8")
    print(f"  profile/{name}  ({len(content) // 1024} KB)")


# ───────────────────────── peças estáticas ─────────────────────────

def header():
    h = 330
    css = font_css((400, 600, 800)) + """
    @keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
    @keyframes spin{to{transform:rotate(360deg)}}
    @keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
    .f1{animation:float 5s ease-in-out infinite}
    .f2{animation:float 6s ease-in-out infinite .8s}
    .f3{animation:float 5.5s ease-in-out infinite 1.6s}
    .ring{transform-origin:735px 165px;animation:spin 14s linear infinite}
    .dot{animation:pulse 2s ease-in-out infinite}
    """
    grid = "".join(f'<line x1="{x}" y1="0" x2="{x}" y2="{h}"/>' for x in range(0, W + 1, 40))
    grid += "".join(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}"/>' for y in range(0, h + 1, 40))

    def tag(cls, x, y, label, cor):
        w = text_width(label, 12, True) + 36
        return (f'<g class="{cls}"><rect x="{x}" y="{y}" width="{w:.0f}" height="30" rx="15" '
                f'fill="rgba(15,23,42,.92)" stroke="{cor}" stroke-opacity=".55"/>'
                f'<circle cx="{x + 15}" cy="{y + 15}" r="4" fill="{cor}"/>'
                f'<text x="{x + 26}" y="{y + 19.5}" class="s" font-size="12" font-weight="600" '
                f'fill="{TEXT}">{escape(label)}</text></g>')

    body = f"""
    <clipPath id="c"><rect width="{W}" height="{h}" rx="18"/></clipPath>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="55"/></filter>
    <g clip-path="url(#c)">
      <rect width="{W}" height="{h}" fill="{BG}"/>
      <g stroke="#1e293b" stroke-opacity=".45" stroke-width="1">{grid}</g>
      <circle cx="780" cy="40" r="150" fill="{PURPLE}" opacity=".35" filter="url(#blur)"/>
      <circle cx="90" cy="320" r="140" fill="{BLUE}" opacity=".22" filter="url(#blur)"/>
      <circle cx="470" cy="210" r="110" fill="{PINK}" opacity=".16" filter="url(#blur)"/>
    </g>
    <rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="18" fill="none" stroke="{BORDER}"/>

    <rect x="48" y="52" width="288" height="28" rx="14" fill="rgba(139,92,246,.12)" stroke="rgba(139,92,246,.4)"/>
    <circle class="dot" cx="64" cy="66" r="4" fill="{PURPLE_L}"/>
    <text x="76" y="70.5" class="s" font-size="11" font-weight="600" letter-spacing="1.3" fill="{PURPLE_L}">DISPONÍVEL PARA OPORTUNIDADES</text>

    <text x="46" y="148" class="s" font-size="64" font-weight="800" letter-spacing="-2" fill="{TEXT}">Mirela</text>
    <text x="46" y="214" class="s" font-size="64" font-weight="800" letter-spacing="-2" fill="url(#g)">Berto</text>
    <text x="48" y="250" class="m" font-size="14" fill="{TEXT3}">// Ciência da Computação · Dados &amp; BI</text>
    <text x="48" y="282" class="s" font-size="15" fill="{TEXT2}">Estagiária em Análise de Dados no SENAI · SQL, Power BI e Databricks</text>

    <circle cx="735" cy="165" r="92" fill="{PURPLE}" opacity=".18" filter="url(#blur)"/>
    <circle class="ring" cx="735" cy="165" r="86" fill="none" stroke="url(#g)" stroke-width="2" stroke-dasharray="6 10"/>
    <circle cx="735" cy="165" r="72" fill="{BG3}" stroke="{BORDER}" stroke-width="2"/>
    <text x="735" y="183" text-anchor="middle" class="s" font-size="52" font-weight="800" letter-spacing="-2" fill="url(#g)">MB</text>

    {tag("f1", 560, 62, "Power BI", PURPLE)}
    {tag("f2", 784, 150, "Databricks", BLUE)}
    {tag("f3", 588, 252, "SENAI · Dados", PINK)}
    """
    write("header.svg", svg(W, h, body, css,
                            "Mirela Berto, Ciência da Computação, Dados e BI, estagiária em Análise de Dados no SENAI"))


def title(num, label, slug, titulo_branco, titulo_grad):
    h = 92
    css = font_css((600, 800))
    body = f"""
    <text x="2" y="24" class="m" font-size="13" fill="{PURPLE_L}" letter-spacing="2">{num} // {escape(label.upper())}</text>
    <text x="0" y="64" class="s" font-size="28" font-weight="800" letter-spacing="-.6" fill="{TEXT}">{escape(titulo_branco)}
      <tspan fill="url(#g)">{escape(titulo_grad)}</tspan></text>
    <rect x="0" y="80" width="{W}" height="1" fill="url(#gh)" opacity=".25"/>
    <rect x="0" y="79" width="80" height="3" rx="1.5" fill="url(#gh)"/>
    """
    write(f"title-{slug}.svg", svg(W, h, body, css, f"{num} {label}"))


def about():
    texto = ("Sou estudante de Ciência da Computação na UDF e estagiária em Análise de Dados "
             "Educacionais no SENAI. Antes, passei quase dois anos no CNJ, no suporte ao usuário, "
             "criando dashboards em Power BI e Qlik e apoiando processos de ETL. Gosto de transformar "
             "dados brutos em painéis que ajudam pessoas a decidir, e também construo sistemas web "
             "com React, PHP e Java.")
    linhas = wrap(texto, 15.5, W - 80)
    top, lh = 46, 26
    text = "".join(f'<text x="40" y="{top + i * lh}" class="s" font-size="15.5" fill="{TEXT2}">{escape(l)}</text>'
                   for i, l in enumerate(linhas))
    sy = top + len(linhas) * lh + 10
    stats = [("2+", "Anos de estágio"), ("5", "Projetos publicados"), ("15+", "Tecnologias"), ("SENAI", "Experiência atual")]
    sw = (W - 80 - 3 * 14) / 4
    st = ""
    for i, (n, l) in enumerate(stats):
        x = 40 + i * (sw + 14)
        st += (f'<rect x="{x:.1f}" y="{sy}" width="{sw:.1f}" height="86" rx="14" fill="{BG3}" stroke="{BORDER}"/>'
               f'<text x="{x + sw / 2:.1f}" y="{sy + 46}" text-anchor="middle" class="s" font-size="30" '
               f'font-weight="800" letter-spacing="-1" fill="url(#g)">{n}</text>'
               f'<text x="{x + sw / 2:.1f}" y="{sy + 70}" text-anchor="middle" class="s" font-size="12" '
               f'fill="{TEXT3}">{l}</text>')
    h = sy + 86 + 32
    body = (f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="18" fill="{BG2}" stroke="{BORDER}"/>'
            + text + st)
    write("about.svg", svg(W, h, body, font_css((400, 800), mono=False), texto))


def experience():
    itens = [
        ("Estagiária em Análise de Dados Educacionais", "SENAI — Serviço Nacional de Aprendizagem Industrial",
         "Jun 2026 — Atual",
         ["Análise de bases educacionais com SQL no Databricks",
          "Dashboards no Power BI e extração de dados para a equipe",
          "Python para apoiar as rotinas de análise"],
         ["SQL", "Databricks", "Power BI", "Python"]),
        ("Estagiária em Suporte ao Usuário", "CNJ — Conselho Nacional de Justiça", "Set 2024 — Mai 2026",
         ["Atendimento e gestão de chamados N3 e apoio em testes de sistemas",
          "Dashboards em Power BI para acompanhar chamados (dados do GLPI em MySQL)",
          "ETL e manutenção de painéis em Qlik Sense"],
         ["Power BI", "Qlik Sense", "MySQL", "ETL"]),
    ]
    css = font_css((400, 600, 800))
    y, body = 0, ""
    for i, (cargo, org, quando, tarefas, tags) in enumerate(itens):
        bh = 64 + len(tarefas) * 24 + 42
        x0 = 70
        body += (f'<rect x="{x0}" y="{y}" width="{W - x0 - 1}" height="{bh}" rx="16" fill="{BG2}" stroke="{BORDER}"/>'
                 f'<circle cx="24" cy="{y + 30}" r="18" fill="url(#gh)"/>'
                 f'<circle cx="24" cy="{y + 30}" r="7" fill="{BG}"/>')
        if i < len(itens) - 1:
            body += f'<rect x="23" y="{y + 50}" width="2" height="{bh - 20}" fill="url(#gh)" opacity=".5"/>'
        dw = text_width(quando, 11.5) + 24
        body += (f'<text x="{x0 + 24}" y="{y + 34}" class="s" font-size="17" font-weight="800" fill="{TEXT}">{escape(cargo)}</text>'
                 f'<text x="{x0 + 24}" y="{y + 56}" class="s" font-size="13" font-weight="600" fill="{PURPLE_L}">{escape(org)}</text>'
                 f'<rect x="{W - 24 - dw:.1f}" y="{y + 18}" width="{dw:.1f}" height="24" rx="12" fill="{BG3}" stroke="{BORDER}"/>'
                 f'<text x="{W - 24 - dw / 2:.1f}" y="{y + 34}" text-anchor="middle" class="s" font-size="11.5" fill="{TEXT2}">{escape(quando)}</text>')
        for j, t in enumerate(tarefas):
            ty = y + 84 + j * 24
            body += (f'<path d="M{x0 + 26} {ty - 9} l6 4 -6 4z" fill="{PURPLE_L}"/>'
                     f'<text x="{x0 + 40}" y="{ty}" class="s" font-size="13.5" fill="{TEXT2}">{escape(t)}</text>')
        cr, _ = chips_row(x0 + 24, y + 64 + len(tarefas) * 24 + 8, tags, W - x0 - 60)
        body += cr
        y += bh + 18
    h = y - 18 + 2
    write("experience.svg", svg(W, h, body, css, "Experiência: SENAI e CNJ"))


def project_card(slug, titulo, desc, stack, img, selo, cor_selo):
    h = 318
    ih = 150
    css = font_css((400, 600, 800))
    todas = wrap(desc, 13, CW - 44)
    linhas = todas[:3]
    if len(todas) > 3:
        linhas[-1] = linhas[-1].rstrip(".,;") + "…"
    desc_svg = "".join(f'<text x="22" y="{ih + 62 + i * 20}" class="s" font-size="13" fill="{TEXT2}">{escape(l)}</text>'
                       for i, l in enumerate(linhas))
    chips, _ = chips_row(22, h - 46, stack, CW - 44, size=10.5, gap=5)
    sw = text_width(selo, 10.5, True) + 22
    body = f"""
    <clipPath id="c"><rect x="0" y="0" width="{CW}" height="{h}" rx="16"/></clipPath>
    <linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">
      <stop offset=".45" stop-color="{BG2}" stop-opacity="0"/><stop offset="1" stop-color="{BG2}" stop-opacity=".95"/>
    </linearGradient>
    <g clip-path="url(#c)">
      <rect width="{CW}" height="{h}" fill="{BG2}"/>
      <image href="data:image/jpeg;base64,{b64(IMG / img)}" x="0" y="0" width="{CW}" height="{ih + 22}" preserveAspectRatio="xMinYMin slice"/>
      <rect x="0" y="0" width="{CW}" height="{ih + 22}" fill="url(#fade)"/>
    </g>
    <rect x=".5" y=".5" width="{CW - 1}" height="{h - 1}" rx="16" fill="none" stroke="{BORDER}"/>
    <rect x="14" y="14" width="{sw:.1f}" height="22" rx="4" fill="{cor_selo}"/>
    <text x="{14 + sw / 2:.1f}" y="29" text-anchor="middle" class="s" font-size="10.5" font-weight="800" letter-spacing=".8" fill="#fff">{escape(selo)}</text>
    <text x="22" y="{ih + 38}" class="s" font-size="17" font-weight="800" letter-spacing="-.2" fill="{TEXT}">{escape(titulo)}</text>
    {desc_svg}
    {chips}
    """
    write(f"project-{slug}.svg", svg(CW, h, body, css, f"{titulo}: {desc}"))


PROJETOS = [
    ("wls", "WLS Acessórios — Loja Virtual",
     "Loja de semijoias desenvolvida para uma cliente: catálogo, carrinho com cupom e frete por CEP, "
     "Pix ou cartão via Mercado Pago e painel administrativo.",
     ["React", "TypeScript", "Tailwind", "Supabase"], "wls.jpg", "CLIENTE · VER LOJA", PINK),
    ("glpi", "Dashboard de Chamados — GLPI",
     "Painel em Power BI com tarefas criadas, feitas e pendentes, evolução mensal, meta e volume por sistema.",
     ["Power BI", "DAX", "MySQL", "SQL"], "glpi.jpg", "DEMO INTERATIVA", PURPLE),
    ("qlik", "ETL e Integração de Dados — Qlik",
     "Consolidação de dados de múltiplos sistemas do Judiciário em painéis com seleções associativas.",
     ["Qlik Sense", "ETL", "SQL"], "qlik.jpg", "DEMO INTERATIVA", PURPLE),
    ("java", "Cadastro de Cursos — Java MVC",
     "Sistema desktop com CRUD completo em 3 camadas (DTO, DAL e UI), interface Swing e MySQL via JDBC.",
     ["Java", "Swing", "MySQL", "JDBC"], "java.jpg", "CÓDIGO", "#0284c7"),
    ("php", "Cadastro de Perfumes — PHP",
     "Sistema web com CRUD, pesquisa e relatório em PDF (FPDF), interface com Materialize e MySQL.",
     ["PHP", "MySQL", "Materialize", "FPDF"], "php.jpg", "CÓDIGO", "#0284c7"),
    ("portfolio", "Portfólio — mb.dev",
     "Meu site pessoal: HTML, CSS e JavaScript puros, carrossel de projetos e demos de BI com dados fictícios.",
     ["HTML", "CSS", "JavaScript", "Chart.js"], "portfolio.jpg", "SITE", "#0284c7"),
]


def stack():
    grupos = [
        ("Dados & BI", ["SQL", "MySQL", "PostgreSQL", "Databricks", "Power BI", "DAX", "Qlik Sense", "ETL", "Excel"]),
        ("Desenvolvimento", ["Python", "Java", "PHP", "JavaScript", "TypeScript", "React", "Tailwind CSS", "HTML", "CSS"]),
        ("Ferramentas", ["Git", "GitHub", "Supabase", "MySQL Workbench", "GLPI", "VS Code"]),
    ]
    css = font_css((400, 800))
    col_w = (W - 2 * 16) / 3
    alturas, blocos = [], []
    for i, (nome, itens) in enumerate(grupos):
        x = i * (col_w + 16)
        cr, fim = chips_row(x + 20, 64, itens, col_w - 40, size=12, gap=7)
        alturas.append(fim + 22)
        blocos.append((x, nome, cr))
    h = max(alturas)
    body = ""
    for x, nome, cr in blocos:
        body += (f'<rect x="{x + .5:.1f}" y=".5" width="{col_w - 1:.1f}" height="{h - 1}" rx="16" fill="{BG2}" stroke="{BORDER}"/>'
                 f'<rect x="{x + 20:.1f}" y="26" width="4" height="18" rx="2" fill="url(#gh)"/>'
                 f'<text x="{x + 32:.1f}" y="41" class="s" font-size="15" font-weight="800" fill="{TEXT}">{escape(nome)}</text>'
                 + cr)
    write("stack.svg", svg(W, h, body, css, "; ".join(f"{n}: {', '.join(i)}" for n, i in grupos)))


def footer():
    h = 200
    css = font_css((400, 800))
    body = f"""
    <clipPath id="c"><rect width="{W}" height="{h}" rx="18"/></clipPath>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="50"/></filter>
    <g clip-path="url(#c)">
      <rect width="{W}" height="{h}" fill="{BG2}"/>
      <circle cx="140" cy="200" r="130" fill="{PURPLE}" opacity=".28" filter="url(#blur)"/>
      <circle cx="780" cy="0" r="130" fill="{BLUE}" opacity=".2" filter="url(#blur)"/>
    </g>
    <rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="18" fill="none" stroke="{BORDER}"/>
    <text x="{W / 2}" y="86" text-anchor="middle" class="s" font-size="38" font-weight="800" letter-spacing="-1" fill="{TEXT}">Vamos <tspan fill="url(#g)">conversar?</tspan></text>
    <text x="{W / 2}" y="122" text-anchor="middle" class="s" font-size="15" fill="{TEXT2}">Aberta a oportunidades em dados, BI e desenvolvimento.</text>
    <text x="{W / 2}" y="156" text-anchor="middle" class="m" font-size="13" fill="{PURPLE_L}">{SITE}</text>
    """
    write("footer.svg", svg(W, h, body, css, "Vamos conversar? Aberta a oportunidades em dados, BI e desenvolvimento."))



# ───────────────────────── terminal com SQL ─────────────────────────

def terminal():
    """Card estilo terminal que "digita" os comandos sozinho (animação SMIL, roda dentro de <img>)."""
    K, S, N, C, P = PURPLE_L, "#7dd3fc", "#f9a8d4", TEXT3, "#4ade80"
    # cada linha: (tipo, [(texto, cor), ...]) — "cmd" é digitado, "out" aparece de uma vez
    linhas = [
        ("cmd", [("mirela@dados", P), (":~$ ", TEXT2), ("whoami", TEXT)]),
        ("out", [("Mirela Berto · Ciência da Computação · Dados & BI", TEXT2)]),
        ("cmd", [("mirela@dados", P), (":~$ ", TEXT2), ("psql portfolio", TEXT)]),
        ("cmd", [("portfolio=# ", BLUE), ("SELECT ", K), ("area, ferramentas ", TEXT), ("FROM ", K), ("skills;", TEXT)]),
        ("out", [("  area  | ferramentas", TEXT)]),
        ("out", [(" -------+----------------------------------", C)]),
        ("out", [("  dados | ", TEXT2), ("SQL, Databricks, Python, ETL", S)]),
        ("out", [("  bi    | ", TEXT2), ("Power BI, DAX, Qlik Sense, Excel", S)]),
        ("out", [("  web   | ", TEXT2), ("React, TypeScript, PHP, Java", S)]),
        ("out", [("(3 linhas)", C)]),
        ("cmd", [("portfolio=# ", BLUE), ("SELECT ", K), ("empresa, periodo ", TEXT), ("FROM ", K),
                 ("experiencia ", TEXT), ("ORDER BY ", K), ("inicio ", TEXT), ("DESC", K), (";", TEXT)]),
        ("out", [("  empresa | periodo", TEXT)]),
        ("out", [(" ---------+----------------------", C)]),
        ("out", [("  SENAI   | ", TEXT2), ("'jun/2026 — atual'", N)]),
        ("out", [("  CNJ     | ", TEXT2), ("'set/2024 — mai/2026'", N)]),
        ("out", [("(2 linhas)", C)]),
        ("cmd", [("portfolio=# ", BLUE), ("SELECT ", K), ("status ", TEXT), ("FROM ", K), ("mirela;", TEXT)]),
        ("out", [("  ", TEXT), ("'aberta a oportunidades em dados e BI ✨'", N)]),
    ]
    fs, lh, cw = 13, 20.5, 13 * 0.6          # JetBrains Mono: cada caractere tem 0,6 em
    x0, y0 = 26, 74
    h = int(y0 + len(linhas) * lh + 34)
    css = font_css((400, 800)) + ".m{white-space:pre}"
    t, corpo, clips = 0.4, "", ""
    for i, (tipo, partes) in enumerate(linhas):
        y = y0 + i * lh
        texto = "".join(f'<tspan fill="{cor}">{escape(s)}</tspan>' for s, cor in partes)
        n = sum(len(s) for s, _ in partes)
        if tipo == "cmd":
            prompt = len(partes[0][0]) + (len(partes[1][0]) if partes[0][1] == P else 0)
            dur = max(0.3, (n - prompt) * 0.045)
            vals = ";".join(f"{(prompt + k) * cw + 4:.1f}" for k in range(n - prompt + 1))
            clips += (f'<clipPath id="l{i}"><rect x="{x0 - 2}" y="{y - fs - 2}" height="{lh}" width="0">'
                      f'<set attributeName="width" to="{prompt * cw + 4:.1f}" begin="{t:.2f}s" fill="freeze"/>'
                      f'<animate attributeName="width" values="{vals}" calcMode="discrete" begin="{t + .35:.2f}s" '
                      f'dur="{dur:.2f}s" fill="freeze"/></rect></clipPath>')
            corpo += f'<text x="{x0}" y="{y}" class="m" font-size="{fs}" clip-path="url(#l{i})">{texto}</text>'
            t += .35 + dur + .25
        else:
            corpo += (f'<text x="{x0}" y="{y}" class="m" font-size="{fs}" opacity="0">{texto}'
                      f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></text>')
            t += .09
    cy = y0 + len(linhas) * lh
    corpo += (f'<text x="{x0}" y="{cy}" class="m" font-size="{fs}" opacity="0"><tspan fill="{BLUE}">portfolio=# </tspan>'
              f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></text>'
              f'<rect x="{x0 + 12 * cw:.1f}" y="{cy - fs + 1}" width="{cw:.1f}" height="{fs + 3}" fill="{PURPLE_L}" opacity="0">'
              f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1s" begin="{t:.2f}s" repeatCount="indefinite"/></rect>')
    body = f"""
    <defs>{clips}</defs>
    <rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="14" fill="#060b18" stroke="{BORDER}"/>
    <path d="M14 .5 H{W - 14} a13.5 13.5 0 0 1 13.5 13.5 V40 H.5 V14 A13.5 13.5 0 0 1 14 .5z" fill="{BG3}"/>
    <rect x=".5" y="40" width="{W - 1}" height="1" fill="{BORDER}"/>
    <circle cx="24" cy="20.5" r="6" fill="#f87171"/><circle cx="44" cy="20.5" r="6" fill="#fbbf24"/><circle cx="64" cy="20.5" r="6" fill="#4ade80"/>
    <text x="{W / 2}" y="25" text-anchor="middle" class="m" font-size="12" fill="{TEXT3}">mirela@dados — psql portfolio</text>
    {corpo}
    """
    write("terminal.svg", svg(W, h, body, css,
                              "Terminal: SELECT area, ferramentas FROM skills — dados: SQL, Databricks, Python, ETL; "
                              "BI: Power BI, DAX, Qlik Sense, Excel; web: React, TypeScript, PHP, Java. "
                              "Experiência: SENAI desde jun/2026, CNJ de set/2024 a mai/2026."))

def build_static():
    print("Cards estáticos:")
    header()
    title("01", "Sobre mim", "sobre", "Tecnologia como linguagem,", "dados como ferramenta")
    title("02", "Experiência", "experiencia", "Onde aprendi", "e construí")
    title("03", "Projetos", "projetos", "Projetos que", "falam por si")
    title("04", "Stack", "stack", "Ferramentas com que", "crio e analiso")
    title("05", "Atividade", "atividade", "Atividade no", "GitHub")
    title("06", "Contato", "contato", "Bora", "trocar uma ideia")
    about()
    terminal()
    experience()
    for p in PROJETOS:
        project_card(*p)
    stack()
    footer()


# ───────────────────────── atividade (GitHub) ─────────────────────────

QUERY = """
query($login: String!, $privacy: RepositoryPrivacy, $aff: [RepositoryAffiliation]) {
  user(login: $login) {
    repositories(ownerAffiliations: $aff, isFork: false, first: 100, privacy: $privacy) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def incluir_privados():
    """Com um token pessoal (METRICS_TOKEN) os repositórios privados entram na conta."""
    return bool(os.environ.get("METRICS_TOKEN"))


def variaveis():
    if incluir_privados():
        return {"login": USER, "privacy": None,
                "aff": ["OWNER", "COLLABORATOR", "ORGANIZATION_MEMBER"]}
    return {"login": USER, "privacy": "PUBLIC", "aff": ["OWNER"]}


def fetch_metrics():
    fixture = os.environ.get("METRICS_FIXTURE")
    if fixture:
        return json.loads(Path(fixture).read_text(encoding="utf-8"))
    token = os.environ.get("METRICS_TOKEN") or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("Defina GITHUB_TOKEN para consultar o GitHub.")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variaveis()}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-readme-builder"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]["user"]


def stats_svg(u):
    h = 240
    cc = u["contributionsCollection"]
    repos = u["repositories"]
    estrelas = sum(n["stargazerCount"] for n in repos["nodes"])
    itens = [
        ("Contribuições no último ano", cc["contributionCalendar"]["totalContributions"]),
        ("Commits no último ano", cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
        ("Repositórios (públicos e privados)" if incluir_privados() else "Repositórios públicos", repos["totalCount"]),
        ("Pull requests", cc["totalPullRequestContributions"]),
        ("Estrelas recebidas", estrelas),
    ]
    css = font_css((400, 600, 800), mono=False)
    body = (f'<rect x=".5" y=".5" width="{CW - 1}" height="{h - 1}" rx="16" fill="{BG2}" stroke="{BORDER}"/>'
            f'<rect x="24" y="24" width="4" height="18" rx="2" fill="url(#gh)"/>'
            f'<text x="36" y="39" class="s" font-size="15" font-weight="800" fill="{TEXT}">Números</text>')
    for i, (lb, v) in enumerate(itens):
        y = 82 + i * 33
        body += (f'<circle cx="30" cy="{y - 5}" r="4" fill="url(#gh)"/>'
                 f'<text x="44" y="{y}" class="s" font-size="13.5" fill="{TEXT2}">{lb}</text>'
                 f'<text x="{CW - 24}" y="{y}" text-anchor="end" class="s" font-size="16" font-weight="800" fill="{TEXT}">{v}</text>')
    write("stats.svg", svg(CW, h, body, css, "; ".join(f"{a}: {b}" for a, b in itens)))


def langs_svg(u):
    h = 240
    total = {}
    for n in u["repositories"]["nodes"]:
        for e in n["languages"]["edges"]:
            total[e["node"]["name"]] = total.get(e["node"]["name"], 0) + e["size"]
    ordem = sorted(total.items(), key=lambda kv: -kv[1])[:6]
    soma = sum(v for _, v in ordem) or 1
    paleta = [PURPLE, BLUE, PINK, "#22c55e", "#f59e0b", TEXT3]
    css = font_css((400, 600, 800), mono=False)
    body = (f'<rect x=".5" y=".5" width="{CW - 1}" height="{h - 1}" rx="16" fill="{BG2}" stroke="{BORDER}"/>'
            f'<rect x="24" y="24" width="4" height="18" rx="2" fill="url(#gh)"/>'
            f'<text x="36" y="39" class="s" font-size="15" font-weight="800" fill="{TEXT}">Linguagens mais usadas</text>')
    if not ordem:
        body += f'<text x="24" y="90" class="s" font-size="13" fill="{TEXT3}">Ainda sem dados de linguagens.</text>'
    else:
        x, bw = 24, CW - 48
        body += f'<clipPath id="bar"><rect x="24" y="64" width="{bw}" height="10" rx="5"/></clipPath><g clip-path="url(#bar)">'
        for i, (nome, v) in enumerate(ordem):
            w = bw * v / soma
            body += f'<rect x="{x:.1f}" y="64" width="{w + .5:.1f}" height="10" fill="{paleta[i]}"/>'
            x += w
        body += "</g>"
        for i, (nome, v) in enumerate(ordem):
            col, lin = i % 2, i // 2
            lx, ly = 24 + col * (bw / 2 + 8), 116 + lin * 38
            body += (f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{paleta[i]}"/>'
                     f'<text x="{lx + 18}" y="{ly}" class="s" font-size="13.5" font-weight="600" fill="{TEXT}">{escape(nome)}</text>'
                     f'<text x="{lx + bw / 2 - 16}" y="{ly}" text-anchor="end" class="s" font-size="13" fill="{TEXT3}">{v / soma * 100:.1f}%</text>')
    write("langs.svg", svg(CW, h, body, css, "Linguagens: " + ", ".join(f"{n} {v / soma * 100:.0f}%" for n, v in ordem)))


def calendar_svg(u):
    semanas = u["contributionsCollection"]["contributionCalendar"]["weeks"][-53:]
    total = u["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    cell, gap = 12, 3.5
    x0, y0 = 50, 70
    niveis = [BG3, "#3b2a6b", "#5b3fb0", PURPLE, BLUE]
    maxv = max([d["contributionCount"] for s in semanas for d in s["contributionDays"]] + [1])

    def nivel(v):
        return 0 if v == 0 else min(4, 1 + int(3 * v / maxv))

    css = font_css((400, 800), mono=False)
    body, mes_ant = "", None
    nomes = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    for i, s in enumerate(semanas):
        x = x0 + i * (cell + gap)
        for d in s["contributionDays"]:
            dia = datetime.strptime(d["date"], "%Y-%m-%d").date()
            y = y0 + ((dia.weekday() + 1) % 7) * (cell + gap)
            body += (f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3" '
                     f'fill="{niveis[nivel(d["contributionCount"])]}"/>')
        primeiro = datetime.strptime(s["contributionDays"][0]["date"], "%Y-%m-%d").date()
        if primeiro.month != mes_ant and i < len(semanas) - 2:
            body += f'<text x="{x:.1f}" y="{y0 - 10}" class="s" font-size="11" fill="{TEXT3}">{nomes[primeiro.month - 1]}</text>'
            mes_ant = primeiro.month
    for idx, nome in [(1, "seg"), (3, "qua"), (5, "sex")]:
        body += f'<text x="{x0 - 10}" y="{y0 + idx * (cell + gap) + 10}" text-anchor="end" class="s" font-size="10" fill="{TEXT3}">{nome}</text>'
    h = y0 + 7 * (cell + gap) + 40
    lx = W - 140
    leg = f'<text x="{lx - 8}" y="{h - 20}" text-anchor="end" class="s" font-size="11" fill="{TEXT3}">menos</text>'
    for i, c in enumerate(niveis):
        leg += f'<rect x="{lx + i * 16}" y="{h - 30}" width="{cell}" height="{cell}" rx="3" fill="{c}"/>'
    leg += f'<text x="{lx + 5 * 16 + 4}" y="{h - 20}" class="s" font-size="11" fill="{TEXT3}">mais</text>'
    head = (f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="16" fill="{BG2}" stroke="{BORDER}"/>'
            f'<rect x="24" y="24" width="4" height="18" rx="2" fill="url(#gh)"/>'
            f'<text x="36" y="39" class="s" font-size="15" font-weight="800" fill="{TEXT}">{total} contribuições no último ano</text>'
            f'<text x="24" y="{h - 20}" class="s" font-size="11" fill="{TEXT3}">Atualizado em {date.today().strftime("%d/%m/%Y")}</text>')
    write("calendar.svg", svg(W, h, head + body + leg, css, f"Calendário de contribuições: {total} no último ano"))



def dias_do_calendario(u):
    dias = []
    for s in u["contributionsCollection"]["contributionCalendar"]["weeks"][-53:]:
        for d in s["contributionDays"]:
            dias.append((datetime.strptime(d["date"], "%Y-%m-%d").date(), d["contributionCount"]))
    return dias


def sequencias(dias):
    maior = atual = corrente = 0
    for _, c in dias:
        corrente = corrente + 1 if c > 0 else 0
        maior = max(maior, corrente)
    ultimos = list(dias)
    if ultimos and ultimos[-1][1] == 0:   # hoje ainda sem contribuição não quebra a sequência
        ultimos = ultimos[:-1]
    for _, c in reversed(ultimos):
        if c == 0:
            break
        atual += 1
    return maior, atual


def contrib_json(u):
    dias = dias_do_calendario(u)
    maior, atual = sequencias(dias)
    dados = {"user": USER, "updated": date.today().isoformat(),
             "total": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
             "longestStreak": maior, "currentStreak": atual,
             "days": [[d.isoformat(), c] for d, c in dias]}
    OUT.mkdir(exist_ok=True)
    (OUT / "contrib.json").write_text(json.dumps(dados, separators=(",", ":")), encoding="utf-8")
    print("  profile/contrib.json")


def calendar3d_svg(u):
    """Calendário de contribuições em 3D isométrico, com as barras subindo em animação."""
    dias = dias_do_calendario(u)
    total = u["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    maior, atual = sequencias(dias)
    melhor = max(dias, key=lambda t: t[1]) if dias else (date.today(), 0)
    ativos = sum(1 for _, c in dias if c > 0)
    maxv = max([c for _, c in dias] + [1])

    h = 450
    ux, uy = 14.2, 1.3      # vetor de uma semana na tela
    vx, vy = 7.4, -5.2      # vetor de um dia (seg, ter...) na tela
    ox, oy = 52, 312        # origem (domingo da 1ª semana)
    alt_max = 100
    gap = 0.16

    def P(w, d, z=0.0):
        return (ox + w * ux + d * vx, oy + w * uy + d * vy - z)

    cores = [("#1a2040", "#12172e", "#151b36"),
             ("#4c3a8a", "#2e2357", "#3b2d6e"),
             ("#6d4fd6", "#43308a", "#5640ad"),
             ("#9b7bff", "#5b3fb0", "#7a5ce0"),
             ("#5fd0ff", "#1683b8", "#2aa3db")]
    rosa = ("#f472b6", "#9d1b5e", "#c42a78")

    def nivel(v):
        return 0 if v == 0 else min(4, 1 + int(3 * v / maxv))

    primeiro = dias[0][0] if dias else date.today()
    celulas = []
    for d, c in dias:
        idx = (d - primeiro).days + ((primeiro.weekday() + 1) % 7)
        celulas.append((idx // 7, idx % 7, d, c))
    # pintor: do fundo (dias de cima) para a frente, da esquerda para a direita
    celulas.sort(key=lambda t: (-t[1], t[0]))

    def poly(pts, fill):
        return '<polygon points="%s" fill="%s"/>' % (" ".join(f"{x:.1f},{y:.1f}" for x, y in pts), fill)

    barras = ""
    for w, dd, dia, c in celulas:
        a, b = w + gap, w + 1 - gap
        e, f = dd + gap, dd + 1 - gap
        z = 2.0 if c == 0 else 4 + (alt_max - 4) * (c / maxv) ** 0.8
        topo, frente, lado = rosa if (dia == melhor[0] and c > 0) else cores[nivel(c)]
        faces = (poly([P(a, e, z), P(b, e, z), P(b, f, z), P(a, f, z)], topo)
                 + poly([P(a, e, 0), P(b, e, 0), P(b, e, z), P(a, e, z)], frente)
                 + poly([P(b, e, 0), P(b, f, 0), P(b, f, z), P(b, e, z)], lado))
        if c > 0:
            barras += f'<g class="b" style="animation-delay:{w * 28}ms">{faces}</g>'
        else:
            barras += faces

    nomes = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    meses, mes_ant = "", None
    for w, dd, dia, c in sorted(celulas):
        if dd == 0 and dia.month != mes_ant and w < 52:
            x, y = P(w, 0)
            meses += f'<text x="{x:.1f}" y="{y + 20:.1f}" class="m" font-size="10.5" fill="{TEXT3}">{nomes[dia.month - 1]}</text>'
            mes_ant = dia.month

    cards = [(str(total), "contribuições"), (f"{maior} dia" + ("s" if maior != 1 else ""), "maior sequência"),
             (f"{atual} dia" + ("s" if atual != 1 else ""), "sequência atual"), (str(melhor[1]), "recorde em 1 dia"),
             (str(ativos), "dias ativos")]
    cw, cg = 150, 12
    info = ""
    for i, (n, l) in enumerate(cards):
        x = 24 + i * (cw + cg)
        info += (f'<rect x="{x}" y="22" width="{cw}" height="58" rx="12" fill="rgba(13,18,36,.85)" stroke="{BORDER}"/>'
                 f'<text x="{x + 16}" y="50" class="s" font-size="19" font-weight="800" fill="url(#g)">{n}</text>'
                 f'<text x="{x + 16}" y="68" class="s" font-size="11" fill="{TEXT3}">{l}</text>')

    css = font_css((400, 800)) + """
    .b{transform-box:fill-box;transform-origin:50% 100%;animation:sobe 1.1s cubic-bezier(.2,.8,.2,1) both}
    @keyframes sobe{from{transform:scaleY(.02)}to{transform:scaleY(1)}}
    """
    mx, my = P(53, 7)
    body = f"""
    <clipPath id="c"><rect width="{W}" height="{h}" rx="16"/></clipPath>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="50"/></filter>
    <g clip-path="url(#c)">
      <rect width="{W}" height="{h}" fill="{BG2}"/>
      <circle cx="720" cy="330" r="140" fill="{PURPLE}" opacity=".22" filter="url(#blur)"/>
      <circle cx="200" cy="120" r="110" fill="{BLUE}" opacity=".12" filter="url(#blur)"/>
    </g>
    <rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="16" fill="none" stroke="{BORDER}"/>
    {info}
    {poly([P(-.4, -.4), P(53.4, -.4), P(53.4, 7.4), P(-.4, 7.4)], "rgba(139,92,246,.06)")}
    {barras}
    {meses}
    <text x="24" y="{h - 18}" class="s" font-size="11" fill="{TEXT3}">Atualizado em {date.today().strftime("%d/%m/%Y")} · em rosa, o dia recorde</text>
    <rect x="{W - 196}" y="{h - 40}" width="172" height="26" rx="13" fill="rgba(139,92,246,.14)" stroke="rgba(139,92,246,.45)"/>
    <text x="{W - 110}" y="{h - 22.5}" text-anchor="middle" class="s" font-size="11.5" font-weight="800" fill="{PURPLE_L}">Explorar em 3D interativo →</text>
    """
    write("calendar3d.svg", svg(W, h, body, css,
                                f"Calendário 3D: {total} contribuições, maior sequência de {maior} dias"))



# ───────────────────────── mini dashboard de BI ─────────────────────────

def dashboard_svg(u):
    """Painel no estilo dos meus dashboards de BI, com a atividade do GitHub."""
    dias = dias_do_calendario(u)
    cc = u["contributionsCollection"]
    total = cc["contributionCalendar"]["totalContributions"]
    commits = cc["totalCommitContributions"] + cc["restrictedContributionsCount"]
    prs = cc["totalPullRequestContributions"]
    outros = max(0, total - commits - prs)
    repos = u["repositories"]["totalCount"]
    ativos = sum(1 for _, c in dias if c > 0)

    # por mês (últimos 12)
    por_mes = {}
    for d, c in dias:
        por_mes[(d.year, d.month)] = por_mes.get((d.year, d.month), 0) + c
    meses = sorted(por_mes)[-12:]
    serie = [por_mes[m] for m in meses]
    nomes = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

    # por dia da semana (seg..dom)
    semana = [0] * 7
    for d, c in dias:
        semana[d.weekday()] += c

    # linguagens
    tot_l = {}
    for n in u["repositories"]["nodes"]:
        for e in n["languages"]["edges"]:
            tot_l[e["node"]["name"]] = tot_l.get(e["node"]["name"], 0) + e["size"]
    langs = sorted(tot_l.items(), key=lambda kv: -kv[1])[:5]
    soma_l = sum(v for _, v in langs) or 1

    h = 600
    css = font_css((400, 600, 800)) + """
    .ln{stroke-dasharray:1400;stroke-dashoffset:1400;animation:traca 2.2s ease-out .3s forwards}
    @keyframes traca{to{stroke-dashoffset:0}}
    .ar{opacity:0;animation:aparece 1s ease-out 1.6s forwards}
    .pt{opacity:0;animation:aparece .4s ease-out forwards}
    @keyframes aparece{to{opacity:1}}
    .vb{transform-box:fill-box;transform-origin:50% 100%;animation:sobe 1s cubic-bezier(.2,.8,.2,1) both}
    @keyframes sobe{from{transform:scaleY(0)}}
    .hb{transform-box:fill-box;transform-origin:0 50%;animation:estica 1.1s cubic-bezier(.2,.8,.2,1) both}
    @keyframes estica{from{transform:scaleX(0)}}
    .dn{animation:gira 1.6s cubic-bezier(.2,.8,.2,1) both}
    @keyframes gira{from{stroke-dashoffset:100}}
    .kp{opacity:0;animation:aparece .6s ease-out forwards}
    """

    def painel(x, y, w, hh, titulo):
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{hh}" rx="12" fill="{BG3}" stroke="{BORDER}"/>'
                f'<text x="{x + 16}" y="{y + 26}" class="s" font-size="12.5" font-weight="800" fill="{TEXT}">{escape(titulo)}</text>')

    body = (f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="16" fill="{BG2}" stroke="{BORDER}"/>'
            # barra de título, como num relatório de BI
            f'<rect x="20" y="20" width="30" height="30" rx="8" fill="url(#g)"/>'
            f'<rect x="27" y="36" width="4" height="8" rx="1" fill="#fff"/><rect x="33" y="31" width="4" height="13" rx="1" fill="#fff"/>'
            f'<rect x="39" y="27" width="4" height="17" rx="1" fill="#fff"/>'
            f'<text x="62" y="33" class="s" font-size="16" font-weight="800" fill="{TEXT}">Painel de Atividade</text>'
            f'<text x="62" y="48" class="s" font-size="11" fill="{TEXT3}">GitHub · repositórios públicos e privados</text>')
    for i, (lb, cor) in enumerate([("Últimos 12 meses", PURPLE), (f"Atualizado {date.today().strftime('%d/%m/%Y')}", BLUE)]):
        cw_ = text_width(lb, 11) + 26
        x = W - 20 - cw_ - (0 if i else text_width("Atualizado 00/00/0000", 11) + 36)
        body += (f'<rect x="{x:.0f}" y="24" width="{cw_:.0f}" height="24" rx="12" fill="rgba(15,23,42,.9)" stroke="{cor}" stroke-opacity=".5"/>'
                 f'<text x="{x + cw_ / 2:.0f}" y="40" text-anchor="middle" class="s" font-size="11" fill="{TEXT2}">{escape(lb)}</text>')

    # KPIs
    kpis = [("Contribuições", total, PURPLE), ("Commits", commits, BLUE), ("Repositórios", repos, PINK), ("Dias ativos", ativos, "#22c55e")]
    kw = (W - 40 - 3 * 12) / 4
    for i, (lb, v, cor) in enumerate(kpis):
        x = 20 + i * (kw + 12)
        body += (f'<g class="kp" style="animation-delay:{i * 120}ms">'
                 f'<rect x="{x:.1f}" y="66" width="{kw:.1f}" height="82" rx="12" fill="{BG3}" stroke="{BORDER}"/>'
                 f'<rect x="{x:.1f}" y="66" width="{kw:.1f}" height="3" rx="1.5" fill="{cor}"/>'
                 f'<text x="{x + 16:.1f}" y="92" class="s" font-size="11.5" fill="{TEXT3}">{lb}</text>'
                 f'<text x="{x + 16:.1f}" y="130" class="s" font-size="30" font-weight="800" letter-spacing="-1" fill="{TEXT}">{v}</text></g>')

    # linha mensal
    px, py, pw, ph = 20, 162, 560, 236
    body += painel(px, py, pw, ph, "Contribuições por mês")
    gx0, gx1, gy0, gy1 = px + 40, px + pw - 20, py + 50, py + ph - 34
    mx = max(serie + [1])
    for k in range(4):
        yy = gy1 - (gy1 - gy0) * k / 3
        body += (f'<line x1="{gx0}" x2="{gx1}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{BORDER}" stroke-dasharray="3 4"/>'
                 f'<text x="{gx0 - 8}" y="{yy + 4:.1f}" text-anchor="end" class="s" font-size="10" fill="{TEXT3}">{round(mx * k / 3)}</text>')
    pts = []
    for i, v in enumerate(serie):
        xx = gx0 + (gx1 - gx0) * (i / max(1, len(serie) - 1))
        yy = gy1 - (gy1 - gy0) * v / mx
        pts.append((xx, yy))
        body += f'<text x="{xx:.1f}" y="{gy1 + 20}" text-anchor="middle" class="s" font-size="10" fill="{TEXT3}">{nomes[meses[i][1] - 1]}</text>'
    if pts:
        linha = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        body += (f'<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{PURPLE}" stop-opacity=".45"/>'
                 f'<stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></linearGradient>'
                 f'<polygon class="ar" points="{gx0},{gy1} {linha} {pts[-1][0]:.1f},{gy1}" fill="url(#area)"/>'
                 f'<polyline class="ln" points="{linha}" fill="none" stroke="url(#gh)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
        imax = max(range(len(serie)), key=lambda i: serie[i])
        for i, (x, y) in enumerate(pts):
            dl = 300 + 2000 * i / max(1, len(pts) - 1)
            r = 5 if i == imax else 3.2
            body += f'<circle class="pt" style="animation-delay:{dl:.0f}ms" cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{BG3}" stroke="{PINK if i == imax else BLUE}" stroke-width="2"/>'
        x, y = pts[imax]
        lb = f"pico: {serie[imax]}"
        tw = text_width(lb, 10.5, True) + 16
        tx = min(max(x - tw / 2, gx0), gx1 - tw)
        body += (f'<g class="pt" style="animation-delay:2.4s"><rect x="{tx:.1f}" y="{y - 32:.1f}" width="{tw:.1f}" height="20" rx="6" fill="{PINK}"/>'
                 f'<text x="{tx + tw / 2:.1f}" y="{y - 18:.1f}" text-anchor="middle" class="s" font-size="10.5" font-weight="800" fill="#fff">{lb}</text></g>')

    # rosca por tipo
    dx, dw = px + pw + 12, W - 20 - (px + pw + 12)
    body += painel(dx, py, dw, ph, "Tipo de contribuição")
    cxr, cyr, r = dx + 80, py + 132, 52
    circ = 2 * 3.14159 * r
    partes = [("Commits", commits, BLUE), ("Pull requests", prs, PINK), ("Outras", outros, PURPLE)]
    soma = sum(v for _, v, _ in partes) or 1
    import math
    ang = -math.pi / 2
    body += f'<circle cx="{cxr}" cy="{cyr}" r="{r}" fill="none" stroke="{BG2}" stroke-width="18"/>'
    for i, (lb, v, cor) in enumerate(partes):
        frac = v / soma
        if frac > 0:
            a2 = ang + 2 * math.pi * min(frac, .9999)
            x1, y1 = cxr + r * math.cos(ang), cyr + r * math.sin(ang)
            x2, y2 = cxr + r * math.cos(a2), cyr + r * math.sin(a2)
            body += (f'<path class="dn" style="animation-delay:{300 + i * 250}ms" pathLength="100" stroke-dasharray="100 100" '
                     f'd="M{x1:.2f} {y1:.2f} A{r} {r} 0 {1 if frac > .5 else 0} 1 {x2:.2f} {y2:.2f}" fill="none" stroke="{cor}" stroke-width="18"/>')
            ang += 2 * math.pi * frac
        ly = py + 92 + i * 30
        body += (f'<circle cx="{dx + 160}" cy="{ly - 4}" r="5" fill="{cor}"/>'
                 f'<text x="{dx + 172}" y="{ly}" class="s" font-size="12" fill="{TEXT2}">{lb}</text>'
                 f'<text x="{dx + 172}" y="{ly + 14}" class="s" font-size="11" font-weight="600" fill="{TEXT}">{v} · {v / soma * 100:.0f}%</text>')
    body += (f'<text x="{cxr}" y="{cyr + 2}" text-anchor="middle" class="s" font-size="22" font-weight="800" fill="{TEXT}">{total}</text>'
             f'<text x="{cxr}" y="{cyr + 18}" text-anchor="middle" class="s" font-size="10" fill="{TEXT3}">total</text>')

    # barras por dia da semana
    by, bh = py + ph + 12, h - (py + ph + 12) - 20
    bw_ = 420
    body += painel(20, by, bw_, bh, "Dia da semana")
    ms = max(semana + [1])
    nomes_s = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
    larg = (bw_ - 40) / 7
    base = by + bh - 28
    alt = bh - 74
    imax_s = max(range(7), key=lambda i: semana[i])
    for i, v in enumerate(semana):
        x = 20 + 20 + i * larg + larg * .18
        hh = max(2, alt * v / ms)
        body += (f'<rect class="vb" style="animation-delay:{200 + i * 90}ms" x="{x:.1f}" y="{base - hh:.1f}" width="{larg * .64:.1f}" height="{hh:.1f}" rx="5" '
                 f'fill="{"url(#g)" if i == imax_s and v else "url(#gh)"}" opacity="{1 if i == imax_s else .75}"/>'
                 f'<text x="{x + larg * .32:.1f}" y="{base - hh - 7:.1f}" text-anchor="middle" class="s" font-size="10.5" fill="{TEXT2}">{v}</text>'
                 f'<text x="{x + larg * .32:.1f}" y="{base + 17}" text-anchor="middle" class="s" font-size="10.5" fill="{TEXT3}">{nomes_s[i]}</text>')

    # linguagens
    lx = 20 + bw_ + 12
    lw = W - 20 - lx
    body += painel(lx, by, lw, bh, "Linguagens")
    paleta = [PURPLE, BLUE, PINK, "#22c55e", "#f59e0b"]
    for i, (nome, v) in enumerate(langs):
        yy = by + 52 + i * 26
        frac = v / soma_l
        tw = lw - 32 - 150
        body += (f'<text x="{lx + 16}" y="{yy + 4}" class="s" font-size="12" fill="{TEXT2}">{escape(nome)}</text>'
                 f'<rect x="{lx + 110}" y="{yy - 5}" width="{tw:.1f}" height="10" rx="5" fill="{BG2}"/>'
                 f'<rect class="hb" style="animation-delay:{300 + i * 120}ms" x="{lx + 110}" y="{yy - 5}" width="{max(4, tw * frac / (langs[0][1] / soma_l)):.1f}" height="10" rx="5" fill="{paleta[i]}"/>'
                 f'<text x="{lx + lw - 16}" y="{yy + 4}" text-anchor="end" class="s" font-size="11.5" font-weight="600" fill="{TEXT}">{frac * 100:.0f}%</text>')
    if not langs:
        body += f'<text x="{lx + 16}" y="{by + 60}" class="s" font-size="12" fill="{TEXT3}">Sem dados de linguagens.</text>'

    write("dashboard.svg", svg(W, h, body, css,
                               f"Painel de atividade: {total} contribuições, {commits} commits, {repos} repositórios, {ativos} dias ativos"))


def build_metrics():
    print("Atividade:")
    try:
        u = fetch_metrics()
    except Exception as e:  # mantém os SVGs anteriores se a API falhar
        print(f"  Não foi possível consultar o GitHub ({e}). Mantendo os SVGs atuais.")
        return
    stats_svg(u)
    langs_svg(u)
    calendar_svg(u)
    calendar3d_svg(u)
    dashboard_svg(u)
    contrib_json(u)
    versionar_readme()


def versionar_readme():
    """Muda o ?v= das imagens de atividade no README para o GitHub não mostrar a versão em cache."""
    import re
    readme = ROOT / "README.md"
    if not readme.exists():
        return
    v = datetime.now().strftime("%Y%m%d%H%M")
    texto = readme.read_text(encoding="utf-8")
    novo = re.sub(r'(profile/(?:stats|langs|calendar3d|calendar|dashboard)\.svg)(\?v=\d+)?', rf'\1?v={v}', texto)
    readme.write_text(novo, encoding="utf-8")


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "all"
    if modo in ("all", "static"):
        build_static()
    if modo in ("all", "metrics"):
        build_metrics()
