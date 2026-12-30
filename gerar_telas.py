#!/usr/bin/env python3
"""Robô das abas automáticas da Rádio GuarujaMix (canal Roku).

Gera 4 imagens JPG 1280x720 em public/:
  clima.jpg    - Open-Meteo (Guarujá)
  balsas.jpg   - AcquaVias (tempos de espera Ferry Boat)
  transito.jpg - Painel CCM da ARTESP (Anchieta/Imigrantes/Bertioga)
  praias.jpg   - Boletim semanal de balneabilidade da CETESB

Regra de ouro: se uma fonte falhar, a última imagem boa é mantida
(com a hora antiga impressa). Número nenhum é inventado.
Sem senhas, sem chaves, sem dados pessoais.
"""
import datetime
import html
import io
import json
import os
import re
import sys
import urllib.request
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
TZ = ZoneInfo("America/Sao_Paulo")
BASE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(BASE, "public")
UA = {"User-Agent": "RadioGuarujaMix-Roku/1.0 (canal comunitario; leitura a cada 30 min)"}

AZUL = (8, 55, 105)
AMARELO = (255, 180, 0)
BRANCO = (255, 255, 255)
AZUL_CLARO = (200, 230, 255)
VERDE = (30, 160, 60)
VERMELHO = (210, 40, 40)
LARANJA = (230, 120, 0)


def fonte(tamanho):
    for caminho in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def agora():
    return datetime.datetime.now(TZ)


def baixar(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def solzinho(dr, cx, cy, r=42):
    """Sol amarelo de óculos, símbolo da rádio."""
    for ang in range(0, 360, 30):
        import math
        x1 = cx + int((r + 6) * math.cos(math.radians(ang)))
        y1 = cy + int((r + 6) * math.sin(math.radians(ang)))
        x2 = cx + int((r + 22) * math.cos(math.radians(ang)))
        y2 = cy + int((r + 22) * math.sin(math.radians(ang)))
        dr.line([x1, y1, x2, y2], fill=AMARELO, width=7)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 205, 0), outline=(230, 150, 0), width=3)
    # óculos escuros
    dr.rounded_rectangle([cx - 34, cy - 16, cx - 4, cy + 8], radius=8, fill=(20, 20, 20))
    dr.rounded_rectangle([cx + 4, cy - 16, cx + 34, cy + 8], radius=8, fill=(20, 20, 20))
    dr.line([cx - 4, cy - 8, cx + 4, cy - 8], fill=(20, 20, 20), width=5)
    # sorriso
    dr.arc([cx - 18, cy + 2, cx + 18, cy + 30], start=15, end=165, fill=(120, 70, 0), width=4)


def nova_tela(titulo):
    im = Image.new("RGB", (W, H), AZUL)
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 110], fill=AMARELO)
    solzinho(dr, 70, 55, 34)
    dr.text((140, 22), titulo, font=fonte(54), fill=(0, 40, 80))
    return im, dr


def rodape(dr, texto_fonte):
    dr.text((40, 614), texto_fonte, font=fonte(26), fill=AZUL_CLARO)
    dr.text((40, 652), "Rádio GuarujaMix", font=fonte(40), fill=(255, 220, 0))
    solzinho(dr, 1218, 662, 26)


def salvar(im, nome):
    os.makedirs(PUBLIC, exist_ok=True)
    caminho = os.path.join(PUBLIC, nome)
    im.save(caminho, quality=92)
    print(f"OK {nome} {agora().strftime('%d/%m/%Y %H:%M')}")
    return caminho


def tela_sem_dados(nome, titulo, fonte_nome):
    """Só usada se nunca houve imagem boa. Não inventa número."""
    caminho = os.path.join(PUBLIC, nome)
    if os.path.exists(caminho):
        print(f"MANTIDA {nome} (fonte falhou, última imagem boa continua)")
        return False
    im, dr = nova_tela(titulo)
    dr.text((40, 220), "Informação indisponível agora.", font=fonte(48), fill=BRANCO)
    dr.text((40, 300), "Confira na fonte oficial antes de sair.", font=fonte(38), fill=AZUL_CLARO)
    rodape(dr, f"Fonte: {fonte_nome} • tentado em {agora().strftime('%d/%m/%Y às %Hh%M')}")
    salvar(im, nome)
    return False


# ---------------------------------------------------------------- clima
def gerar_clima():
    url = (
        "https://api.open-meteo.com/v1/forecast?latitude=-23.9928&longitude=-46.2558"
        "&current=temperature_2m,relative_humidity_2m,apparent_temperature,pressure_msl,"
        "wind_speed_10m,weather_code"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        "&timezone=America%2FSao_Paulo&forecast_days=7"
    )
    d = json.loads(baixar(url))
    c, daily = d["current"], d["daily"]
    im, dr = nova_tela("CLIMA DO GUARUJÁ")
    dr.text((40, 130),
            f"Agora {c['temperature_2m']:.0f}°C  •  sensação {c['apparent_temperature']:.0f}°C  •  umidade {c['relative_humidity_2m']:.0f}%",
            font=fonte(40), fill=BRANCO)
    dr.text((40, 188),
            f"Pressão {c['pressure_msl']:.0f} hPa  •  vento {c['wind_speed_10m']:.0f} km/h",
            font=fonte(36), fill=AZUL_CLARO)
    dias = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
    x = 35
    for i in range(7):
        dt = datetime.date.fromisoformat(daily["time"][i])
        chuva = daily["precipitation_probability_max"][i] or 0
        dr.rounded_rectangle([x, 258, x + 165, 508], radius=18, fill=BRANCO)
        dr.text((x + 12, 278), f"{dias[dt.weekday()]} {dt.day:02d}", font=fonte(30), fill=(0, 60, 110))
        dr.text((x + 12, 338),
                f"{daily['temperature_2m_min'][i]:.0f}–{daily['temperature_2m_max'][i]:.0f}°C",
                font=fonte(29), fill=(200, 80, 0))
        dr.text((x + 12, 398), f"chuva {chuva:.0f}%", font=fonte(24), fill=(0, 90, 160))
        dr.rectangle([x + 20, 468, x + 145, 488], fill=(180, 220, 255))
        dr.rectangle([x + 20, 468, x + 20 + int(125 * chuva / 100), 488], fill=(0, 120, 220))
        x += 175
    rodape(dr, f"Atualizado em {agora().strftime('%d/%m/%Y às %Hh%M')} • Weather data by Open-Meteo.com")
    salvar(im, "clima.jpg")
    return True


# ---------------------------------------------------------------- balsas
def texto_da_pagina(url):
    bruto = baixar(url).decode("utf-8", "ignore")
    bruto = re.sub(r"(?is)<(script|style).*?</\1>", " ", bruto)
    texto = re.sub(r"(?s)<[^>]+>", "\n", bruto)
    texto = html.unescape(texto)
    linhas = [re.sub(r"\s+", " ", l).strip() for l in texto.splitlines()]
    return [l for l in linhas if l]


def gerar_balsas():
    # Mesma fonte pública que alimenta o site oficial da AcquaVias (XML, sem login)
    import xml.etree.ElementTree as ET

    url = "https://api.acquavias.com.br/portal/commons-wsapi/priv/reservation/ferry-crossings"
    raiz = ET.fromstring(baixar(url))
    travessias = {}
    for item in raiz:
        d = {c.tag: (c.text or "").strip() for c in item}
        chave = f"{d.get('TravessiaPontoA','')}->{d.get('TravessiaPontoB','')}".upper()
        travessias[chave] = d

    def pegar(a, b):
        for chave, d in travessias.items():
            if a in chave and b in chave:
                return d
        return None

    vc = pegar("SANTOS", "VICENTE DE CARVALHO")   # A=Santos, B=Vicente de Carvalho
    bert = pegar("BERTIOGA", "GUARUJÁ")            # A=Bertioga, B=Guarujá
    if not vc and not bert:
        raise RuntimeError("travessias do Guarujá não encontradas na fonte da AcquaVias")

    def minutos(d, campo):
        try:
            return int(float(d[campo]))
        except Exception:
            return None

    def cor(m):
        return VERDE if m <= 20 else (LARANJA if m <= 40 else VERMELHO)

    im, dr = nova_tela("BALSAS FERRY BOAT")
    y = 145
    blocos = [
        ("Vicente de Carvalho ↔ Santos", vc, "Vicente de Carvalho", "Santos"),
        ("Guarujá ↔ Bertioga", bert, "Guarujá", "Bertioga"),
    ]
    for titulo, d, nome_b, nome_a in blocos:
        dr.rounded_rectangle([40, y, 1240, y + 185], radius=20, fill=BRANCO)
        dr.text((70, y + 18), titulo, font=fonte(42), fill=(0, 40, 80))
        if d:
            espera_b = minutos(d, "EsperaPontoB")  # saindo do Guarujá/Vicente
            espera_a = minutos(d, "EsperaPontoA")  # saindo de Santos/Bertioga
            if espera_b is not None:
                dr.text((70, y + 78), f"Espera de {espera_b} min", font=fonte(62), fill=cor(espera_b))
                dr.text((70, y + 148), f"saindo de {nome_b}", font=fonte(28), fill=(0, 90, 160))
            if espera_a is not None:
                dr.text((700, y + 92), f"{espera_a} min", font=fonte(48), fill=cor(espera_a))
                dr.text((700, y + 148), f"saindo de {nome_a}", font=fonte(28), fill=(0, 90, 160))
        else:
            dr.text((70, y + 92), "sem informação agora", font=fonte(44), fill=LARANJA)
        y += 210
    rodape(dr, f"Atualizado em {agora().strftime('%d/%m/%Y às %Hh%M')} • Fonte: AcquaVias • 0800 080 0038")
    salvar(im, "balsas.jpg")
    return True


# ---------------------------------------------------------------- trânsito
TRECHOS = [
    ("SP 150", "Anchieta", "NORTE", "Anchieta → Capital"),
    ("SP 150", "Anchieta", "SUL", "Anchieta → Litoral"),
    ("SP 160", "Imigrantes", "NORTE", "Imigrantes → Capital"),
    ("SP 160", "Imigrantes", "SUL", "Imigrantes → Litoral"),
    ("SP 055", "Cônego Domênico Rangoni", "LESTE", "Cônego Rangoni → Guarujá"),
    ("SP 055", "Dr. Manoel Hyppolito Do Rego", "LESTE", "Rio-Santos → Bertioga"),
]



def gerar_transito():
    """API pública ARTESP/CCM. Sem ocorrência != trânsito livre."""
    url=("https://ccm.artesp.sp.gov.br/rodovias/api/ocorrencias/"
         "?filtro_rodovia=sp-150,sp-160,sp-098,sp-055"
         "&include=congestionamentos,interdicoes,atualizacoes&limit=100")
    try:
        dados=json.loads(baixar(url))
    except Exception as e:
        # Tela honesta e datada: fonte falhou, nenhum número inventado.
        im,dr=nova_tela("TRÂNSITO ANCHIETA / IMIGRANTES")
        dr.text((40,200),"Fonte indisponível no momento.",font=fonte(52),fill=BRANCO)
        dr.text((40,290),"Confira antes de sair: ARTESP 0800 019 7878",font=fonte(40),fill=AZUL_CLARO)
        dr.text((40,370),"Anchieta • Imigrantes • Bertioga",font=fonte(40),fill=BRANCO)
        rodape(dr,f"Fonte: ARTESP/CCM • tentado em {agora().strftime('%d/%m/%Y às %Hh%M')}")
        salvar(im,"transito.jpg"); print(f"transito fonte falhou: {e}"); return True
    itens=dados.get("results",dados) if isinstance(dados,dict) else dados
    if not isinstance(itens,list): itens=[]
    # só ativas quando o campo existir (sem presumir filtro_finalizada)
    ativas=[]
    for it in itens:
        if not isinstance(it,dict): continue
        st=str(it.get("status") or it.get("situacao") or "").lower()
        if st and any(x in st for x in ("finaliz","encerr","conclu")): continue
        ativas.append(it)
    im,dr=nova_tela("TRÂNSITO ANCHIETA / IMIGRANTES")
    if not ativas:
        dr.text((40,190),"Sem ocorrência/interdição",font=fonte(54),fill=BRANCO)
        dr.text((40,265),"registrada na ARTESP agora.",font=fonte(54),fill=BRANCO)
        dr.text((40,370),"Isso não garante trânsito livre.",font=fonte(40),fill=(255,220,0))
        dr.text((40,440),"Confira antes de sair.",font=fonte(40),fill=AZUL_CLARO)
    else:
        y=138
        for it in ativas[:6]:
            rod=str(it.get("rodovia") or it.get("rodovia_nome") or "Rodovia")
            km=it.get("km_inicial") or it.get("km") or ""
            sentido=str(it.get("sentido") or "")
            causa=str(it.get("subclasse") or it.get("tipo") or it.get("descricao") or "ocorrência")
            dr.rounded_rectangle([40,y,1240,y+66],radius=14,fill=BRANCO)
            dr.text((65,y+12),f"{rod} {('km '+str(km)) if km else ''} {sentido}"[:38],font=fonte(32),fill=(0,40,80))
            dr.text((760,y+12),causa[:24],font=fonte(32),fill=LARANJA)
            y+=76
    rodape(dr,f"Fonte: ARTESP/CCM • lido em {agora().strftime('%d/%m/%Y às %Hh%M')} • confirme antes de sair")
    salvar(im,"transito.jpg"); return True


# ---------------------------------------------------------------- praias
def gerar_praias():
    from pypdf import PdfReader  # instalado pelo workflow (pip install pypdf)

    ano = agora().year
    pdf = None
    for a in (ano, ano - 1):
        url = f"https://sistemasinter.cetesb.sp.gov.br/praias/boletim-semanal-balneabilidade-praias-{a}.pdf"
        try:
            pdf = baixar(url, timeout=60)
            if pdf[:4] == b"%PDF":
                break
            pdf = None
        except Exception:
            pdf = None
    if not pdf:
        raise RuntimeError("boletim da CETESB não baixou")

    leitor = PdfReader(io.BytesIO(pdf))
    texto = "\n".join((p.extract_text() or "") for p in leitor.pages)

    # data do boletim (primeira data dd/mm/aaaa perto de "boletim" ou a mais recente)
    datas = re.findall(r"\b(\d{2}/\d{2}/\d{4})\b", texto)
    data_boletim = None
    if datas:
        parsed = []
        for d in datas:
            try:
                parsed.append(datetime.datetime.strptime(d, "%d/%m/%Y").date())
            except ValueError:
                pass
        recentes = [d for d in parsed if d <= agora().date()]
        if recentes:
            data_boletim = max(recentes).strftime("%d/%m/%Y")

    # 12 pontos oficiais do Guarujá no boletim (nomes exatos, para não
    # confundir com praias de mesmo nome em outras cidades)
    pontos = [
        "Iporanga", "Perequê", "Pernambuco",
        "Enseada - Estr. de Pernambuco", "Enseada - Av. Atlântica",
        "Enseada - Rua Chile", "Enseada - Av. Santa Maria",
        "Pitangueiras - Av. Puglisi", "Pitangueiras - R. Silvia Valadão",
        "Astúrias", "Tombo", "Guaiúba",
    ]
    texto_norm = re.sub(r"\s+", " ", texto)
    # leitura em ordem a partir de Iporanga: os 12 pontos do Guarujá vêm
    # em sequência no boletim; assim "Perequê" não casa com o de outra cidade
    praias = []
    pos = 0
    for nome in pontos:
        m = re.search(re.escape(nome) + r"\s+(IMPRÓPRIA|PRÓPRIA|SIST\. BOA)",
                      texto_norm[pos:])
        if m:
            praias.append((nome, m.group(1)))
            pos += m.end()
    if len(praias) < 10:
        raise RuntimeError(f"poucos pontos do Guarujá lidos no boletim ({len(praias)}/12)")

    im, dr = nova_tela("PRAIAS DO GUARUJÁ")
    boas = sum(1 for _, c in praias if c != "IMPRÓPRIA")
    dr.text((40, 126), f"{boas} de {len(praias)} pontos próprios para banho",
            font=fonte(42), fill=BRANCO)
    for idx, (nome, classe) in enumerate(praias):
        coluna, linha = divmod(idx, 6)
        x = 40 + coluna * 630
        y = 198 + linha * 64
        ok = classe != "IMPRÓPRIA"
        cor = VERDE if ok else VERMELHO
        rotulo = "PRÓPRIA" if classe == "PRÓPRIA" else ("BOA" if classe == "SIST. BOA" else "IMPRÓPRIA")
        curto = nome.replace("Enseada - ", "Enseada ").replace("Pitangueiras - ", "Pitangueiras ")
        dr.ellipse([x, y + 8, x + 30, y + 38], fill=cor)
        dr.text((x + 44, y), curto, font=fonte(29), fill=BRANCO)
        dr.text((x + 44, y + 34), rotulo, font=fonte(24), fill=cor)
    rodape(dr, f"Boletim CETESB de {data_boletim or 'data não lida'} • lido em {agora().strftime('%d/%m/%Y às %Hh%M')} • Fonte: CETESB")
    salvar(im, "praias.jpg")
    return True


GERADORES = [
    ("clima.jpg", "CLIMA DO GUARUJÁ", "Open-Meteo", gerar_clima),
    ("balsas.jpg", "BALSAS FERRY BOAT", "AcquaVias", gerar_balsas),
    ("transito.jpg", "TRÂNSITO ANCHIETA / IMIGRANTES", "ARTESP/Ecovias", gerar_transito),
    ("praias.jpg", "PRAIAS DO GUARUJÁ", "CETESB", gerar_praias),
]


def main():
    quais = sys.argv[1:] or [g[0].replace(".jpg", "") for g in GERADORES]
    falhas = 0
    for nome, titulo, fonte_nome, funcao in GERADORES:
        if nome.replace(".jpg", "") not in quais:
            continue
        try:
            funcao()
        except Exception as e:  # fonte falhou: mantém última imagem boa
            falhas += 1
            print(f"FALHA {nome}: {e}", file=sys.stderr)
            tela_sem_dados(nome, titulo, fonte_nome)
    # nunca derruba o workflow por uma fonte fora do ar
    print(f"concluído com {falhas} falha(s) de fonte")
    return 0


if __name__ == "__main__":
    sys.exit(main())
