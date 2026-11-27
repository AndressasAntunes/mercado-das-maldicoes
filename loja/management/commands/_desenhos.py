"""Gera as imagens ilustrativas dos produtos com o Pillow.

Como o enunciado pede imagens salvas localmente, em vez de baixar imagens
da internet (e ter problema de direitos autorais) eu desenho cada ferramenta
com formas simples. Cada produto ganha 3 imagens:
    1 - vista geral (ferramenta na diagonal)
    2 - detalhe (zoom em uma parte)
    3 - ficha (ferramenta na vertical + nome e grau)
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

TAM = 900  # imagens quadradas 900x900

FONTES = Path("/usr/share/fonts/truetype")


def fonte(nome, tamanho):
    """Tenta carregar a fonte; se não existir no PC usa a padrão do Pillow."""
    candidatos = {
        "titulo": ["google-fonts/Poppins-Bold.ttf", "dejavu/DejaVuSans-Bold.ttf"],
        "texto": ["google-fonts/Poppins-Medium.ttf", "dejavu/DejaVuSans.ttf"],
        "kanji": ["fonts-japanese-gothic.ttf", "noto/NotoSansCJK-Regular.ttc"],
    }[nome]
    for c in candidatos:
        caminho = FONTES / c
        if caminho.exists():
            return ImageFont.truetype(str(caminho), tamanho)
    try:
        return ImageFont.truetype("DejaVuSans.ttf", tamanho)
    except OSError:
        return ImageFont.load_default()


# --------------------------------------------------------------- cores
METAL = (196, 200, 210)
METAL_ESCURO = (110, 115, 128)
MADEIRA = (120, 78, 48)
OURO = (214, 170, 72)
PRETO = (28, 26, 34)
FAIXA = (88, 52, 140)
VERMELHO = (170, 32, 48)


# --------------------------------------------------------------- formas
# Todas as ferramentas são desenhadas na horizontal, centralizadas numa
# camada transparente de 1400x1400. Depois a camada é girada/ampliada.

L = 1400
C = L // 2


def _haste(d, x1, x2, esp, cor, faixas=None):
    d.rounded_rectangle([x1, C - esp, x2, C + esp], radius=esp, fill=cor)
    for fx in faixas or []:
        d.rectangle([fx, C - esp - 3, fx + 26, C + esp + 3], fill=FAIXA)
        d.line([fx, C - esp, fx + 26, C + esp], fill=(140, 100, 200), width=3)


def lanca(d, cor_lamina=METAL):
    # haste longa + ponta em forquilha (duas pontas)
    _haste(d, 160, 1040, 16, PRETO, faixas=[300, 360, 900])
    d.polygon([(1040, C - 40), (1260, C - 70), (1180, C - 10), (1040, C - 4)], fill=cor_lamina)
    d.polygon([(1040, C + 40), (1260, C + 70), (1180, C + 10), (1040, C + 4)], fill=cor_lamina)
    d.rectangle([1020, C - 46, 1046, C + 46], fill=OURO)
    # corrente presa no fim
    for i in range(6):
        x = 150 - i * 34
        d.ellipse([x - 18, C - 12 + (i % 2) * 6, x + 18, C + 12 + (i % 2) * 6], outline=METAL_ESCURO, width=7)


def bastao_tres(d, cor=VERMELHO):
    # três seções ligadas por correntes curtas
    for x1 in (170, 540, 910):
        _haste(d, x1, x1 + 320, 24, cor)
        d.rectangle([x1, C - 26, x1 + 22, C + 26], fill=OURO)
        d.rectangle([x1 + 298, C - 26, x1 + 320, C + 26], fill=OURO)
    for x in (490, 860):
        for k in range(3):
            d.ellipse([x + k * 16 - 14, C - 10, x + k * 16 + 14, C + 10], outline=METAL, width=6)


def corrente(d, cor=METAL):
    # corrente em onda com um peso pontudo na ponta
    for i in range(30):
        x = 140 + i * 34
        y = C + int(math.sin(i / 3.2) * 90)
        if i % 2:
            d.ellipse([x - 22, y - 14, x + 22, y + 14], outline=cor, width=9)
        else:
            d.ellipse([x - 14, y - 22, x + 14, y + 22], outline=METAL_ESCURO, width=9)
    xf = 140 + 30 * 34
    yf = C + int(math.sin(30 / 3.2) * 90)
    d.polygon([(xf - 10, yf - 40), (xf + 110, yf), (xf - 10, yf + 40), (xf + 20, yf)], fill=cor)


def espadao(d, cor_lamina=METAL):
    # espada larga, lâmina serrilhada
    pts = [(560, C - 70)]
    for i in range(10):
        x = 600 + i * 62
        pts.append((x, C - 70 - (14 if i % 2 else 0)))
    pts += [(1260, C), (560, C + 70)]
    d.polygon(pts, fill=cor_lamina)
    d.line([(580, C), (1180, C)], fill=METAL_ESCURO, width=6)
    d.rounded_rectangle([510, C - 120, 560, C + 120], radius=12, fill=OURO)
    _haste(d, 250, 510, 26, PRETO, faixas=[290, 360, 430])
    d.ellipse([210, C - 40, 290, C + 40], fill=OURO)


def katana(d, cor_lamina=METAL):
    # lâmina levemente curva
    topo = [(520 + i * 40, C - 24 - int((i / 18) ** 2 * 60)) for i in range(19)]
    base = [(520 + i * 40, C + 18 - int((i / 18) ** 2 * 60)) for i in range(19)][::-1]
    d.polygon(topo + [(1290, C - 90)] + base, fill=cor_lamina)
    d.line(topo[1:], fill=(240, 240, 250), width=4)
    d.ellipse([480, C - 60, 540, C + 60], fill=OURO)
    _haste(d, 200, 485, 22, PRETO)
    for x in range(220, 470, 44):
        d.polygon([(x, C - 22), (x + 22, C), (x, C + 22), (x - 22, C)], outline=FAIXA, width=5)


def kunai(d, cor_lamina=METAL):
    # dois kunais lado a lado
    for dy in (-110, 110):
        y = C + dy
        d.polygon([(700, y - 60), (1180, y), (700, y + 60), (740, y)], fill=cor_lamina)
        d.rectangle([520, y - 14, 700, y + 14], fill=PRETO)
        for x in range(530, 700, 30):
            d.line([x, y - 14, x + 16, y + 14], fill=VERMELHO, width=5)
        d.ellipse([440, y - 40, 520, y + 40], outline=OURO, width=10)


def chicote(d, cor=VERMELHO):
    _haste(d, 160, 420, 26, PRETO, faixas=[200, 260])
    pts = []
    for i in range(80):
        t = i / 79
        x = 420 + t * 840
        y = C + math.sin(t * 9) * 160 * t
        pts.append((x, y))
    d.line(pts, fill=cor, width=16, joint="curve")
    for x, y in pts[::6]:
        d.polygon([(x, y - 8), (x + 14, y - 30), (x + 18, y - 4)], fill=METAL)


def nunchaku(d, cor=PRETO):
    d.rounded_rectangle([200, C - 40, 620, C + 40], radius=30, fill=cor)
    d.rounded_rectangle([780, C - 40, 1200, C + 40], radius=30, fill=cor)
    for x in (230, 330, 1100, 1000):
        d.rectangle([x, C - 42, x + 40, C + 42], fill=FAIXA)
    for k in range(5):
        x = 630 + k * 32
        d.ellipse([x - 16, C - 12 - k % 2 * 6, x + 16, C + 12 - k % 2 * 6], outline=METAL, width=7)


def machado(d, cor_lamina=METAL):
    _haste(d, 220, 1150, 22, MADEIRA, faixas=[260, 330])
    d.polygon([(960, C - 30), (1060, C - 260), (1200, C - 200), (1100, C - 30)], fill=cor_lamina)
    d.polygon([(960, C + 30), (1060, C + 260), (1200, C + 200), (1100, C + 30)], fill=cor_lamina)
    d.rectangle([950, C - 40, 1110, C + 40], fill=PRETO)
    d.line([(1065, C - 250), (1195, C - 195)], fill=(240, 240, 250), width=6)


def adaga(d, cor_lamina=METAL):
    d.polygon([(700, C - 50), (1150, C), (700, C + 50)], fill=cor_lamina)
    d.line([(710, C), (1110, C)], fill=METAL_ESCURO, width=5)
    d.rounded_rectangle([660, C - 110, 700, C + 110], radius=14, fill=OURO)
    _haste(d, 420, 660, 28, VERMELHO)
    d.ellipse([370, C - 46, 450, C + 46], fill=OURO)
    # papel de selamento pendurado
    d.polygon([(560, C + 28), (610, C + 28), (630, C + 260), (540, C + 250)], fill=(232, 220, 190))
    d.line([(575, C + 70), (595, C + 220)], fill=VERMELHO, width=8)


def bo(d, cor=MADEIRA):
    _haste(d, 150, 1250, 22, cor, faixas=[200, 640, 1180])
    d.rounded_rectangle([140, C - 28, 180, C + 28], radius=8, fill=METAL_ESCURO)
    d.rounded_rectangle([1220, C - 28, 1260, C + 28], radius=8, fill=METAL_ESCURO)


def oculos(d, cor=PRETO):
    for x in (360, 820):
        d.rounded_rectangle([x, C - 130, x + 260, C + 90], radius=50, fill=(70, 200, 180, 170), outline=cor, width=22)
        d.line([(x + 50, C - 90), (x + 110, C - 30)], fill=(220, 255, 250, 220), width=10)
    d.arc([620, C - 110, 820, C + 10], start=200, end=340, fill=cor, width=22)
    d.line([(360, C - 100), (180, C - 60)], fill=cor, width=20)
    d.line([(1080, C - 100), (1260, C - 60)], fill=cor, width=20)


FORMAS = {
    "lanca": lanca, "bastao_tres": bastao_tres, "corrente": corrente, "espadao": espadao,
    "katana": katana, "kunai": kunai, "chicote": chicote, "nunchaku": nunchaku,
    "machado": machado, "adaga": adaga, "bo": bo, "oculos": oculos,
}


# --------------------------------------------------------------- composição

def _fundo(cor, semente):
    """Fundo escuro com brilho no meio, partículas e o kanji 呪 (maldição)."""
    rnd = random.Random(semente)
    img = Image.new("RGB", (TAM, TAM), (12, 10, 18))
    brilho = Image.new("RGB", (TAM, TAM), (0, 0, 0))
    db = ImageDraw.Draw(brilho)
    for r in range(TAM // 2, 0, -6):
        k = 1 - r / (TAM / 2)
        db.ellipse([TAM / 2 - r * 1.2, TAM / 2 - r, TAM / 2 + r * 1.2, TAM / 2 + r],
                   fill=tuple(int(c * k * 0.55) for c in cor))
    img = Image.blend(img, brilho, 0.85)

    d = ImageDraw.Draw(img)
    d.text((TAM - 40, 30), "呪", font=fonte("kanji", 300), fill=tuple(int(c * 0.35) for c in cor), anchor="ra")
    for _ in range(70):
        x, y, r = rnd.randint(0, TAM), rnd.randint(0, TAM), rnd.randint(1, 4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(min(255, c + 60) for c in cor))
    return img


def _camada_ferramenta(forma, cor_energia):
    camada = Image.new("RGBA", (L, L), (0, 0, 0, 0))
    FORMAS[forma](ImageDraw.Draw(camada))
    # aura de energia amaldiçoada: cópia borrada e colorida atrás da ferramenta
    mascara = camada.split()[3].filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(26))
    aura = Image.new("RGBA", (L, L), cor_energia + (0,))
    aura.putalpha(mascara)
    final = Image.new("RGBA", (L, L), (0, 0, 0, 0))
    final.alpha_composite(aura)
    final.alpha_composite(aura)
    final.alpha_composite(camada)
    return final


def _colar(fundo, camada, escala, angulo, dx=0, dy=0):
    girada = camada.rotate(angulo, resample=Image.BICUBIC, expand=False)
    lado = int(L * escala)
    girada = girada.resize((lado, lado), Image.LANCZOS)
    x = (TAM - lado) // 2 + dx
    y = (TAM - lado) // 2 + dy
    base = fundo.convert("RGBA")
    # paste aceita posição negativa (quando a imagem ampliada é maior que o fundo)
    base.paste(girada, (x, y), girada)
    return base


def gerar_imagens(forma, cor_energia, nome, grau, pasta, slug):
    """Cria as 3 imagens do produto e devolve os caminhos relativos a media/."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    camada = _camada_ferramenta(forma, cor_energia)
    semente = sum(map(ord, slug))

    vistas = [
        _colar(_fundo(cor_energia, semente), camada, 0.62, 32),
        _colar(_fundo(tuple(int(c * 0.7) for c in cor_energia), semente + 1), camada, 1.25, 12, dx=-260, dy=40),
    ]

    # ficha: ferramenta na vertical + faixa com nome e grau
    angulo = 0 if forma == "oculos" else 90  # óculos em pé ficam estranhos
    ficha = _colar(_fundo(cor_energia, semente + 2), camada, 0.55, angulo, dy=-40)
    d = ImageDraw.Draw(ficha)
    d.rectangle([0, TAM - 170, TAM, TAM], fill=(10, 8, 16, 230))
    d.line([(0, TAM - 170), (TAM, TAM - 170)], fill=cor_energia, width=4)
    d.text((40, TAM - 140), nome.upper(), font=fonte("titulo", 40), fill=(240, 236, 250))
    d.text((40, TAM - 80), f"Ferramenta amaldiçoada · {grau}", font=fonte("texto", 28), fill=cor_energia)
    vistas.append(ficha)

    caminhos = []
    for i, img in enumerate(vistas, start=1):
        nome_arquivo = f"{slug}-{i}.jpg"
        img.convert("RGB").save(pasta / nome_arquivo, "JPEG", quality=86, optimize=True)
        caminhos.append(f"produtos/{nome_arquivo}")
    return caminhos
