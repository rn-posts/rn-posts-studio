"""
python-api/identidade_visual_v98.py  —  v99  —  identidade fotográfica + integração + hierarquia

ADITIVO. Se falhar ao importar, o fluxo anterior segue.

Baseado no Manual de Identidade Visual da Clínica AlvoreSer:
  • Paleta institucional: Azul Marinho Profundo (#024059), Azul Petróleo (#1B797D),
    Azul Claro Vibrante (#049DBF), Verde Neutro/Sálvia (#779993), Branco Neve (#F4F6F8),
    Verde Vivo (#7AB500), Verde Claro Cítrico (#92CC1D), Laranja Solar (#F9AB0B) e
    Amarelo Claro (#FFDD00).
  • Identidade fotográfica: acolhimento, leveza, humanidade, reconexão, transformação,
    alvorecer, luz natural suave, verdes/beges/neutros/petróleo harmônicos, cotidiano autêntico.
Custo: zero (texto de prompt + numpy/cv2 já usados).
"""
import re

import numpy as np
from PIL import Image

W, H = 1080, 1350

_STOP = {
    "que", "com", "para", "por", "uma", "uns", "umas", "como", "mais", "mas", "dos", "das",
    "nos", "nas", "aos", "sua", "seu", "suas", "seus", "tem", "sao", "são", "foi", "ser",
    "até", "nao", "não", "pelo", "pela", "sem", "nem", "um", "bom", "boa", "seu", "sua",
    "sobre", "entre", "quando", "onde", "isso", "esse", "essa", "este", "esta",
}

# ── texto injetado nos prompts (Gemini / FLUX) ────────────────────────────────
TEXTO_IDV = (
    " BRAND PHOTOGRAPHIC IDENTITY (AlvoreSer Clinic Visual Manual): authentic, warm, welcoming photography "
    "with soft natural daylight and a hopeful dawn atmosphere (alvorecer). Harmonious palette matching the "
    "brand system: neutral sage (#779993), warm beige/linen/plaster neutrals, snow-white daylight (#F4F6F8), "
    "petroleum teal (#1B797D) and deep navy (#024059) in balanced depth, with solar orange (#F9AB0B) appearing "
    "only as a soft natural morning sunlight accent (never a neon wash or glowing rectangle). "
    "FORBIDDEN: flat synthetic gradients, floating CGI bokeh orbs, neon or magenta tints, harsh hospital "
    "fluorescent light, plastic 3D sheen, clip-art, blown-out window glare, god rays, oversized foreground "
    "plants or giant props. Keep the upper-left and mid-left area calm and uncluttered for large typography. "
    "Materials must look tactile and real (linen, matte plaster, natural wood, ceramic, real foliage at natural distance)."
)

TEXTO_IDV_COM_PESSOA = (
    " ENVIRONMENT FOR A REAL ADULT PORTRAIT (right foreground will receive a real studio-lit person cutout): "
    "show a believable real-world space at standing eye level (28-50mm lens, 2-4m distance) with consistent soft "
    "diffuse daylight coming from the front-left; keep the RIGHT 45% open, calmly lit and completely free of "
    "lamps, bright windows, glowing squares, furniture edges or distracting objects behind the person. "
    "Keep the floor/ground perspective natural if full-length, and keep background depth gentle (never smeared soup)."
)


def texto_prompt(com_pessoa=False):
    return TEXTO_IDV + (TEXTO_IDV_COM_PESSOA if com_pessoa else "")


# ── título: palavra-hero na 1ª tentativa (prioriza a linha principal do título) ──
def hero_do_tema(tema):
    """{chave: {escala}} da palavra-chave da linha principal, ou None se o usuário já marcou * ou -."""
    raw = str(tema or "")
    if "*" in raw or re.search(r"(^|\s)-", raw, flags=re.MULTILINE):
        return None
    linhas = [l.strip() for l in raw.splitlines() if l.strip()]
    # Prefere linhas principais (sem prefixo ':'); se todas tiverem ':', usa todas.
    principais = [l for l in linhas if not l.startswith(":")] or linhas
    alvo_txt = " ".join(principais)
    pal = []
    for w in re.findall(r"\S+", alvo_txt.replace(":", " ")):
        t = re.sub(r"[^\wÀ-ÿ]", "", w, flags=re.UNICODE)
        if len(t) >= 4 and t.lower() not in _STOP:
            pal.append(t)
    if not pal:
        # fallback: qualquer palavra com 4+ letras mesmo que esteja em _STOP (ex. "LIMITE")
        for w in re.findall(r"\S+", alvo_txt.replace(":", " ")):
            t = re.sub(r"[^\wÀ-ÿ]", "", w, flags=re.UNICODE)
            if len(t) >= 4:
                pal.append(t)
    if not pal:
        return None
    chave = "".join(c for c in pal[-1].lower() if c.isalnum())
    if not chave:
        return None
    return {chave: {"escala": 1.26}}


# ── grade de cor: preserva o verde/petróleo da marca e remove excessos artificiais ──
def grade_idv(img, estilo=None):
    """Harmoniza levemente a foto com a paleta da clínica (luz natural suave + alvorecer). PIL RGB -> PIL RGB."""
    try:
        a = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
        lum = a.mean(axis=2, keepdims=True)
        # Contém excesso de ciano/azul elétrico sintético sem apagar o azul-petróleo da marca
        cyan = np.clip(a[..., 2] - np.maximum(a[..., 0], a[..., 1]) - 0.04, 0, 1)[..., None]
        a[..., 2] = np.clip(a[..., 2] - 0.16 * cyan[..., 0], 0, 1)
        a[..., 1] = np.clip(a[..., 1] + 0.03 * cyan[..., 0], 0, 1)
        # Altas-luzes suavemente aquecidas (alvorecer); sombras limpas sem preto esmagado
        a = a + np.array([0.025, 0.014, -0.008], dtype=np.float32) * lum * 0.50
        a = np.maximum(a, 0.025)
        a = (a - 0.5) * 1.03 + 0.5
        h, w = a.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx - w * 0.48) / (w * 0.60)) ** 2 + ((yy - h * 0.44) / (h * 0.66)) ** 2)
        v = 1 - 0.12 * np.clip(d - 0.68, 0, 1) ** 1.5
        a = a * v[..., None]
        return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    except Exception as e:
        print(f"[idv98] grade ignorada: {type(e).__name__}: {e}")
        return img


# ── Ronilson: o recorte passa a compartilhar luz, nível de preto e borda com o cenário ──
def harmonizar_camadas(sub, a_f, bg, protege, corpo=False, lum=None):
    """Ajusta camadas já na ROI/canvas. sub/bg float32 RGB 0-255; a_f/protege 0-1. Devolve (sub, a_f, bg)."""
    import cv2
    a = np.clip(a_f.astype(np.float32), 0, 1)
    P = np.clip(protege.astype(np.float32), 0, 1)
    if P.ndim == 3:
        P = P[..., 0]
    solido = a > 0.45
    if float(solido.sum()) < 400:
        return sub, a_f, bg

    # 1) borda: dissolve halo claro sem encolher a base quando é recorte meio-corpo (evita flutuar)
    a_orig_base = a[-8:].copy() if not corpo and a.shape[0] >= 8 else None
    nucleo = cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    a = cv2.GaussianBlur(nucleo, (0, 0), 1.1)
    if a_orig_base is not None:
        a[-8:] = np.maximum(a[-8:], a_orig_base)
    if corpo:
        ys = np.where(solido.any(axis=1))[0]
        if len(ys):
            yb = int(ys.max())
            faixa = slice(max(0, yb - 22), min(a.shape[0], yb + 6))
            a[faixa] = cv2.GaussianBlur(a[faixa], (0, 0), 1.8)

    # 2) temperatura ambiente na roupa (nunca na pele protegida P)
    anel = cv2.dilate(solido.astype(np.uint8), np.ones((45, 45), np.uint8)) - solido.astype(np.uint8)
    amb = bg[anel > 0].mean(axis=0) if anel.any() else bg.reshape(-1, 3).mean(axis=0)
    roupa = solido & (P < 0.35)
    if roupa.any():
        med = sub[roupa].mean(axis=0)
        ganho = (amb + 22.0) / (med + 22.0)
        ganho = np.clip(ganho, 0.90, 1.12)
        mix = (0.34 * (1.0 - P) * a)[..., None]
        sub = sub * (1 - mix) + (sub * ganho) * mix

    # 3) nível de preto: recorte de estúdio tem preto muito profundo; levanta até a sombra real da cena
    if lum is None:
        lum = bg.mean(axis=2)
    preto_cena = float(np.percentile(lum, 14))
    lum_p = sub.mean(axis=2)
    lift = np.clip((preto_cena - lum_p) / 85.0, 0, 0.16) * (1.0 - P) * a
    sub = sub + lift[..., None] * amb * 0.32

    # 4) contenção leve de saturação excessiva na roupa (mantém pele 100% intacta)
    cinza = sub.mean(axis=2, keepdims=True)
    sat = 0.90 + 0.10 * P[..., None]
    sub = cinza + (sub - cinza) * sat

    # 5) sombra de contato curta no chão apenas quando corpo inteiro
    if corpo:
        ys = np.where((a > 0.35).any(axis=1))[0]
        if len(ys):
            base_y = int(ys.max())
            chao = np.zeros(a.shape, np.float32)
            xs = np.where(a[max(0, base_y - 18):base_y + 1].max(axis=0) > 0.3)[0]
            if len(xs):
                cx = int(xs.mean())
                rx = max(28, int((xs.max() - xs.min()) * 0.38))
                cv2.ellipse(chao, (cx, min(a.shape[0] - 1, base_y + 2)), (rx, 10), 0, 0, 360, 1.0, -1)
                chao = cv2.GaussianBlur(chao, (0, 0), 8)
                s = (0.24 * chao * (1 - a))[..., None]
                bg = bg * (1 - s) + (amb * 0.14) * s

    return np.clip(sub, 0, 255), np.clip(a, 0, 1), np.clip(bg, 0, 255)
