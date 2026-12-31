"""
python-api/estilos_card.py  —  v54  —  Estilos visuais de alta qualidade (IA com a paleta da clínica)

Rota própria: POST /preview-card-estilo

ESTILOS VISUAIS:
  * Cinematic: visual cinematográfico sofisticado, iluminação dramática e natural, luz suave e volumétrica,
               profundidade de campo, contraste equilibrado, composição de filme, enquadramento profissional,
               atmosfera envolvente, textura realista, tons elegantes, sombras suaves, aparência fotográfica premium,
               lente cinematográfica, bokeh sutil, alta definição, sem aparência artificial.
  * Showcase: apresentação premium do elemento principal, composição limpa e sofisticada, foco absoluto no
              objeto ou personagem, iluminação de estúdio cuidadosamente posicionada, fundo elegante e discreto,
              profundidade visual, detalhes nítidos, aparência profissional, estética de campanha publicitária,
              realismo elevado, acabamento premium, composição visual equilibrada.
  * Emotion, Bruma, Limiar, Degelo, Suspensão, Atenção, Dignidade: metáforas poéticas com a paleta da clínica.
"""
import base64
import io
import json
import os
import random
import sys
import time
import traceback
import uuid

import numpy as np
import requests
from flask import Blueprint, jsonify, request
from PIL import Image, ImageEnhance, ImageFilter

bp = Blueprint("estilos_card", __name__)


def _m():
    """Módulo principal (main.py) já carregado — usado somente para leitura."""
    return sys.modules.get("main") or sys.modules.get("__main__")


class ErroEstilo(Exception):
    """Falha esperada ao montar o card de um estilo (mensagem vai para a tela)."""


_ETAPA = {"v": "inicio"}


# ── Catálogo de estilos visuais ────────────────────────────────────────────────
ESTILOS = {
    "cinematic": {
        "tipo": "cena",
        "rotulo": "Cinematic",
        "luz": "dramatic and natural cinematic lighting, soft and volumetric light, 35mm lens, subtle bokeh",
        "cena": (
            "sophisticated cinematic film still visual, film composition, professional framing, "
            "immersive atmosphere, realistic texture, elegant tones, soft shadows, premium photographic appearance, "
            "cinematic lens, subtle bokeh, high definition, balanced contrast, authentic photographic realism, "
            "without artificial appearance"
        ),
    },
    "showcase": {
        "tipo": "cena",
        "rotulo": "Showcase",
        "luz": "carefully positioned studio lighting, soft key light and gentle fill, elegant refined rim highlights",
        "cena": (
            "premium showcase presentation of the main symbolic element or subject, clean and sophisticated composition, "
            "absolute focus on the central subject, carefully positioned studio lighting, elegant and discreet background, "
            "visual depth, sharp details, professional appearance, advertising campaign aesthetic, elevated realism, "
            "premium finish, balanced visual composition"
        ),
    },
    "gold": {
        "tipo": "cena",
        "rotulo": "Emotion",
        "luz": "soft dawn side-light with a warm solar-orange glow",
        "cena": (
            "Emotion prompt: a symbolic, sensitive and non-literal visual language about trauma, grief, restarting, "
            "acceptance and emotional transformation"
        ),
    },
    "smoke": {
        "tipo": "cena",
        "rotulo": "Bruma",
        "luz": "low warm solar-orange dawn glow backlighting the mist",
        "cena": (
            "slow ribbons of soft mist dissolving upward into clear air, "
            "deep navy and petroleum teal atmosphere, weightless, calm, tension dissipating"
        ),
    },
    "portal": {
        "tipo": "cena",
        "rotulo": "Limiar",
        "luz": "golden-orange sunrise light flooding in from outside the doorway",
        "cena": (
            "an open wooden doorway seen from a quiet dark interior, bright dawn light "
            "and nothing but light, open sky or a calm stone courtyard beyond it, an invitation to take the first step, "
            "no one in frame, no bushes, hedges, bamboo, ferns or overgrown vegetation anywhere"
        ),
    },
    "ice": {
        "tipo": "cena",
        "rotulo": "Degelo",
        "luz": "first warm solar-orange light refracting through the ice",
        "cena": (
            "clear ice slowly melting into still transparent water, teal and petroleum "
            "reflections, fine droplets, the thaw of frozen feelings, hope"
        ),
    },
    "floating": {
        "tipo": "cena",
        "rotulo": "Suspensão",
        "luz": "soft diffused dawn light, gentle shadows",
        "cena": (
            "three or four simple symbolic objects gently suspended in mid-air with lots of "
            "empty space: a ceramic cup, a few leaves, a thin golden thread, on a smooth "
            "petroleum teal to navy gradient backdrop, minimal and airy"
        ),
    },
    "macro": {
        "tipo": "cena",
        "rotulo": "Atenção",
        "luz": "a single point of solar-orange light in creamy bokeh",
        "cena": (
            "extreme macro close-up of a dewdrop resting on a sage-green leaf vein, razor-thin "
            "depth of field, creamy teal bokeh, jewel-like premium detail"
        ),
    },
    "museum": {
        "tipo": "cena",
        "rotulo": "Dignidade",
        "luz": "a single soft museum spotlight from above",
        "cena": (
            "one small symbolic object displayed like a work of art in a minimal elegant "
            "gallery: a simple ceramic piece on a low plinth, deep navy wall with a subtle "
            "petroleum gradient, silent, refined, premium"
        ),
    },
}


# v55b: ajustes pequenos e independentes para Cinematic/Showcase (False desliga)
_AJUSTE_POSICAO_TEXTO = False  # v55c: desligado (dependia do Haar frontal, que nao ve perfil); substituido por _TITULO_INTELIGENTE
_REALISMO_SUAVE = False        # v55c: desligado para o rosto de frente repetir o prompt original (v54)
_ESTILOS_COM_PESSOA = ("cinematic", "showcase")
_TOQUE_REALISMO = (
    "If a person appears: natural unretouched skin with gentle texture, relaxed natural eyes with a soft "
    "natural gaze and normal proportions, no airbrushing, no plastic or glossy look."
)


# v55c: variantes de cena para Cinematic/Showcase (alternam a cada geracao)
_VARIANTES_ATIVAS = True     # False = volta a gerar sempre como na v54
_TITULO_INTELIGENTE = True   # True = Gemini (visao) acha a cabeca e o titulo desvia dela
_VARIANTES = ("frente", "sem_rosto", "perfil", "foto_real")
_DIRETRIZ_VARIANTE = {
    "frente": (
        "Subject: ONE adult person in a natural frontal or three-quarter view, soft directional window light "
        "that clearly and softly lights the face, gentle genuine expression, plain dark or softly blurred background."
    ),
    "perfil": (
        "Subject: ONE adult person in a calm side profile or three-quarter profile, looking toward a window, "
        "face clearly and softly lit by window light (not in deep shadow, not a silhouette), natural human proportions."
    ),
    "sem_rosto": (
        "Subject: ONE adult person seen from behind or in a distant wide shot looking out of a window, or only "
        "hands holding a cup near a window; the face is NOT visible. Soft window light, quiet contemplative "
        "atmosphere with gentle hope."
    ),
}


def _escolher_variante(seed, pedida=None):
    if pedida in _VARIANTES:
        return pedida
    return _VARIANTES[int(seed) % len(_VARIANTES)]


# ══════════════════════════════════════════════════════════════════════════════
# v61 — PROMPTS ENRIQUECIDOS: variação real a cada geração + leitura psicológica do tema
#  • cada estilo tem bancos de sujeito/composição/luz/superfície escolhidos pela seed
#  • Cinematic/Showcase/Automático ganham CONTEÚDO de cena: metáfora psicológica ligada ao tema
#    (ser visto, recomeço, vazio, tensão, vínculo, tristeza, identidade) + identidade "novo dia"
#  • só texto de prompt: sem custo extra de chamadas, memória ou processamento
# ══════════════════════════════════════════════════════════════════════════════
import unicodedata

_CHAVES_PSI = {
    "visto": ("vist", "ver ", "olhar", "olhad", "aparec", "atencao", "reconhec", "enxerg", "invisiv", "notad", "escut"),
    "recomeco": ("recome", "novo dia", "nova chance", "oportunid", "esperanc", "renasc", "mudanc", "amanhec",
                 "futuro", "chance", "supera", "cura", "transform"),
    "vazio": ("vazio", "solidao", "sozinh", "abandon", "carenc", "isolad"),
    "tensao": ("ansied", "raiva", "estress", "tensao", "panico", "irritab", "impuls", "crise", "intens", "explos"),
    "vinculo": ("relacion", "vinculo", "amor", "casal", "famili", "amizad", "afeto", "conex", "apego", "rejeic"),
    "tristeza": ("depress", "tristez", "luto", "perda", "dor ", "choro", "melanc"),
    "autoestima": ("autoestim", "identidade", "valor", "autocuid", "aceit", "proprio"),
}

_AMBIENTES_PSI = {
    "visto": (
        "a warm, lived-in consulting room at dawn: two armchairs angled toward each other, one of them softly lit "
        "by a shaft of morning light, a small wooden side table with a cup of tea and a closed notebook, sheer curtains glowing",
        "a quiet room where a single beam of early morning light crosses the floor and lands on one wooden chair, "
        "floating dust motes glowing in the beam, the rest of the room softly dark and calm",
        "a window at sunrise seen from inside a cozy room, sheer curtain glowing gold, a small plant on the sill, "
        "warm light spilling across the wooden floor toward the viewer",
        "a round mirror leaning against a wall catching the golden light of sunrise, reflecting only the window and the curtain",
        "a single warm lamp glowing on a wooden table in a softly blurred cool teal room, small but unmistakable, "
        "like being noticed in the dark",
    ),
    "recomeco": (
        "a wooden door slightly ajar in a calm room, bright sunrise light and soft sage plants at the threshold",
        "an open window on a quiet morning, curtains lifting gently, new light entering the room, a small sprouting "
        "plant in a clay pot on the sill",
        "a made bed with crisp linen at first light, a cup on the nightstand, a warm sun stripe across the covers",
        "a cozy reading corner with an armchair, a folded blanket and a window full of sunrise glow, an invitation to begin again",
        "a stone path leading through a garden gate toward soft sunrise light, dew on the leaves",
    ),
    "vazio": (
        "two armchairs facing each other, one empty with a folded blanket, warm morning light reaching the empty one",
        "a table set for two in a quiet room, one cup steaming, the opposite chair empty but touched by soft sunlight",
        "a quiet living room at golden hour with a lit lamp and a sunbeam over an empty sofa cushion",
        "a single warm window glowing in an otherwise softly dark room, a plant keeping company on the sill",
    ),
    "tensao": (
        "slow mist dissolving in a calm room where early light cuts through, tension easing, a plain wooden table",
        "raindrops on a window glass with a warm sunrise glow behind, the storm passing, a dry cozy sill with a plant",
        "a loosely coiled golden thread on a wooden table, untangling in soft light",
        "a steaming cup of tea on a windowsill, steam curling into the first light, calm after intensity",
    ),
    "vinculo": (
        "two ceramic cups side by side on a small table with morning steam, two chairs facing each other, warm light",
        "two armchairs close together with a shared blanket and warm sunrise light through the window",
        "a table with two sets of simple tableware and a small vase of sage leaves in warm morning light, welcoming and safe",
        "a worn wooden bench in a sunlit garden corner with two cushions, soft golden dawn light",
    ),
    "tristeza": (
        "gentle rain on a window with a thin line of warm golden light breaking through the clouds beyond, a quiet room, a cup of tea",
        "a softly lit room turning from night toward dawn, a blanket over an armchair, one warm lamp, the first light touching the curtains",
        "a plant leaning toward a sunlit window in a quiet room, new growth visible",
        "a wooden table with an open empty notebook and a pen near a window with early light, room to start writing again",
    ),
    "autoestima": (
        "a bright corner with an armchair, a plant and sunrise light forming a quiet spotlight on the seat",
        "a sunlit desk with a notebook, a cup and a small green plant, calm confidence, morning light",
        "a calm wall with a window reflecting the sunrise, a plant and warm light, quiet dignity",
    ),
    "novo_dia": (
        "a window at sunrise seen from inside a cozy room, sheer curtain glowing gold, a plant on the sill, light on the floor",
        "a wooden door slightly ajar with bright dawn light and sage plants at the threshold",
        "a warm lived-in consulting room at dawn, two armchairs, one softly lit by morning light, a cup of tea",
        "a quiet room with a single beam of early light landing on a wooden chair, dust motes glowing",
    ),
}

_LEITURA_PSI = {
    "visto": "the light should feel like being noticed, welcomed and safely witnessed",
    "recomeco": "a calm, hopeful sense of a new day, a new chance and a first step",
    "vazio": "an empty space that is not lonely but ready to be shared, with light finding it",
    "tensao": "tension easing, breath returning, calm after intensity",
    "vinculo": "safe connection, closeness without pressure, being held",
    "tristeza": "gentle comfort, light returning after the storm",
    "autoestima": "quiet dignity and self-worth, warmly lit",
    "novo_dia": "dawn as a metaphor for a new chance and a new opportunity",
}

_VAR = {
    "gold": {
        "sujeito": (
            "a wide matte teal-glazed chawan tea bowl", "a deep navy glazed cup with a delicate handle",
            "a shallow sage-green plate", "a tall narrow vase in petroleum teal", "a small round teapot in dusty navy",
            "a wide-mouthed pitcher in cream and teal", "a lidded jar with a deep teal glaze",
        ),
        "extra": (
            "a soft tonal shift where the surface was touched by time", "a faint warm patina over the matte surface",
            "gentle seams of light across the material", "small natural irregularities and quiet marks of time",
        ),
        "onde": ("on dark slate", "on aged oak wood", "on rough linen cloth", "on pale stone", "on a dark walnut table",
                 "on a sage-green ceramic tile"),
        "comp": ("close-up on the seam with shallow depth of field", "three-quarter view at eye level",
                 "low angle with generous negative space", "soft top-down angle", "wide framing with the object small"),
        "luz": ("soft dawn side-light from the left", "warm window light with gentle shadow",
                "backlit rim light with a glowing edge", "diffused overcast light with a warm glow on the surfaces"),
        "detalhe": ("a sprig of sage leaves nearby", "a folded neutral cloth", "a tiny wildflower", "a few fallen petals",
                    "nothing else, minimal"),
    },
    "smoke": {
        "sujeito": ("slow vertical ribbons of mist rising", "a gentle spiral of fine vapor unwinding",
                    "a soft curtain of mist drifting sideways", "thin wisps threading through a beam of light",
                    "low rolling mist at floor level with clear air above", "wisps curling around a window frame"),
        "luz": ("backlit by a warm solar-orange dawn glow", "side-lit teal light with an orange edge",
                "cold navy shadows opening to warm light at the top", "a single beam of golden light slicing through"),
        "onde": ("in a calm dark room", "in a quiet room with a large window", "against a soft gradient backdrop",
                 "over a wooden floor and a plain wall"),
        "comp": ("seen straight on", "from a slightly low angle", "wide with generous empty space",
                 "closer framing with soft depth"),
    },
    "portal": {
        "sujeito": ("a wooden door slightly ajar", "an arched doorway without a door", "a glass door with a sheer curtain",
                    "an open sliding wooden screen door", "a garden gate half open",
                    "a tall window opening onto a garden like a door"),
        "onde": ("from a quiet dark living room", "from a simple warm hallway", "from a cozy room with a rug and an armchair",
                 "from a stairwell landing"),
        "fora": ("a calm sunlit stone courtyard with a plain warm wall", "a soft pastel sunrise sky above a quiet skyline",
                 "a pale stone terrace with a clear sky beyond", "a soft golden haze of pure light"),
        "luz": ("golden-orange light flooding in", "long soft rays through dusty air", "gentle haze lit from behind"),
        "comp": ("seen straight on", "from a low angle", "from a gentle diagonal", "a wide shot with the ceiling visible"),
    },
    "ice": {
        "sujeito": ("a clear ice sphere melting on a sage leaf", "an ice cube on dark stone releasing a bright droplet",
                    "a fractured block of ice letting warm light through the crack",
                    "a long icicle with a bead of water about to fall", "a frosted window pane thawing in sunrise light",
                    "a small bowl carved of ice with a thin warm glow inside"),
        "luz": ("first warm solar-orange light refracting through the ice", "soft golden backlight inside the ice",
                "cool teal light with a warm point of orange"),
        "onde": ("on a dark wooden surface", "on a slate tile", "on a window sill", "on a smooth stone"),
        "comp": ("tabletop scale, macro-like", "eye level, shallow depth of field", "slightly from above"),
    },
    "floating": {
        "sujeito": ("a ceramic cup, a few leaves and a thin golden thread",
                    "a small key, a leaf and a golden thread (a new opportunity)",
                    "a few smooth pebbles in balance and a feather", "seeds drifting upward with a thin golden thread",
                    "an origami paper crane and a few sage leaves", "a small open book with lifting pages and floating leaves",
                    "three small paper lanterns with a warm glow", "a young plant sprig with a thin golden thread"),
        "comp": ("arranged in a vertical column", "along a gentle diagonal", "in a loose orbit around an empty center",
                 "rising from lower-left toward upper-right"),
        "fundo": ("a petroleum teal to navy gradient backdrop", "a sage to soft cream gradient with a warm glow",
                  "a deep navy backdrop with a subtle warm horizon glow", "a petroleum teal backdrop with a soft light bloom"),
    },
    "macro": {
        "sujeito": ("a dewdrop on a sage-green leaf vein", "a droplet on a spider web at sunrise", "a petal with a dew bead",
                    "a tiny sprout breaking through soil", "frost crystals melting on a leaf edge",
                    "moss with a glistening droplet", "a flower bud beginning to open", "a seed with a thin green shoot"),
        "bokeh": ("creamy teal bokeh with a single orange light point", "warm golden bokeh with cool navy edges",
                  "sage-green bokeh with white haze highlights"),
        "comp": ("razor-thin depth of field at eye level with the subject", "slightly from above",
                 "from a low angle, backlit"),
    },
    "museum": {
        "sujeito": ("a simple handmade bowl on a low plinth", "a small sprouting plant in an old cup on a plinth",
                    "an empty gilded frame hanging alone under a spotlight",
                    "a simple wooden chair displayed like art under a spotlight", "a stack of smooth stones on a plinth",
                    "a simple vase on a plinth", "an open empty notebook on a lectern"),
        "parede": ("a deep navy wall", "a petroleum teal wall", "a soft sage wall with a warm spotlight",
                   "a warm off-white wall with a dark floor"),
        "luz": ("a single soft spotlight from above", "a skylight beam", "a side track light grazing the wall texture"),
    },
}

_TRATAMENTO = {
    "cinematic": (
        "35mm lens, shallow depth of field, blue hour turning to sunrise",
        "50mm lens, soft morning backlight through sheer curtains",
        "anamorphic look with a subtle warm flare, a quiet night turning to dawn",
        "85mm compression, window light, gentle haze",
    ),
    "showcase": (
        "soft diffused daylight, intimate and human scale, an editorial still-life feel",
        "a gentle window key light with warm fill, calm and refined",
        "a clean calm backdrop with a single symbolic element lit by morning light",
    ),
}

_ATMOSFERA = ("volumetric dust in the light", "light rain outside the window", "soft morning haze", "clean crisp air")

_REGRAS_PESSOA_DEPOIS = (
    "RULES: show a solid floor and a wall clearly; "
    "soft diffused light coming from the left or from the front, NEVER a sun disc, lamp, bright window or glare "
    "directly behind the right-hand area; no water, sea, lake or wet reflective floor; not an empty real-estate-style "
    "interior and not a long dark corridor; human scale with lived-in details; any object stays small and distant. "
    "EXPOSURE: bright, airy and luminous (mid-to-high key), a warm hopeful new-day morning mood, shadows lifted, "
    "no large pure-black areas, never gloomy or heavy. SCALE: realistic proportions seen from standing eye level "
    "(about 1.5 m camera height); furniture and objects stay in the left half and in the background, clearly smaller "
    "than a standing adult would be, and the right-hand foreground stays empty."
)

# v63: estilos abstratos (fundo desfocado/gradiente) nao tem chao/parede; regra propria
_ESTILOS_ABSTRATOS = ("macro", "floating", "ice")
_REGRAS_PESSOA_ABSTRATO = (
    "RULES: the backdrop is a smooth, soft, out-of-focus "
    "gradient or bokeh with gentle depth, no hard horizon lines and no busy detail; the symbolic element stays small "
    "and far from the right-hand area, which stays open and calmly lit; soft diffused light from the left or the "
    "front, NEVER a sun disc, lamp or glare directly behind the right-hand area. EXPOSURE: bright, airy and "
    "luminous (mid-to-high key), a warm hopeful new-day morning mood, no large pure-black areas, never gloomy or heavy."
)

# v63: o prompt do Automatico (main.py) sorteia agua; troca por equivalentes sem agua (so no modo Com Ronilson)
_SUBST_AGUA = (
    ("reflections on water at dawn", "warm reflections on a window glass at dawn"),
    ("dawn over still water and vegetation", "dawn light entering a calm room with plants"),
    ("still dawn landscape, open sky, slow water, breathing space, cool air",
     "a calm room with a wide window onto an open dawn sky, breathing space, cool air"),
    ("chrysalis of light: leaves, water reflection, dawn, growth",
     "chrysalis of light: leaves, a glass jar catching dawn light, growth"),
    # v64: o espaco "reservado para uma pessoa" induz o Gemini a desenhar um vulto; folhagem/escuro conflitam com a identidade
    ("reserved for compositing a real person later", "kept plain and calm, with nothing in it"),
    ("sunbeam through leaves", "a soft sunbeam through sheer curtains"),
    ("stays darker/muted so typography can sit there", "stays calm and slightly deeper in tone so typography can sit there"),
    ("soft overcast light through trees, mist, hope at the edge of the frame, not gloomy",
     "soft overcast morning light through a window, gentle haze, hope at the edge of the frame, not gloomy"),
)


def _sem_agua(txt):
    for a, b in _SUBST_AGUA:
        txt = txt.replace(a, b)
    return txt


def _norm_psi(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode("ascii").lower()
    return " " + t.replace("*", " ").replace("-", " ").replace(":", " ") + " "


def _grupo_psi(tema, rnd):
    t = _norm_psi(tema)
    grupos = [g for g, chaves in _CHAVES_PSI.items() if any(c in t for c in chaves)]
    return rnd.choice(grupos) if grupos else "novo_dia"


# v69: cadeiras/poltronas saiam demais e o fundo ficava gigante ao lado da pessoa (escala errada)
_MOVEIS_GRANDES = ("chair", "armchair", "sofa", "bench", "stool")
_REGRA_ESCALA_V69 = (
    "NO chairs, armchairs, stools, benches or sofas anywhere in the frame, and no large furniture. "
    "WIDE SHOT with a distant camera: everything in the scene looks small and far away, windows "
    "and doors are modest in size (never a huge feature filling the frame), so a standing adult "
    "placed in the foreground will be clearly larger than any object in the scene."
)

# v70: o Com Ronilson caia quase sempre em "comodo vazio" (cara de anuncio de imovel). Agora cada geracao
# usa um LUGAR diferente, em rodizio (baralho embaralhado: so repete depois de passar por todos).
_LUGARES_V70 = {
    "parque": "a quiet tree-lined park path in soft early-morning light, tall trees with sun rays through the leaves, "
              "softly blurred green background, a paved or dirt path at the bottom of the frame",
    "jardim": "a lush garden terrace with potted plants, flowering shrubs and a low stone wall, warm morning sun, soft bokeh",
    "biblioteca": "a warm library wall of tall wooden bookshelves full of books, soft diffuse warm light (no visible lamp or bulb), wooden floor, "
                  "softly out of focus, intellectual and welcoming",
    "cafe": "a cozy cafe terrace or cafe interior softly out of focus: warm string lights, wooden tables far in the "
            "background, plants, golden bokeh",
    "rua": "a calm tree-lined city street or small square at golden hour, out-of-focus buildings and trees, warm sun "
           "flare, pedestrian-scale bokeh",
    "varanda": "a terrace or rooftop with a light railing and a softly blurred city skyline at dawn, a few potted plants, "
               "warm light",
    "trilha": "a quiet forest trail with tall trees, light rays filtering through, gentle mist, an earthy path",
    "campo": "an open meadow or gentle hillside with tall grass at sunrise, a big soft sky, no water",
    "patio": "a calm university or clinic courtyard with trees, a light stone walkway and soft daylight",
    "estufa": "a bright botanical greenhouse with lush tropical plants and glass-roof diffused light",
    "galeria": "a minimalist art gallery wall with large soft abstract paintings, polished floor, gentle spotlights",
    "consultorio": "a professional psychologist's study: wall of bookshelves with books and a framed diploma, soft diffuse warm "
                   "light (no visible lamp or bulb), wooden floor, softly out of focus",
    "outono": "an alley of trees with golden autumn leaves, soft low sun, leaves on the ground",
    "escadaria": "an outdoor stone staircase with greenery on both sides and warm morning light",
}
_fila_lugares_v70 = []


import threading as _th85

# v85: peso dos lugares no rodízio do Com Ronilson. Ambientes de consultório, estudo e galeria vêm primeiro; natureza só de vez
# em quando (trilha, campo, estufa, outono e escadaria ficam fora do rodízio; continuam definidos acima, só sem peso)
_PESOS_LUGARES_V85 = {"consultorio": 3, "biblioteca": 2, "galeria": 2, "patio": 1, "cafe": 1, "varanda": 1,
                      "rua": 1, "parque": 1, "jardim": 1}
_ctx_v85 = _th85.local()   # lugar e instruções forçados ao refazer a foto (por thread)


def _proximo_lugar_v70():
    global _fila_lugares_v70
    forcado = getattr(_ctx_v85, "lugar", None)  # v85: a revisão da foto pede um lugar clínico
    if forcado in _LUGARES_V70:
        _ctx_v85.ultimo = forcado
        print(f"[cenario] lugar forcado pela revisao: {forcado}")
        return _LUGARES_V70[forcado]
    if not _fila_lugares_v70:
        _fila_lugares_v70 = [k for k, n in _PESOS_LUGARES_V85.items() if k in _LUGARES_V70 for _ in range(int(n))] \
            or list(_LUGARES_V70.keys())
        random.shuffle(_fila_lugares_v70)
    chave = _fila_lugares_v70.pop()
    _ctx_v85.ultimo = chave
    print(f"[cenario] lugar da vez: {chave}")
    return _LUGARES_V70[chave]


_REGRAS_PESSOA_LUGAR_V70 = (
    "RULES: a clear walkable ground surface (path, floor, grass, deck) at the bottom of the frame where a standing "
    "adult could stand; soft diffused light from the left or the front, NEVER a sun disc, lamp, bright window or glare "
    "directly behind the right-hand area; no water, sea, lake or wet reflective ground; the background is softly out "
    "of focus (shallow depth of field) and the right-hand area stays calm and uncluttered; it must NOT look like an "
    "empty room for sale or a real-estate photo. EXPOSURE: bright, airy, mid-to-high key, warm hopeful morning mood, "
    "no large pure-black areas, never gloomy or heavy."
)

# v70: recolorir a camisa deixava restos da cor original (gola, punhos, barra) e pele clara tingida. Desligado:
# a camisa fica com a cor real da foto. (True religa a funcao antiga.)
_RECOLORIR_ROUPA = False


def _enriquecer(estilo, tema, seed, sem_pessoas=False):
    """Texto extra do prompt: cena específica desta geração + leitura psicológica do tema."""
    try:
        rnd = random.Random(int(seed) * 7919 + sum(ord(c) for c in estilo))
        esc = lambda lista: lista[rnd.randrange(len(lista))]
        grupo = _grupo_psi(tema, rnd)
        partes = []

        if estilo in ("cinematic", "showcase", "auto"):
            opcoes_amb = _AMBIENTES_PSI[grupo]
            if sem_pessoas:  # v70: lugar real e diferente a cada geracao (rodizio), em vez de comodo vazio
                partes.append("Setting (a REAL, varied place, never a generic empty room): " + _proximo_lugar_v70()
                              + ". The emotional meaning of the theme comes only from the light and mood, never from literal props.")
                _trat = [t for t in _TRATAMENTO.get(estilo, ()) if "window" not in t and "curtain" not in t] or list(_TRATAMENTO.get(estilo, ()))
                _atm = [a for a in _ATMOSFERA if "window" not in a] or list(_ATMOSFERA)
                if estilo in _TRATAMENTO and _trat:
                    partes.append(f"Treatment: {esc(_trat)}; {esc(_atm)}.")
            else:
                partes.append(f"Setting (a psychological metaphor, never literal): {esc(opcoes_amb)}.")
                if estilo in _TRATAMENTO:
                    partes.append(f"Treatment: {esc(_TRATAMENTO[estilo])}; {esc(_ATMOSFERA)}.")
            if estilo == "showcase":
                partes.append("Not an advertising or real-estate look: intimate, human, quiet.")
            partes.append("No sea, lake, beach or tourist-landscape imagery.")
        elif sem_pessoas and _retrato_v74(estilo, grupo, partes, seed):  # v74
            pass
        elif estilo in _VAR:
            v = _VAR[estilo]
            if estilo == "gold":
                partes.append(f"Emotion symbolic composition: {esc(v['sujeito'])}; integrate the emotional "
                              f"meaning through {esc(v['extra'])}, material texture, light and atmosphere, not through "
                              f"a literal object. {esc(v['onde'])}; {esc(v['comp'])}; "
                              f"{esc(v['luz'])}; {esc(v['detalhe'])}. Keep it sensitive, non-literal and symbolic, "
                              f"following the theme's memory, grief, acceptance or transformation rather than a "
                              f"predictable scene.")
            elif estilo == "smoke":
                partes.append(f"Specific scene (this takes priority over the generic description): {esc(v['sujeito'])} "
                              f"{esc(v['onde'])}; {esc(v['luz'])}; {esc(v['comp'])}.")
            elif estilo == "portal":
                partes.append(f"Specific scene (this takes priority over the generic description): {esc(v['sujeito'])} seen "
                              f"{esc(v['onde'])}, with {esc(v['fora'])} outside; {esc(v['luz'])}; {esc(v['comp'])}.")
            elif estilo == "ice":
                partes.append(f"Specific scene (this takes priority over the generic description): {esc(v['sujeito'])} "
                              f"{esc(v['onde'])}; {esc(v['luz'])}; {esc(v['comp'])}; small tabletop scale only, no large bodies of water.")
            elif estilo == "floating":
                partes.append(f"Specific scene (this takes priority over the generic description): {esc(v['sujeito'])}, "
                              f"{esc(v['comp'])}, on {esc(v['fundo'])}.")
            elif estilo == "macro":
                partes.append(f"Specific scene (this takes priority over the generic description): macro of "
                              f"{esc(v['sujeito'])}; {esc(v['comp'])}; {esc(v['bokeh'])}.")
            elif estilo == "museum":
                partes.append(f"Specific scene (this takes priority over the generic description): {esc(v['sujeito'])}; "
                              f"{esc(v['parede'])}; {esc(v['luz'])}.")
        elif estilo in _NOVOS_V72:  # v73: no Com Ronilson o cenario vem de cenario_ronilson_v73 (escala humana)
            pass

        partes.append(f"Emotional reading of the image: {_LEITURA_PSI[grupo]}.")
        partes.append(f"Make this image clearly different from other generations of the same style (variation {int(seed) % 997}); "
                      "avoid the most obvious, stock-photo composition.")
        if sem_pessoas:
            partes.append("The scene is EMPTY of people: no figures, faces, hands, silhouettes, ghostly or blurred "
                          "human shapes, reflections of people, statues, mannequins or portraits anywhere, "
                          "especially not in the right-hand area.")
            if estilo in _ESTILOS_ABSTRATOS:
                partes.append(_REGRAS_PESSOA_ABSTRATO)
            elif estilo in ("cinematic", "showcase", "auto"):
                partes.append(_REGRAS_PESSOA_LUGAR_V70)  # v70
            else:
                partes.append(_REGRAS_PESSOA_DEPOIS)
            partes.append(_REGRA_ESCALA_V69)  # v69
        return " ".join(partes)
    except Exception as e:
        print(f"[estilo] enriquecimento ignorado: {e}")
        return ""


# v71: prompts extensos e alternados para os 7 estilos poeticos (estilos_prompts_v71.py). False = volta ao v61
_PROMPTS_V71 = True
_ESTILOS_V71 = ("gold", "smoke", "portal", "ice", "floating", "macro", "museum")

# v72: 13 estilos novos (Broto, Raizes, Pedra, Hora azul, Sombra e luz, Abrigo de luz, Fio e tecido, Espelho,
# Papel, Mosaico, Refugio, Caminho, Aquarela) entram em ESTILOS e usam o mesmo rodizio do v71
_NOVOS_V72 = ()
try:
    import estilos_novos_v72 as _n72
    for _k72, _d72 in _n72.ESTILOS_NOVOS.items():
        ESTILOS[_k72] = {"tipo": "cena", "rotulo": _d72["rotulo"],
                         "luz": _d72["v71"]["luz"][0], "cena": _d72["v71"]["conceito"]}
    _NOVOS_V72 = tuple(_n72.ESTILOS_NOVOS.keys())
    _ESTILOS_V71 = _ESTILOS_V71 + _NOVOS_V72
    _ESTILOS_ABSTRATOS = _ESTILOS_ABSTRATOS + ("watercolor",)
except Exception as _ex72:
    print(f"[v72] estilos novos nao carregados: {_ex72}")

# v73: Cinematic e Showcase tambem entram no rodizio de variacoes (estilos_extras_v73.py)
_ESTILOS_V71 = _ESTILOS_V71 + ("cinematic", "showcase")

# v88: os outros 20 estilos ganham o mesmo bloco de acabamento fotografico detalhado do Cinematic/Showcase
# (lente, profundidade de campo, textura, tons, realismo). So acrescenta ao texto da cena; vale para o Com Ronilson e para o
# fallback (o caminho v71 recebe o mesmo bloco em estilos_prompts_v71.montar). Falha = prompts como antes.
try:
    import estilos_acabamento_v88 as _ac88
    for _k88, _d88 in ESTILOS.items():
        _t88 = _ac88.acabamento_ronilson(_k88)  # v89: versao sem lente macro/foco ultrafino (causava objeto gigante atras dele)
        if _t88:
            _d88["cena"] = _d88["cena"] + ", " + _t88
except Exception as _ex88:
    print(f"[v88] acabamento dos estilos nao carregado: {_ex88}")


def _prompt(estilo, tema="", variante=None, seed=None):
    _ETAPA["aviso_traducao"] = None  # a tela avisa quando a leitura psicologica falha e o banco antigo de cenas entra no lugar
    e = ESTILOS[estilo]
    M = _m()
    tema_limpo = (
        M._texto_tema_limpo(tema)
        if (M and hasattr(M, "_texto_tema_limpo"))
        else (tema or "").replace("*", " ").replace(":", " ").replace("-", " ").strip()
    )
    contexto_tema = f' Concept / emotional theme of this post: "{tema_limpo}". ' if tema_limpo else " "

    composicao = (
        "Vertical 4:5 Instagram portrait composition. Keep the UPPER-LEFT third calm, darker and "
        "free of busy detail for large typography; place the main subject in the lower "
        "two thirds, slightly right of center, with generous negative space and clear visual depth."
    )

    realismo = ""
    if _REALISMO_SUAVE and estilo in _ESTILOS_COM_PESSOA:
        realismo = _TOQUE_REALISMO + " "
    diretriz = (_DIRETRIZ_VARIANTE.get(variante, "") + " ") if variante else ""
    enriq = (_enriquecer(estilo, tema, seed) + " ") if seed is not None else ""  # v61

    cena_txt, luz_txt = e["cena"], e["luz"]
    _sujeito_ini = ""
    if _PROMPTS_V71 and seed is not None and estilo in _ESTILOS_V71:  # v71
        try:
            import estilos_prompts_v71 as _v71
            _g = _grupo_psi(tema, random.Random(int(seed) * 104729 + 71))
            _tr = None  # traducao psicologica do tema (se falhar, segue o fluxo anterior)
            try:
                import traducao_psi as _tp
                _tr = _tp.traduzir(M, estilo, e["rotulo"], _v71.ESTILOS_V71[estilo]["conceito"],
                                   tema_limpo, seed, com_pessoa=bool(variante))
            except Exception as _etr:
                print(f"[traducao_psi] ignorada: {_etr}")
            if not _tr:
                _ETAPA["aviso_traducao"] = "A leitura psicologica do titulo (IA de texto) nao respondeu; usei o banco antigo de cenas deste estilo."
            cena_txt, luz_txt, _enr = _v71.montar(estilo, _g, _LEITURA_PSI[_g], seed, _tr)
            enriq = _enr + " "
            if _tr:  # o gerador reserva (FLUX) so le o comeco do prompt: o sentido psicologico vai primeiro
                _psi_vis = ""
                if _tr.get("mecanismo"):
                    _psi_vis += f" What it expresses psychologically: {_tr['mecanismo']}."
                if _tr.get("relacao"):
                    _psi_vis += f" Seen through the style: {_tr['relacao']}."
                _sujeito_ini = (f"Photorealistic photograph of: {_tr['sujeito']}.{_psi_vis} "
                                f"Emotional idea: {_tr['leitura']}. Light: {luz_txt}. ")
        except Exception as _ex:
            print(f"[v71] ignorado, usando prompt anterior: {_ex}")
            _ETAPA["aviso_traducao"] = "Os prompts v71 falharam; usei o banco antigo de cenas deste estilo."
            cena_txt, luz_txt = e["cena"], e["luz"]

    out = (
        _sujeito_ini +
        "Photorealistic editorial photograph for AlvoreSer, a Brazilian psychology clinic "
        "whose identity is dawn, hope, emotional care, healing and transformation. "
        f"{contexto_tema}"
        f"Visual style and scene: {cena_txt}. Lighting: {luz_txt}. "
        f"{enriq}"
        "Color palette strictly harmonious with clinic identity: deep navy #024059, petroleum teal #1B797D, "
        "soft sage #779993, solar orange #F9AB0B as accent light only, snow white haze #F4F6F8. "
        "Mood: professional, welcoming, intimate, never clinical-cold, never hospital, "
        f"elevated realism, authentic photographic texture. {composicao} {realismo}{diretriz}"
        "No text, no letters, no typography, no words, no logos, no watermark, no borders, "
        "no artificial 3D look, no deformed elements, no extra limbs, high definition, authentic photography."
    )
    try:
        import identidade_visual_v98 as _idv98
        return out + _idv98.texto_prompt(com_pessoa=False)
    except Exception as _eidv:
        print(f"[idv98] prompt ignorado: {_eidv}")
        return out


# ── IA de imagem: Cloudflare FLUX.1 schnell ───────────────────────────────────
# v108: so o FLUX.1 schnell. A cota gratis da Cloudflare (10.000 neurons/dia) e COMPARTILHADA
# por todos os modelos da conta: o FLUX custa ~77 neurons por imagem (~130/dia), enquanto os
# Leonardo phoenix/lucid-origin custam ~2.400 cada (~4/dia) e queimavam a cota do dia.
_CLOUDFLARE_MODELOS = (
    "@cf/black-forest-labs/flux-1-schnell",
)
_cf_fila = []
_cf_ultimo = None


def _cloudflare_proximo():
    """Indice do proximo modelo Cloudflare no rodizio (sem repetir na virada da fila)."""
    global _cf_fila, _cf_ultimo
    if not _cf_fila:
        _cf_fila = list(range(len(_CLOUDFLARE_MODELOS)))
        random.shuffle(_cf_fila)
        if _cf_ultimo is not None and len(_cf_fila) > 1 and _cf_fila[-1] == _cf_ultimo:
            _cf_fila[0], _cf_fila[-1] = _cf_fila[-1], _cf_fila[0]
    i = _cf_fila.pop()
    _cf_ultimo = i
    return i


def _gerar_imagem_ia(prompt):
    """Retorna (imagem_PIL, None) ou (None, motivo legivel).

    v108: geracao de imagem SO pelo Cloudflare FLUX.1 schnell. O Gemini de imagem tem cota
    ZERO no plano gratuito (429 em toda chamada), entao foi retirado para nao gastar tempo
    nem poluir o log. Se o Cloudflare falhar, o chamador usa o gradiente da paleta.
    """
    M = _m()
    erros = []

    conta = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    token = os.getenv("CLOUDFLARE_API_TOKEN")
    if conta and token:
        _ini = _cloudflare_proximo()
        _ordem = [_CLOUDFLARE_MODELOS[_ini]] + [m for m in _CLOUDFLARE_MODELOS if m != _CLOUDFLARE_MODELOS[_ini]]
        for modelo_cf in _ordem:  # tenta o modelo do rodizio (hoje so o FLUX.1 schnell)
            try:
                url = (
                    f"https://api.cloudflare.com/client/v4/accounts/{conta}"
                    f"/ai/run/{modelo_cf}"
                )
                print(f"[estilo] prompt enviado ao FLUX (inicio): {prompt[:700]}"); payload_cf = {"prompt": prompt[:2000]}
                if "flux" in modelo_cf:
                    payload_cf["steps"] = 6
                r = requests.post(
                    url,
                    headers={"Authorization": f"Bearer {token}"},
                    json=payload_cf,
                    timeout=70,
                )
                if r.status_code >= 400:
                    print(f"[estilo] cloudflare {modelo_cf} HTTP {r.status_code}: {r.text[:200]}")
                    erros.append(f"Cloudflare {modelo_cf}: HTTP {r.status_code}")
                    continue
                _res = r.json().get("result")
                b64 = _res.get("image") if isinstance(_res, dict) else _res
                if b64:
                    print(f"[estilo] imagem ok via Cloudflare {modelo_cf}")
                    return M._fit_canvas(Image.open(io.BytesIO(base64.b64decode(b64)))), None
                erros.append(f"Cloudflare {modelo_cf}: respondeu sem imagem")
            except Exception as e:
                print(f"[estilo] cloudflare {modelo_cf} falhou: {e}")
                erros.append(f"Cloudflare {modelo_cf}: {str(e)[:80]}")
    else:
        erros.append("Cloudflare nao configurado")

    return None, " | ".join(erros)


# ── Montagem da imagem-base do estilo ─────────────────────────────────────────
# v55b: libera o topo para o título quando o rosto está alto demais (não mexe no rosto)
_W, _H = 1080, 1350
_DY_MAX = int(_H * 0.30)           # desloca no máximo ~405px
_ALVO_TOPO_ROSTO = int(_H * 0.40)  # topo da folga do rosto (como o motor mede) deve ficar abaixo disto
_cascata_rosto = None


def _medir_rosto(img):
    """(x, y, w, h) do maior rosto frontal (Haar) ou None."""
    global _cascata_rosto
    try:
        import cv2
        if _cascata_rosto is None:
            _cascata_rosto = cv2.CascadeClassifier(
                cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        arr = np.array(img.convert("L"))
        lado = int(_W * 0.08)
        for sf, mn in ((1.1, 5), (1.05, 4), (1.05, 3)):
            faces = _cascata_rosto.detectMultiScale(
                arr, scaleFactor=sf, minNeighbors=mn, minSize=(lado, lado))
            faces = [f for f in faces if f[1] + f[3] / 2 < _H * 0.80]
            if len(faces):
                fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])
                print(f"[estilo] rosto detectado: x={fx} y={fy} w={fw} h={fh}")
                return int(fx), int(fy), int(fw), int(fh)
    except Exception as e:
        print(f"[estilo] deteccao de rosto falhou: {e}")
    return None


def _dy_necessario(rosto):
    """Quantos px a cena precisa descer para o título caber acima do rosto.
    O motor de título protege o rosto com folga de 0.55*altura acima dele."""
    if rosto is None:
        return 0
    _, fy, _, fh = rosto
    return max(0, _ALVO_TOPO_ROSTO - (fy - int(fh * 0.55)))


def _abrir_espaco_topo(img, dy):
    """Desloca a cena para baixo em dy px; o topo é estendido espelhando e
    desfocando as linhas de cima (fundo escuro fora de foco)."""
    a = np.asarray(img.convert("RGB"))
    n = min(dy, 220)
    ext = np.pad(a[:n], ((dy, 0), (0, 0), (0, 0)), mode="reflect")[:dy]
    cheio = np.concatenate([ext, a], axis=0)
    borrado = np.asarray(
        Image.fromarray(cheio).filter(ImageFilter.GaussianBlur(20))).astype(np.float32)
    cheio = cheio.astype(np.float32)
    feather = 70
    m = np.zeros((cheio.shape[0], 1, 1), dtype=np.float32)
    m[:dy] = 1.0
    m[dy:dy + feather, 0, 0] = np.linspace(1.0, 0.0, feather)
    out = cheio * (1 - m) + borrado * m
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).crop((0, 0, _W, _H))


# v55c: foto real do banco (Cloudinary) com tratamento leve por estilo
def _grade_estilo(img, estilo):
    a = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    lum = a.mean(axis=2, keepdims=True)
    if estilo == "cinematic":
        # v98: sombras sage/quente (IDV), não azul-petróleo; altas-luzes de alvorecer
        a = a + np.array([-0.01, 0.025, 0.01], dtype=np.float32) * (1 - lum) \
              + np.array([0.045, 0.022, -0.02], dtype=np.float32) * lum
        a = (a - 0.5) * 1.06 + 0.5
        forca = 0.28
    else:
        a = (a - 0.5) * 1.04 + 0.5
        a = a + np.array([0.02, 0.015, -0.01], dtype=np.float32) * lum * 0.5
        forca = 0.18
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h * 0.45) / (h * 0.62)) ** 2)
    v = 1 - forca * np.clip(d - 0.55, 0, 1) ** 1.6
    a = a * v[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def _foto_real_do_banco(estilo, tema):
    """Foto real do banco de imagens + tratamento. Retorna imagem PIL ou None."""
    M = _m()
    try:
        url, pid = M.buscar_imagem(tema)
        if not url:
            return None
        r = requests.get(url, timeout=25)
        r.raise_for_status()
        img = M._fit_canvas(Image.open(io.BytesIO(r.content)))
        print(f"[estilo] foto real do banco: {pid}")
        return _grade_estilo(img, estilo)
    except Exception as e:
        print(f"[estilo] foto real indisponivel: {e}")
        return None


# v55c: o Gemini (visao) diz onde esta a cabeca, inclusive de perfil, de costas ou em silhueta
def _cabeca_por_visao(img):
    """(x0, y0, x1, y1) em px do canvas, ou None se nao ha cabeca visivel / falhou."""
    M = _m()
    chave = getattr(M, "GEMINI_API_KEY", None)
    if not chave:
        return None
    mini = img.convert("RGB").resize((432, 540), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    mini.save(buf, format="JPEG", quality=85)
    pergunta = (
        'Look at this image. If a person is visible, answer ONLY with JSON {"cabeca":[ymin,xmin,ymax,xmax]} '
        "giving the bounding box of the person's HEAD (top of the hair to the chin, also for a profile or the "
        "back of the head), coordinates normalized 0-1000. If no head is visible answer {\"cabeca\":null}."
    )
    payload = {
        "contents": [{"parts": [
            {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}},
            {"text": pergunta},
        ]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
    }
    for modelo in ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite"):
        try:
            url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
                   f"{modelo}:generateContent?key={chave}")
            r = requests.post(url, json=payload, timeout=25)
            if r.status_code >= 400:
                print(f"[cabeca] {modelo} HTTP {r.status_code}")
                continue
            partes = r.json()["candidates"][0]["content"]["parts"]
            txt = "".join(p.get("text", "") for p in partes if not p.get("thought"))
            txt = txt.replace("```json", "").replace("```", "").strip()
            caixa = json.loads(txt).get("cabeca")
            if not caixa:
                print(f"[cabeca] {modelo}: sem cabeca visivel")
                return None
            ymin, xmin, ymax, xmax = [max(0.0, min(1000.0, float(v))) for v in caixa]
            if ymax <= ymin or xmax <= xmin:
                continue
            bbox = (int(xmin / 1000 * _W), int(ymin / 1000 * _H),
                    int(xmax / 1000 * _W), int(ymax / 1000 * _H))
            print(f"[cabeca] {modelo}: cabeca em {bbox}")
            return bbox
        except Exception as e:
            print(f"[cabeca] {modelo} falhou: {e}")
    return None


def _card_titulo_inteligente(M, base, tema, seed, foto_rel=None):
    """Mesmo motor de titulo do gerar_card_imagem, com cabeca real (perfil incluso) e portão de qualidade."""
    cabeca = _cabeca_por_visao(base)
    cor1 = M.MARINHO
    try:
        cor1, _ = M.cores_fundo(base.convert("RGB").resize((120, 150), Image.Resampling.LANCZOS))
    except Exception as e:
        print(f"[estilo] cores_fundo falhou: {e}")
    img = M.tratar_foto_editorial(base.convert("RGB"), cor1, seed)
    cor_dest, cor_fundo_txt = M._escolher_cor_destaque(seed)
    kw = dict(cor_dest=cor_dest, cor_fundo_txt=cor_fundo_txt,
              cor_overlay=None, tem_pessoa=False, em_pe=True, cabeca_bbox=cabeca)
    try:
        import qualidade_card as _qa
        return _qa.renderizar_titulo(M, img, tema, seed, kw, foto_rel=foto_rel)
    except Exception as _eqa:
        print(f"[qa] titulo inteligente sem portao: {_eqa}")
        out, _ = M.desenhar_titulo(img, tema, seed, **kw)
        return out


def _contexto_psi(estilo, tema, seed):
    """Leitura psicologica (traducao_psi) feita para este titulo/estilo/seed, para a revisao da foto conferir a imagem contra ela."""
    try:
        import traducao_psi as _tp
        M = _m()
        limpar = getattr(M, "_texto_tema_limpo", None)
        tl = limpar(tema) if callable(limpar) else str(tema or "")
        return _tp.contexto(estilo, tl, seed, _ETAPA.get("variante") not in (None, "-"))
    except Exception:
        return None


def _pessoa_sem_conferencia(ctx, rel):
    """Imagem com pessoa/maos so passa se uma IA de visao a olhou: a auditoria local nao enxerga deformidade."""
    return bool(ctx and ctx.get("pessoa_permitida")) and (not rel or rel.get("modelo") == "auditoria_local")


def _base_cena(estilo, seed, tema="", variante_pedida=None):
    M = _m()
    variante = None
    if _VARIANTES_ATIVAS and estilo in _ESTILOS_COM_PESSOA:
        variante = _escolher_variante(seed, variante_pedida)
        print(f"[estilo] variante da cena: {variante}")
        if variante == "foto_real":
            real = _foto_real_do_banco(estilo, tema)
            if real is not None:
                _ETAPA["variante"] = variante
                return real, None
            print("[estilo] sem foto real; usando rosto de frente por IA")
            variante = "frente"
    _ETAPA["variante"] = variante or "-"
    prompt = _prompt(estilo, tema, variante, seed)
    print(f"[estilo] Gerando imagem IA para '{estilo}'...")
    img, motivo = _gerar_imagem_ia(prompt)
    aviso = None
    if img is None:
        print(f"[estilo] Falha na imagem IA ({motivo}), usando gradiente da paleta")
        img = M._gerar_fundo_gradiente(M.MARINHO, M.PETROLEO, seed)
        aviso = f"A imagem por IA falhou ({motivo}); usei o gradiente da paleta."
    else:
        try:
            import identidade_visual_v98 as _idv98
            img = _idv98.grade_idv(img, estilo)
        except Exception as _eg:
            print(f"[idv98] grade da cena ignorada: {_eg}")

    # v55b: Cinematic/Showcase — só desloca a cena p/ liberar o topo (rosto não é alterado)
    if _AJUSTE_POSICAO_TEXTO and img is not None and aviso is None and estilo in _ESTILOS_COM_PESSOA:
        try:
            rosto = _medir_rosto(img)
            dy = min(_dy_necessario(rosto), _DY_MAX)
            if rosto is not None and dy > 12:
                print(f"[estilo] abrindo {dy}px de espaco livre no topo para o titulo")
                img = _abrir_espaco_topo(img, dy)
        except Exception as e:
            print(f"[estilo] ajuste de posicao falhou (ignorado): {e}")
    return img, aviso


# ── Rota ──────────────────────────────────────────────────────────────────────
# ══════════════════════════════════════════════════════════════════════════════
# v57 — "Com Ronilson": recorte SEM FUNDO (pasta Cloudinary ronilson_sem_fundo)
# integrado a um cenário criado conforme tema + paleta + estilo escolhido.
# Só adiciona: nada do fluxo dos outros estilos é alterado (ativado por com_ronilson=True).
# Não usa rembg (o recorte já vem pronto) -> leve para os 512MB do Render.
# ══════════════════════════════════════════════════════════════════════════════
_PREFIXOS_SEM_FUNDO = (
    "Banco de Imagens/Ronilson_sem_fundo",
    "Banco de Imagens/ronilson_sem_fundo",
    "Banco de Imagens/Ronilson_Sem_Fundo",
    "banco de imagens/ronilson_sem_fundo",
    "Ronilson_sem_fundo",
    "ronilson_sem_fundo",
)
_cache_recortes = {"t": 0.0, "lista": []}

# desfoque do cenário (profundidade de campo) por estilo
_BLUR_CENARIO = {
    "cinematic": 2.6, "showcase": 2.2, "macro": 3.2, "auto": 2.0,
    "gold": 2.2, "smoke": 2.2, "portal": 2.2, "ice": 2.2, "floating": 2.0, "museum": 2.0,
}

# v73: cenarios do Com Ronilson agora sao lugares em escala humana com foco profundo (cenario_ronilson_v73.py);
# o desfoque extra cai para quase nada para o Ronilson nao ficar nitido demais sobre um fundo borrado. False = v72
_CENARIO_HUMANO_V73 = False  # v74: desligado (os lugares em escala humana descaracterizavam o estilo)
_CENARIO_RETRATO_V74 = True  # v74: no Com Ronilson o estilo manda; sujeito variado entra como fundo de retrato


def _retrato_v74(estilo, grupo, partes, seed):
    """Acrescenta a cena do estilo (sujeito em rodizio como fundo de retrato). True se acrescentou."""
    if not _CENARIO_RETRATO_V74:
        return False
    try:
        import cenario_ronilson_v73 as _c
        txt = _c.texto_retrato(estilo, grupo)
        if not txt:
            return False
        partes.append(txt)
        return True
    except Exception as _er:
        print(f"[v74] retrato ignorado: {_er}")
        return False


def _pose_suspeita_v74(recorte):
    """True se o recorte parece sentado/com cadeira pela geometria (integracao_v74.pose_suspeita)."""
    try:
        import integracao_v74 as _i
        return bool(_i.pose_suspeita(recorte))
    except Exception as _ep:
        print(f"[v74] filtro de pose ignorado: {_ep}")
        return False

try:
    import cenario_ronilson_v73 as _ch73
    if _CENARIO_HUMANO_V73:
        for _kb in _ch73.AMBIENTES:
            _BLUR_CENARIO[_kb] = 0.9
except Exception as _exh:
    _ch73 = None
    print(f"[v73] cenario humano nao carregado: {_exh}")


def _listar_recortes_ronilson():
    """Lista (com cache de 10 min) os recortes PNG/WebP da pasta ronilson_sem_fundo."""
    import cloudinary.api
    M = _m()
    if _cache_recortes["lista"] and time.time() - _cache_recortes["t"] < 600:
        return _cache_recortes["lista"]

    def _ok(r):
        pid = r.get("public_id", "")
        return (
            M.CLOUDINARY_POSTS not in pid
            and M.CLOUDINARY_PREVIEW not in pid
            and (r.get("format") or "png").lower() in ("png", "webp", "avif", "tiff", "tif")
        )

    achados = []
    for pref in _PREFIXOS_SEM_FUNDO:
        cursor = None
        for _ in range(5):
            kw = dict(type="upload", prefix=pref + "/", max_results=100)
            if cursor:
                kw["next_cursor"] = cursor
            try:
                res = cloudinary.api.resources(**kw)
            except Exception as e:
                print(f"[ronilson] '{pref}': {e}")
                break
            achados += [r for r in res.get("resources", []) if _ok(r)]
            cursor = res.get("next_cursor")
            if not cursor:
                break
        if achados:
            print(f"[ronilson] {len(achados)} recortes em '{pref}'")
            break

    if not achados:  # varredura geral (caso a pasta tenha outro caminho/caixa)
        cursor = None
        for _ in range(10):
            kw = dict(type="upload", max_results=500)
            if cursor:
                kw["next_cursor"] = cursor
            try:
                res = cloudinary.api.resources(**kw)
            except Exception as e:
                print(f"[ronilson] varredura geral: {e}")
                break
            achados += [
                r for r in res.get("resources", [])
                if _ok(r) and "sem_fundo" in r.get("public_id", "").lower().replace(" ", "_")
            ]
            cursor = res.get("next_cursor")
            if not cursor:
                break

    if achados:
        _cache_recortes.update(t=time.time(), lista=achados)
    return achados


def _carregar_recorte_ronilson():
    """Sorteia (baralho, sem repetir) um recorte e devolve (imagem RGBA, public_id)."""
    M = _m()
    recursos = _listar_recortes_ronilson()
    if not recursos:
        raise ErroEstilo(
            "Nao encontrei imagens na pasta ronilson_sem_fundo do Cloudinary "
            "(PNG/WebP com transparencia)."
        )
    r = M._proxima_foto_baralho("ronilson_sem_fundo", recursos)
    url, pid = r.get("secure_url"), r.get("public_id", "")
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    img = Image.open(io.BytesIO(resp.content))
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
    else:
        raise ErroEstilo(f"A imagem {pid} nao tem transparencia (fundo removido).")
    lado = max(img.size)
    if lado > 2000:  # economiza memoria
        f = 2000 / lado
        img = img.resize((int(img.width * f), int(img.height * f)), Image.Resampling.LANCZOS)
    print(f"[ronilson] recorte: {pid} {img.size}")
    return img, pid


# ── Cenário (sem pessoas) conforme tema + paleta + estilo ─────────────────────
# v89: escala real dos objetos no cenario-fundo (o modelo desenhava o objeto maior que o tronco dele)
_ESCALA_REAL_V89 = (
    " FINAL SCALE OVERRIDE FOR EVERY OBJECT (must obey, including plants, pillows, cushions, vases and decorative props): "
    "use physically plausible real-world scale next to a 1.75 m adult in the right-hand foreground. A bowl is about 20 cm wide, "
    "a pillow about 45 cm, a plant pot 20-35 cm, a vase about 30 cm tall, a cup 8 cm, a lamp 40 cm, a mirror under 1 m and a door "
    "about 2 m. Show the environment from a normal 2-4 metre camera distance with visible floor, wall or furniture context. "
    "Objects must stay small or medium and remain secondary: never macro, never extreme close-up, never oversized, never foreground-filling, "
    "never larger than the adult torso, never a giant plant, giant leaf, giant pillow or giant cushion. If a close-up conflicts with this rule, "
    "choose a wider believable room view and keep the symbolic object modest. Do not add random props just to fill space."
)


def _prompt_cenario_ronilson(estilo, tema, seed):
    M = _m()
    if estilo == "auto":
        return (
            _sem_agua(M._prompt_fundo_ia(tema, seed, True))
            + " The scene needs a believable floor or ground plane and clear depth; keep the right side plain, "
              "calm and empty; soft key light from the upper left. "
            + _enriquecer("auto", tema, seed, sem_pessoas=True)  # v61
            + _ESCALA_REAL_V89  # v89
        )
    e = ESTILOS[estilo]
    tema_limpo = M._texto_tema_limpo(tema) if hasattr(M, "_texto_tema_limpo") else (tema or "")
    if _CENARIO_HUMANO_V73 and _ch73 is not None and estilo in _ch73.AMBIENTES:  # v73
        try:
            _gh = _grupo_psi(tema, random.Random(int(seed) * 104729 + 73))
            return _ch73.prompt(estilo, tema_limpo, seed, _LEITURA_PSI[_gh])
        except Exception as _exc:
            print(f"[v73] cenario humano ignorado: {_exc}")
    contexto = f' Concept / emotional theme of this post: "{tema_limpo}". ' if tema_limpo else " "
    _p = (
        "Photorealistic editorial photograph of an EMPTY environment (no people) for AlvoreSer, a Brazilian "
        "psychology clinic whose identity is dawn, hope, emotional care, healing and transformation."
        f"{contexto}"
        f"Visual style and scene: {e['cena']}. Lighting: {e['luz']}. "
        f"{_enriquecer(estilo, tema, seed, sem_pessoas=True)} "
        "Color palette strictly harmonious with clinic identity: deep navy #024059, petroleum teal #1B797D, "
        "soft sage #779993, solar orange #F9AB0B as accent light only, snow white haze #F4F6F8. "
        f"Composition: vertical 4:5, {'a soft out-of-focus backdrop with clear visual depth' if estilo in _ESTILOS_ABSTRATOS else 'a believable floor or ground plane and clear visual depth'}. The RIGHT 55% "
        "of the frame is plain, calm and softly lit (wall, air, bokeh or empty floor) with nothing in it; "
        "keep the LEFT 40% calm and uncluttered for large typography. "
        "Any symbolic object sits low, small, in the lower-left or center, below the typography area. "
        "Soft key light coming from the upper left. "
        "Absolutely no people, no faces, no hands, no mannequins, no silhouettes, no text, no letters, "
        "no logos, no watermark, no borders, high definition, authentic photographic texture."
        + _ESCALA_REAL_V89  # v89
    )
    try:
        import identidade_visual_v98 as _idv98
        return _p + _idv98.texto_prompt(com_pessoa=True)
    except Exception as _eidv:
        print(f"[idv98] prompt cenario ignorado: {_eidv}")
        return _p


# v85: o Cinematic/Showcase/Automático pedem "luz dramática e volumétrica", que vira raios de luz e floresta; no Com Ronilson
# o cenário precisa parecer um ambiente profissional de psicologia, com luz suave e a esquerda calma para o título
_CLINICO_V85 = (
    " PROFESSIONAL CLINIC LOOK (overrides any dramatic or cinematic wording above): the place must look like a sober, "
    "credible, welcoming environment for a psychologist's practice (consulting room, study, library, gallery, calm "
    "interior, or a calm urban or garden edge), never a wild landscape; soft, even, diffuse daylight or soft warm "
    "light coming gently from the left or front; absolutely NO god rays, light shafts, sunbeams, lens flare, "
    "volumetric haze or strong backlight; no dense foliage; natural neutral colors with no strong green, orange or "
    "blue color cast over the scene; no visible lamp, light bulb, bright window or other bright hotspot anywhere in the "
    "frame; the LEFT 45% of the frame is a calm, plain, softly blurred area."
)


def _texto_clinico_v85(estilo):
    extra = getattr(_ctx_v85, "extra", "") or ""
    base = _CLINICO_V85 if estilo in ("auto", "cinematic", "showcase") else ""
    return base + ((" REVIEWER FIXES (apply all of them): " + extra) if extra else "")


def _cenario_ronilson(estilo, tema, seed):
    M = _m()
    # v93: a rota ativa precisa passar pela validação; antes ela chamava a
    # geração antiga diretamente e deixava plantas/objetos grandes chegarem ao card.
    img, aviso = _cenario_ronilson_v60(estilo, tema, seed)
    if img is not None:
        return img, aviso
    img, motivo = _gerar_imagem_ia(_prompt_cenario_v59(estilo, tema, seed, 1) + _texto_clinico_v85(estilo))
    if img is None:
        print(f"[ronilson] cenario IA falhou ({motivo}); gradiente da paleta")
        img = M._gerar_fundo_gradiente(M.MARINHO, M.PETROLEO, seed)
        aviso = f"O cenario por IA falhou ({motivo}); usei o gradiente da paleta."
    return img, aviso


# ── Integração: o Ronilson passa a fazer parte da luz e da sombra da cena ────
def _limpar_borda_recorte(rgba):
    """Tira a franja clara do recorte: encolhe 1px o alpha e repinta a borda com a cor de dentro."""
    import cv2
    a = np.asarray(rgba.split()[3]).astype(np.float32) / 255.0
    rgb = np.asarray(rgba.convert("RGB")).astype(np.float32)
    a = np.clip((a - 0.10) / 0.80, 0, 1)
    nucleo = cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    num = cv2.GaussianBlur(rgb * nucleo[..., None], (0, 0), 4)
    den = cv2.GaussianBlur(nucleo, (0, 0), 4)[..., None]
    sangra = num / np.maximum(den, 1e-3)
    w = np.clip(1.0 - nucleo, 0, 1)[..., None] * (den > 0.05)
    rgb = rgb * (1 - w) + sangra * w
    a = cv2.GaussianBlur(cv2.erode(a, np.ones((3, 3), np.uint8)), (0, 0), 0.7)
    return rgb, a


def _caixa_cabeca(a_f):
    """Zona da cabeça (heurística do salto de largura dos ombros, igual à compor_pessoa)."""
    try:
        m = a_f > 0.04
        linhas = np.where(m.any(axis=1))[0]
        if len(linhas) == 0:
            return None
        larg = np.zeros(m.shape[0], dtype=np.int32)
        for r in linhas:
            cols = np.where(m[r])[0]
            larg[r] = cols.max() - cols.min()
        y_topo = int(linhas[0])
        jan = larg[y_topo: y_topo + max(10, int(_H * 0.05))]
        ref = float(np.median(jan[jan > 0])) if np.any(jan > 0) else 0.0
        y_fim = y_topo + int(_H * 0.30)
        if ref > 0:
            for r in range(y_topo, min(m.shape[0], y_topo + int(_H * 0.55))):
                if larg[r] > ref * 1.5:
                    y_fim = r + int(_H * 0.08)
                    break
        cols = np.where(m[y_topo:y_fim].any(axis=0))[0]
        if len(cols) == 0:
            return None
        return (max(0, int(cols.min()) - 25), max(0, y_topo - 15),
                min(_W, int(cols.max()) + 25), min(_H, y_fim + 25))
    except Exception as e:
        print(f"[ronilson] caixa da cabeca falhou: {e}")
        return None


def _integrar_ronilson(fundo, recorte, estilo, seed):
    """Retorna (imagem RGB, corpo_inteiro, caixa_da_cabeca)."""
    import cv2
    rgb_r, a_r = _limpar_borda_recorte(recorte)
    ys, xs = np.where(a_r > 0.04)
    if len(ys) == 0:
        raise ErroEstilo("O recorte do Ronilson veio vazio.")
    x_a, x_b, y_a, y_b = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    rgb_r, a_r = rgb_r[y_a:y_b, x_a:x_b], a_r[y_a:y_b, x_a:x_b]
    ph, pw = a_r.shape
    prop = ph / pw

    # tamanho/posição: corpo inteiro pisa no chão; busto/meio corpo é cortado pela base do card
    corpo = prop >= 2.2
    if corpo:
        alt = int(_H * 0.80)
    else:
        larg_alvo = int(_W * (0.52 if prop >= 1.35 else 0.58))
        alt = min(int(larg_alvo * prop), int(_H * 1.0))
    nw = max(1, int(alt / prop))
    rgb_s = cv2.resize(rgb_r, (nw, alt), interpolation=cv2.INTER_AREA)
    a_s = cv2.resize(a_r, (nw, alt), interpolation=cv2.INTER_AREA)
    x0 = max(int(_W * 0.42), _W - nw - int(_W * 0.03))
    y0 = int(_H * 0.975) - alt if corpo else _H - alt

    sub = np.zeros((_H, _W, 3), np.float32)
    a_f = np.zeros((_H, _W), np.float32)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    cw, ch = min(nw - sx0, _W - dx0), min(alt - sy0, _H - dy0)
    sub[dy0:dy0 + ch, dx0:dx0 + cw] = rgb_s[sy0:sy0 + ch, sx0:sx0 + cw]
    a_f[dy0:dy0 + ch, dx0:dx0 + cw] = a_s[sy0:sy0 + ch, sx0:sx0 + cw]

    # cenário com profundidade de campo
    fundo = fundo.convert("RGB").resize((_W, _H), Image.Resampling.LANCZOS)
    fundo = fundo.filter(ImageFilter.GaussianBlur(_BLUR_CENARIO.get(estilo, 2.0)))
    bg = np.asarray(fundo).astype(np.float32)

    # direção da luz: lado mais claro do cenário
    lum = bg.mean(axis=2)
    luz_x = -1.0 if lum[:, : _W // 2].mean() >= lum[:, _W // 2:].mean() * 0.95 else 1.0

    # cor/luz ambiente em volta dele
    solido = (a_f > 0.5).astype(np.uint8)
    anel = cv2.dilate(solido, np.ones((41, 41), np.uint8)) - solido
    amb = bg[anel > 0].mean(axis=0) if anel.any() else bg.reshape(-1, 3).mean(axis=0)

    # 1) ajusta cor e exposição do Ronilson à cena (sem pintar a pele)
    media = sub[solido > 0].mean(axis=0)
    ganho = (amb / max(amb.mean(), 1)) / (media / max(media.mean(), 1))
    ganho = np.clip(1 + 0.30 * (ganho - 1), 0.80, 1.20)
    expo = float(np.clip((amb.mean() + 55) / (media.mean() + 55), 0.62, 1.08))
    sub = sub * ganho * (expo ** 0.65)

    # 2) luz direcional na pessoa: lado da luz mais claro, lado oposto mais escuro
    X = np.linspace(0, 1, _W, dtype=np.float32)[None, :]
    t = np.clip((X - x0 / _W) / max(nw / _W, 1e-3), 0, 1)
    t = t if luz_x > 0 else 1 - t  # t=0 no lado da luz
    sub *= (1.06 - 0.16 * t)[..., None]
    sub *= (1.0 - 0.06 * np.linspace(0, 1, _H, dtype=np.float32))[:, None, None]

    # 3) light wrap + contorno de luz na borda
    bg_suave = cv2.GaussianBlur(bg, (0, 0), 20)
    nucleo = cv2.GaussianBlur(cv2.erode(a_f, np.ones((13, 13), np.uint8)), (0, 0), 3)
    borda = np.clip(a_f - nucleo, 0, 1)[..., None]
    sub = sub * (1 - 0.38 * borda) + bg_suave * 1.08 * 0.38 * borda
    lado = np.clip(1 - np.abs(t - 0.0) * 2.0, 0, 1)[..., None]
    rim = np.array([255, 205, 130], np.float32) * 0.5 + amb * 0.6
    sub = sub + 0.28 * borda * lado * rim * (1 - sub / 255.0)

    # 4) sombras no cenário: projetada + de contato no chão
    sil = cv2.GaussianBlur(a_f, (0, 0), 26)
    desloc = np.float32([[1, 0, -luz_x * 34], [0, 1, 14]])
    sombra = cv2.warpAffine(sil, desloc, (_W, _H))
    if corpo:
        base_y = int(y0 + alt - 4)
        fx = np.where(a_f[max(0, base_y - 40):min(_H, base_y), :].max(axis=0) > 0.3)[0]
        cx = int(fx.mean()) if len(fx) else x0 + nw // 2
        chao = np.zeros((_H, _W), np.float32)
        cv2.ellipse(chao, (cx, base_y), (int(nw * 0.62), int(_H * 0.016) + 6), 0, 0, 360, 1.0, -1)
        chao = cv2.GaussianBlur(chao, (0, 0), 14)
        sombra = np.clip(sombra + 0.9 * chao, 0, 1)
        degrade = np.clip((np.arange(_H, dtype=np.float32) - (base_y - 30)) / 160.0, 0, 1)
        bg = bg * (1 - 0.22 * degrade)[:, None, None]
    cor_sombra = amb * 0.20
    s = (0.50 * sombra)[..., None]
    bg = bg * (1 - s) + cor_sombra * s

    # 5) composição + grão único em cena e pessoa (esconde emenda de recorte)
    out = bg * (1 - a_f[..., None]) + sub * a_f[..., None]
    out += np.random.RandomState(int(seed) % 100000).normal(0, 2.4, (_H, _W, 1)).astype(np.float32)
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    img = _grade_estilo(img, "cinematic" if estilo == "cinematic" else "showcase")
    return img, corpo, _caixa_cabeca(a_f)


# ── v58: correções da integração (rosto e mãos intocados, borda limpa, sem halo) ─────
def _limpar_borda_v58(rgba):
    """Recorte mais limpo: encolhe ~2px, repinta a borda com a cor de dentro e suaviza o alpha."""
    import cv2
    a = np.asarray(rgba.split()[3]).astype(np.float32) / 255.0
    rgb = np.asarray(rgba.convert("RGB")).astype(np.float32)
    a = np.clip((a - 0.18) / 0.64, 0, 1)
    nucleo = cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    num = cv2.GaussianBlur(rgb * nucleo[..., None], (0, 0), 5)
    den = cv2.GaussianBlur(nucleo, (0, 0), 5)[..., None]
    sangra = num / np.maximum(den, 1e-3)
    w = np.clip(1.0 - nucleo, 0, 1)[..., None] * (den > 0.04)
    rgb = rgb * (1 - w) + sangra * w
    a = cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    a = cv2.GaussianBlur(a, (0, 0), 0.9)
    return rgb, a


def _zona_rosto_v58(a_f):
    """(x0, y0, x1, y1) de cabeça + pescoço: do topo da cabeça até o início dos ombros."""
    m = a_f > 0.04
    tem = m.any(axis=1)
    linhas = np.where(tem)[0]
    if len(linhas) == 0:
        return None
    esq = np.argmax(m, axis=1)
    dire = _W - 1 - np.argmax(m[:, ::-1], axis=1)
    larg = np.where(tem, dire - esq, 0)
    y_topo = int(linhas[0])
    jan = larg[y_topo: y_topo + max(10, int(_H * 0.05))]
    ref = float(np.median(jan[jan > 0])) if np.any(jan > 0) else 0.0
    y_ombro = y_topo + int(_H * 0.16)
    if ref > 0:
        for r in range(y_topo, min(_H, y_topo + int(_H * 0.40))):
            if larg[r] > ref * 1.5:
                y_ombro = r
                break
    y1 = max(y_topo + 20, y_ombro - 12)
    x0 = int(esq[y_topo:y1][tem[y_topo:y1]].min()) - 12
    x1 = int(dire[y_topo:y1][tem[y_topo:y1]].max()) + 12
    return max(0, x0), max(0, y_topo - 12), min(_W, x1), y1


# ══════════════════════════════════════════════════════════════════════════════
# v65 — COR DA ROUPA: verifica e, se preciso, RECOLORE (não "pinta")
#  • mede a cor dominante da camisa (k-means em Lab, só roupa; rosto/mãos/pele ficam de fora)
#  • decide: mantém se já combina com a paleta e contrasta com a cena; senão troca para uma
#    cor da paleta (petróleo, marinho, sálvia, branco) escolhida pelo contraste com o cenário
#  • a troca preserva a luminosidade/textura do tecido (dobras, costuras), só muda o tom
#  • o ajuste antigo (mistura de cor da cena + dessaturação) foi removido: era ele que "pintava"
# ══════════════════════════════════════════════════════════════════════════════
_PALETA_ROUPA = {
    "petroleo": (27, 121, 125),
    "marinho": (2, 64, 89),
    "salvia": (119, 153, 147),
    "branco": (244, 246, 248),
}
_PESO_ROUPA = {"petroleo": 1.0, "marinho": 0.95, "salvia": 0.8, "branco": 0.7}


def _lab_de_rgb(rgb):
    import cv2
    return cv2.cvtColor(np.array([[rgb]], np.float32) / 255.0, cv2.COLOR_RGB2LAB)[0, 0].astype(np.float32)


def _recolorir_roupa(sub, a_f, protege, amb, seed, corpo):
    """sub: (H,W,3) float 0-255 do corpo no canvas; a_f: alpha; protege: (H,W) rosto/pele.
    Retorna sub com a camisa mantida ou recolorida. Qualquer falha devolve sub intacto."""
    import cv2
    try:
        ys, xs = np.where(a_f > 0.5)
        if len(ys) < 3000:
            return sub
        y_a, y_b, x_a, x_b = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
        crop = np.clip(sub[y_a:y_b, x_a:x_b], 0, 255).astype(np.float32) / 255.0
        a_c = a_f[y_a:y_b, x_a:x_b]
        p_c = protege[y_a:y_b, x_a:x_b]
        lab = cv2.cvtColor(crop, cv2.COLOR_RGB2LAB)
        h = y_b - y_a
        livre = (a_c > 0.5) & (p_c < 0.3)

        # faixa onde está a camisa (abaixo da cabeça, acima do quadril estimado)
        topo, base = int(h * (0.18 if corpo else 0.10)), int(h * (0.52 if corpo else 0.88))
        faixa = livre.copy()
        faixa[:topo] = False
        faixa[base:] = False
        idx = np.argwhere(faixa)
        if len(idx) < 1500:
            return sub
        if len(idx) > 6000:
            idx = idx[np.random.RandomState(1).choice(len(idx), 6000, replace=False)]
        amostra = lab[idx[:, 0], idx[:, 1]].astype(np.float32)
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
        _, rot, cent = cv2.kmeans(amostra, 3, None, crit, 3, cv2.KMEANS_PP_CENTERS)
        dom = cent[int(np.argmax(np.bincount(rot.ravel(), minlength=3)))]

        # v69: a cor da camisa vem do PEITO (centro do tronco), nao do cluster mais frequente da faixa,
        # que podia ser calca/sapato (no post 3 a calca e os sapatos foram tingidos).
        if not _RECOLORIR_ROUPA:  # v70: recoloracao desligada (deixava gola/punho/barra na cor original)
            return sub
        semente = None
        try:
            rows_p = slice(int(h * 0.26), int(h * 0.40))
            cols_ok = np.where(livre[rows_p].any(axis=0))[0]
            if len(cols_ok) > 40:
                cmed = int(np.median(cols_ok))
                jan = max(20, int(0.08 * (x_b - x_a)))
                sx0, sx1 = max(0, cmed - jan), min(lab.shape[1], cmed + jan)
                am_p = lab[rows_p, sx0:sx1].reshape(-1, 3)
                ok_p = livre[rows_p, sx0:sx1].reshape(-1)
                sk_p = ((am_p[:, 1] >= 5) & (am_p[:, 1] <= 28) & (am_p[:, 2] >= 8) & (am_p[:, 2] <= 34)
                        & (am_p[:, 0] > 25) & (am_p[:, 0] < 92))
                am_p = am_p[ok_p & ~sk_p]
                if len(am_p) > 400:
                    dom = np.median(am_p, axis=0).astype(np.float32)
                    semente = (rows_p, sx0, sx1)
        except Exception as e:
            print(f"[roupa] semente do peito ignorada: {e}")

        amb_lab = _lab_de_rgb(tuple(float(v) for v in np.clip(amb, 0, 255)))
        pal_lab = {k: _lab_de_rgb(v) for k, v in _PALETA_ROUPA.items()}
        de = lambda p, q: float(np.linalg.norm(p - q))
        croma = float(np.hypot(dom[1], dom[2]))
        de_pal = min(de(dom, v) for v in pal_lab.values())
        contraste = abs(float(dom[0]) - float(amb_lab[0]))

        # 1) a cor atual já serve? (parece da paleta, ou neutra, e se destaca do cenário)
        combina = de_pal <= 24 or (croma <= 9 and 25 < dom[0] < 92)
        # Neutros claros (como a camisa branca do recorte) ainda precisam
        # acompanhar a paleta do cenário; caso contrário o colarinho e os
        # punhos ficam fora do tingimento enquanto o restante da camisa muda.
        # Só pulamos quando a roupa já tem uma cor de paleta suficientemente
        # estável e contrastada.
        if combina and contraste >= 18 and croma > 9:
            return sub

        # 2) escolhe a cor-alvo da paleta pelo contraste/separação com o cenário
        rnd = np.random.RandomState(int(seed) % 100000)
        melhor = None
        for nome, plab in pal_lab.items():
            c_l = min(abs(float(plab[0]) - float(amb_lab[0])), 50.0) / 50.0
            sep = min(de(plab, amb_lab), 60.0) / 60.0
            sc = _PESO_ROUPA[nome] * (0.6 * c_l + 0.4 * sep) + 0.08 * rnd.rand()
            if melhor is None or sc > melhor[0]:
                melhor = (sc, nome, plab)
        _, nome_alvo, alvo = melhor

        # 3) máscara da camisa: mesmo matiz (a,b) da cor dominante, tolerando sombra/luz (L); sem pele/rosto
        dab = np.hypot(lab[..., 1] - dom[1], lab[..., 2] - dom[2])
        dl = np.abs(lab[..., 0] - dom[0])
        # pele por Lab (a 5..28, b 8..34): camisa vermelha/rosa/laranja NAO e pele
        pele_lab = ((lab[..., 1] >= 5) & (lab[..., 1] <= 28) & (lab[..., 2] >= 8) & (lab[..., 2] <= 34)
                    & (lab[..., 0] > 25) & (lab[..., 0] < 92))
        # A luz quente do cenário desloca a pele no Lab. A segunda máscara
        # YCrCb cobre mãos e pescoço nessa condição, sem liberar a roupa.
        _rgb8 = np.clip(crop * 255.0, 0, 255).astype(np.uint8)
        _ycc = cv2.cvtColor(_rgb8, cv2.COLOR_RGB2YCrCb).astype(np.int16)
        _Y, _Cr, _Cb = _ycc[..., 0], _ycc[..., 1], _ycc[..., 2]
        pele_ycc = ((_Cr >= 135) & (_Cr <= 178) & (_Cb >= 72) & (_Cb <= 128)
                    & (_Y > 38) & (_Y < 245)
                    & (_rgb8[..., 0].astype(np.int16) >= _rgb8[..., 1].astype(np.int16) - 4)
                    & ((_rgb8[..., 0].astype(np.int16) - _rgb8[..., 2].astype(np.int16)) > 10))
        pele_cor = (pele_lab | pele_ycc).astype(np.uint8)
        pele_cor = cv2.dilate(pele_cor, np.ones((5, 5), np.uint8)) > 0
        # mesmo matiz com mais croma (sombras da própria camisa) também entra, se a camisa tem cor própria
        ang = np.arctan2(lab[..., 2], lab[..., 1])
        dang = np.abs(np.angle(np.exp(1j * (ang - float(np.arctan2(dom[2], dom[1]))))))
        mesmo_matiz = (np.hypot(lab[..., 1], lab[..., 2]) > 4) & (dang < 0.45) if croma >= 9 else False
        mascara = livre & (dl < 45) & (~pele_cor) & ((dab < 24) | mesmo_matiz)
        # começa nos ombros (largura do corpo salta em relação à da cabeça): nunca recolore rosto/pescoço
        larg = (a_c > 0.5).sum(axis=1).astype(np.float32)
        ref = float(np.median(larg[: max(8, int(h * 0.05))][larg[: max(8, int(h * 0.05))] > 0])) \
            if (larg[: max(8, int(h * 0.05))] > 0).any() else 0.0
        ombro = None
        if ref > 0:
            for r in range(int(h * 0.03), int(h * 0.55)):
                if larg[r] > ref * 1.45:
                    ombro = r
                    break
        mascara[: int(h * 0.02)] = False  # v66: sem corte nos ombros/quadril; a protecao de rosto/pele ja exclui o resto
        limite = int(h * (0.75 if corpo else 0.97))
        mascara[limite:] = False
        mascara = cv2.morphologyEx(mascara.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        mascara = cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        # v69: areas claras da pele (rosto/maos) pareciam camisa clara e eram recoloridas (manchas azuladas).
        # So e camisa o que NAO esta cercado de pele e pertence a um bloco continuo relevante.
        dens_pele = cv2.blur(pele_cor.astype(np.float32), (41, 41))
        mascara = np.where(dens_pele > 0.18, 0, mascara).astype(np.uint8)
        n_cc, rot_cc, st_cc, _ = cv2.connectedComponentsWithStats(mascara)
        if n_cc > 1:
            manter = np.zeros(n_cc, dtype=bool)
            if semente is not None:  # so o bloco ligado ao peito e camisa (calca/sapato/manchas ficam de fora)
                _r, _c0, _c1 = semente
                _ids = np.unique(rot_cc[_r, _c0:_c1])
                manter[_ids[_ids > 0]] = True
            if not manter.any():
                area_max = int(st_cc[1:, cv2.CC_STAT_AREA].max())
                for k in range(1, n_cc):
                    if int(st_cc[k, cv2.CC_STAT_AREA]) >= 0.06 * area_max:
                        manter[k] = True
            mascara = manter[rot_cc].astype(np.uint8)
        # v69: nunca recolorir pela metade (faixas): se a mascara cobre menos de 50% do corpo livre nas
        # linhas da camisa, mantem a cor original.
        _ys_m = np.where(mascara.any(axis=1))[0]
        if len(_ys_m):
            _r0, _r1 = int(_ys_m.min()), int(_ys_m.max()) + 1
            _cob = float(mascara[_r0:_r1].sum()) / max(float(livre[_r0:_r1].sum()), 1.0)
            if _cob < 0.50:
                print(f"[roupa] cobertura {_cob:.2f} < 0.50: mantendo a cor original")
                return sub
        corpo_px = max(int((a_c > 0.5).sum()), 1)
        frac = float(mascara.sum()) / corpo_px
        if frac < 0.04 or frac > 0.75:  # máscara implausível: não mexe
            return sub
        m = cv2.GaussianBlur(mascara.astype(np.float32), (0, 0), 1.2) * (a_c > 0.3)

        # 4) recolore preservando a luz/textura do tecido: L acompanha, a/b vão para o alvo
        novo = lab.copy()
        novo[..., 0] = np.clip(lab[..., 0] + (float(alvo[0]) - float(dom[0])) * 0.65, 4, 98)
        novo[..., 1] = float(alvo[1]) + (lab[..., 1] - float(dom[1])) * 0.35
        novo[..., 2] = float(alvo[2]) + (lab[..., 2] - float(dom[2])) * 0.35
        rec = np.clip(cv2.cvtColor(novo, cv2.COLOR_LAB2RGB), 0, 1) * 255.0
        out = sub.copy()
        out[y_a:y_b, x_a:x_b] = sub[y_a:y_b, x_a:x_b] * (1 - m[..., None]) + rec * m[..., None]
        print(f"[roupa] cor atual Lab=({dom[0]:.0f},{dom[1]:.0f},{dom[2]:.0f}) -> {nome_alvo}")
        return out
    except Exception as e:
        print(f"[roupa] recoloracao ignorada: {e}")
        return sub


def _integrar_v58(fundo, recorte, estilo, seed, reforco=1.0, corpo_forcado=None):
    """Retorna (imagem RGB, corpo_inteiro, caixa_da_cabeca, x_esquerdo_do_corpo). v99: nunca faz meio-corpo flutuar; integra com harmonizar_camadas."""
    import cv2
    rgb_r, a_r = _limpar_borda_v58(recorte)
    # Usa alpha sólido (>0.35) para localizar o recorte real e ignorar sombras fracas na base
    ys, xs = np.where(a_r > 0.35)
    if len(ys) == 0:
        ys, xs = np.where(a_r > 0.04)
    if len(ys) == 0:
        raise ErroEstilo("O recorte do Ronilson veio vazio.")
    rgb_r = rgb_r[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    a_r = a_r[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    ph, pw = a_r.shape
    prop = ph / pw

    corte_meio = False
    try:
        import integracao_v74 as _i74c
        corte_meio = _i74c.eh_corte_meio_corpo(a_r)
    except Exception:
        pass
    if corpo_forcado is False or corte_meio:
        corpo = False
    elif corpo_forcado is True:
        corpo = prop >= 2.0
    else:
        corpo = prop >= 2.30

    if corpo:
        alt = int(_H * 0.88)
    else:
        larg_alvo = int(_W * (0.52 if prop >= 1.35 else 0.56))
        alt = min(int(larg_alvo * prop), _H)
    nw = max(1, int(alt / prop))
    rgb_s = cv2.resize(rgb_r, (nw, alt), interpolation=cv2.INTER_AREA)
    a_s = cv2.resize(a_r, (nw, alt), interpolation=cv2.INTER_AREA)
    # Para meio-corpo / 3-quartos, garante alpha sólido na base para encostar rente na borda inferior (y = _H)
    if not corpo and alt >= 8:
        a_s[-6:, :] = np.where(a_s[-12:-6, :].mean(axis=0, keepdims=True) > 0.35, 1.0, a_s[-6:, :])
    x0 = max(int(_W * 0.46), _W - nw - int(_W * 0.02))
    y0 = int(_H * 0.965) - alt if corpo else (_H - alt)
    # v68: a sombra de estudio sob os sapatos (alpha parcial) aparece como "mancha": corta abaixo do ultimo pixel solido
    if corpo:
        try:
            _lin = np.where((a_s > 0.85).sum(axis=1) > 2)[0]
            if len(_lin):
                a_s[min(alt, int(_lin.max()) + 4):, :] = 0.0
        except Exception as e:
            print(f"[ronilson] limpar sombra do estudio ignorado: {e}")
    # v73: o "tablado" cinza de estudio sob os sapatos (retangulo claro) denunciava a colagem: apaga so se for neutro/liso/largo
    if corpo:
        try:
            import cenario_ronilson_v73 as _ch73b
            a_s = _ch73b.remover_piso_estudio(rgb_s, a_s)
        except Exception as e:
            print(f"[ronilson] limpeza do piso de estudio ignorada: {e}")
    # v68: foto cortada na lateral (corte reto): a lateral reta encosta na borda do card e o titulo vai para o outro lado
    lado_x = "dir"
    try:
        _c_esq, _c_dir = _corte_reto(a_s, "esq"), _corte_reto(a_s, "dir")
        _n_r = min(90, nw // 3)
        _ramp = np.ones(nw, np.float32)
        if _c_esq and not _c_dir:
            x0, lado_x = -2, "esq"
        elif _c_dir and not _c_esq:
            x0 = _W - nw + 2
        elif _c_esq and _c_dir:  # cortada nos dois lados: dissolve as duas bordas
            _ramp[:_n_r] = np.linspace(0, 1, _n_r, dtype=np.float32) ** 1.5
            _ramp[nw - _n_r:] = np.linspace(1, 0, _n_r, dtype=np.float32) ** 1.5
        a_s = a_s * _ramp[None, :]
    except Exception as e:
        print(f"[ronilson] tratar corte reto ignorado: {e}")

    sub = np.zeros((_H, _W, 3), np.float32)
    a_f = np.zeros((_H, _W), np.float32)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    cw, ch = min(nw - sx0, _W - dx0), min(alt - sy0, _H - dy0)
    sub[dy0:dy0 + ch, dx0:dx0 + cw] = rgb_s[sy0:sy0 + ch, sx0:sx0 + cw]
    a_f[dy0:dy0 + ch, dx0:dx0 + cw] = a_s[sy0:sy0 + ch, sx0:sx0 + cw]

    fundo = fundo.convert("RGB").resize((_W, _H), Image.Resampling.LANCZOS)
    fundo = fundo.filter(ImageFilter.GaussianBlur(_BLUR_CENARIO.get(estilo, 2.0)))
    bg = np.asarray(fundo).astype(np.float32)

    lum = bg.mean(axis=2)
    luz_x = -1.0 if lum[:, : _W // 2].mean() >= lum[:, _W // 2:].mean() * 0.95 else 1.0
    solido = (a_f > 0.5).astype(np.uint8)
    anel = cv2.dilate(solido, np.ones((41, 41), np.uint8)) - solido
    amb = bg[anel > 0].mean(axis=0) if anel.any() else bg.reshape(-1, 3).mean(axis=0)

    # proteção: rosto, pescoço e mãos (pele) NÃO recebem nenhum ajuste
    orig = sub.copy()
    fm = np.zeros((_H, _W), np.float32)
    zr = _zona_rosto_v58(a_f)
    if zr:
        fm[zr[1]:zr[3], zr[0]:zr[2]] = 1.0
        fm = cv2.GaussianBlur(fm, (0, 0), 5)
    ycc = cv2.cvtColor(np.clip(sub, 0, 255).astype(np.uint8), cv2.COLOR_RGB2YCrCb).astype(np.int32)
    Yc, Cr, Cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    # v66: pele por Lab (a 5..28, b 8..34): camisa vermelha/rosa/laranja NAO e pele
    _ys, _xs = np.where(a_f > 0.5)
    pele = np.zeros(a_f.shape, np.uint8)
    if len(_ys):
        _y0, _y1, _x0, _x1 = _ys.min(), _ys.max() + 1, _xs.min(), _xs.max() + 1
        _lab = cv2.cvtColor(np.clip(sub[_y0:_y1, _x0:_x1], 0, 255).astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
        _sk = ((_lab[..., 1] >= 5) & (_lab[..., 1] <= 28) & (_lab[..., 2] >= 8) & (_lab[..., 2] <= 34)
               & (_lab[..., 0] > 25) & (_lab[..., 0] < 92) & (a_f[_y0:_y1, _x0:_x1] > 0.5))
        pele[_y0:_y1, _x0:_x1] = _sk.astype(np.uint8)
        del _lab, _sk
    pele = cv2.morphologyEx(pele, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    pele = cv2.morphologyEx(pele, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    _n_c, _lab, _st, _ = cv2.connectedComponentsWithStats(pele)
    _area_corpo = max(int((a_f > 0.5).sum()), 1)
    for _k in range(1, _n_c):
        if _st[_k, cv2.CC_STAT_AREA] > 0.06 * _area_corpo:
            _comp = _lab == _k
            if not (fm[_comp] > 0.3).any():  # mancha grande fora do rosto = roupa; rosto+pescoco ficam
                pele[_comp] = 0
    del _lab
    pele = cv2.GaussianBlur(pele.astype(np.float32), (0, 0), 2)
    protege = np.clip(np.maximum(fm, pele), 0, 1) * np.clip(a_f * 1.5, 0, 1)
    protege = protege[..., None]

    # 1) roupa/corpo: a cor so muda por recoloracao consciente (v65); depois so a exposicao acompanha a cena
    sub = _recolorir_roupa(sub, a_f, protege[..., 0], amb, seed, corpo)
    media_l = float(sub[solido > 0].mean())
    expo = float(np.clip((amb.mean() + 55) / (media_l + 55), 0.82, 1.06))
    sub = sub * (expo ** 0.5)
    try:  # v73: a roupa acompanha de leve a cor do ambiente (rosto/maos seguem protegidos abaixo)
        _med_c = sub[solido > 0].mean(axis=0)
        _gc = (amb / max(float(amb.mean()), 1.0)) / (_med_c / max(float(_med_c.mean()), 1.0))
        sub = sub * np.clip(1 + 0.28 * (_gc - 1), 0.88, 1.12).astype(np.float32)
        _pf90 = min(0.20, 0.07 * reforco)
        sub = sub * (1 - _pf90) + cv2.GaussianBlur(bg, (0, 0), 20) * _pf90  # v74: luz de preenchimento do ambiente (v90: reforco)
    except Exception as e:
        print(f"[ronilson] cor do ambiente ignorada: {e}")
    try:  # v87: a roupa não pode ficar "tingida" pelo ambiente: o desvio de matiz fica limitado ao da foto original (rosto/mãos são restaurados abaixo)
        _yc, _xc = np.where(solido > 0)
        if len(_yc):
            _ya, _yb, _xa, _xb = int(_yc.min()), int(_yc.max()) + 1, int(_xc.min()), int(_xc.max()) + 1
            _s87, _o87 = sub[_ya:_yb, _xa:_xb], orig[_ya:_yb, _xa:_xb]
            _ln87 = np.maximum(_s87.mean(axis=2, keepdims=True), 1.0)
            _lo87 = np.maximum(_o87.mean(axis=2, keepdims=True), 1.0)
            _d87 = _s87 / _ln87 - _o87 / _lo87
            _k87 = np.minimum(1.0, 0.075 * reforco / np.maximum(np.abs(_d87).max(axis=2, keepdims=True), 1e-4))
            sub[_ya:_yb, _xa:_xb] = (_o87 / _lo87 + _d87 * _k87) * _ln87
            del _s87, _o87, _ln87, _lo87, _d87, _k87
    except Exception as e:
        print(f"[ronilson] limite de tingimento da roupa ignorado: {e}")

    # 2) luz direcional suave
    X = np.linspace(0, 1, _W, dtype=np.float32)[None, :]
    t = np.clip((X - x0 / _W) / max(nw / _W, 1e-3), 0, 1)
    t = t if luz_x > 0 else 1 - t
    sub *= (1.0 + 0.04 * reforco - 0.12 * reforco * t)[..., None]  # v90: reforco (1.0 = 1.04 - 0.12*t, como antes)
    sub *= (1.0 - 0.05 * np.linspace(0, 1, _H, dtype=np.float32))[:, None, None]

    # 3) light wrap e contorno de luz discretos (sem halo)
    bg_suave = cv2.GaussianBlur(bg, (0, 0), 20)
    nucleo = cv2.GaussianBlur(cv2.erode(a_f, np.ones((9, 9), np.uint8)), (0, 0), 2)
    borda = np.clip(a_f - nucleo, 0, 1)[..., None]
    _lw90 = min(0.45, 0.20 * reforco)  # v90: light wrap e contorno mais fortes quando a integração foi reprovada
    sub = sub * (1 - _lw90 * borda) + bg_suave * _lw90 * borda
    lado = np.clip(1 - t * 2.0, 0, 1)[..., None]
    rim = np.array([255, 205, 130], np.float32) * 0.5 + amb * 0.6
    sub = sub + (0.20 * reforco) * borda * lado * rim * (1 - sub / 255.0)

    # rosto/mãos: pixels originais, sem nenhum ajuste
    sub = sub * (1 - protege) + orig * protege

    try:  # v99: harmonização de camadas (nível de preto, temperatura na roupa, borda suave e contato)
        import identidade_visual_v98 as _idv98h
        sub, a_f, bg = _idv98h.harmonizar_camadas(sub, a_f, bg, protege[..., 0], corpo=corpo, lum=lum)
        sub = sub * (1 - protege) + orig * protege
    except Exception as _eharm:
        print(f"[idv98] harmonizar_camadas ignorado: {_eharm}")

    # 4) sombras: projetada curta e suave + contato no chão (sem aura em volta)
    sil = cv2.GaussianBlur(a_f, (0, 0), 14)
    desloc = np.float32([[1, 0, -luz_x * 42], [0, 1, 12]])
    sombra = cv2.warpAffine(sil, desloc, (_W, _H))
    sombra = sombra * (1 - np.clip(cv2.GaussianBlur(a_f, (0, 0), 2), 0, 1))
    sombra = sombra * (0.0 if corpo else 0.5)  # v68: sem sombra projetada "fantasma" no fundo (corpo inteiro: so contato)
    if corpo:
        chao = np.zeros((_H, _W), np.float32)
        _ys_s = np.where((a_f > 0.35).any(axis=1))[0]
        base_y = int(_ys_s.max()) if len(_ys_s) else int(y0 + alt - 4)
        banda_h = max(12, int(alt * 0.07))
        yb0 = max(0, base_y - banda_h)
        faixa = (a_f[yb0:base_y + 1] > 0.35).astype(np.uint8)
        n_f, _, st_f, cen_f = cv2.connectedComponentsWithStats(faixa)
        pes_l = [(int(cen_f[k][0]), yb0 + st_f[k, cv2.CC_STAT_TOP] + st_f[k, cv2.CC_STAT_HEIGHT],
                  int(st_f[k, cv2.CC_STAT_WIDTH])) for k in range(1, n_f) if st_f[k, cv2.CC_STAT_AREA] >= 40]
        if pes_l:  # uma sombra de contato por pe; pe levantado ganha sombra no chao logo abaixo
            y_max = max(p[1] for p in pes_l)
            for xk, ylow, wk in pes_l:
                dif = y_max - ylow
                yy_s = ylow - 2 if dif <= 10 else ylow + int(0.6 * dif) + 3
                forca = 1.0 if dif <= 10 else 0.7
                cv2.ellipse(chao, (xk, yy_s), (int(max(26, wk * 0.85)), int(_H * 0.011) + 5), 0, 0, 360, forca, -1)
        else:
            cx = x0 + nw // 2
            cv2.ellipse(chao, (cx, base_y), (int(nw * 0.4), int(_H * 0.012) + 5), 0, 0, 360, 1.0, -1)
        chao = cv2.GaussianBlur(chao, (0, 0), 10)
        sombra = np.clip(sombra + 1.5 * min(1.4, reforco) * chao, 0, 1)
        try:  # v74: sombra projetada no chao, oposta a luz da cena (antes so havia sombra de contato nos pes)
            import integracao_v74 as _i74
            sombra = np.clip(sombra + 0.9 * reforco * _i74.sombra_projetada(a_f, base_y, luz_x, lum), 0, 1)
        except Exception as e:
            print(f"[ronilson] sombra projetada ignorada: {e}")
        degrade = np.clip((np.arange(_H, dtype=np.float32) - (base_y - 30)) / 160.0, 0, 1)
        bg = bg * (1 - 0.18 * degrade)[:, None, None]
    s = (0.32 * min(1.5, reforco) * sombra)[..., None]
    bg = bg * (1 - s) + (amb * 0.20) * s

    # 5) composição; grão e correção de cor da cena NÃO entram no rosto/mãos
    out = bg * (1 - a_f[..., None]) + sub * a_f[..., None]
    sem_grao = np.clip(out, 0, 255).astype(np.uint8)
    grao = np.random.RandomState(int(seed) % 100000).normal(0, 2.4, (_H, _W, 1)).astype(np.float32)
    graduada = _grade_estilo(Image.fromarray(np.clip(out + grao, 0, 255).astype(np.uint8)),
                             "cinematic" if estilo == "cinematic" else "showcase")
    P = (protege[..., 0] * a_f)[..., None]
    final = np.asarray(graduada).astype(np.float32) * (1 - P) + sem_grao.astype(np.float32) * P
    img = Image.fromarray(np.clip(final, 0, 255).astype(np.uint8))

    # onde o corpo começa (para o título saber a largura livre)
    r0, r1 = int(_H * 0.35), int(_H * 0.92)
    cols = np.where((a_f[r0:r1] > 0.3).any(axis=0))[0]
    x_esq = int(cols.min()) if len(cols) else x0
    x_dir = int(cols.max()) if len(cols) else x0 + nw
    return img, corpo, _caixa_cabeca(a_f), x_esq, lado_x, x_dir


# ══════════════════════════════════════════════════════════════════════════════
# v59 — INTELIGÊNCIA DE CENÁRIO + integração do Ronilson
#  • valida o cenário: sem pessoas (Haar + Gemini visão), sem objetos gigantes/poluição
#  • posição escolhida pela região menos poluída; chão detectado; luz pelo centro de brilho
#  • recorte com corte reto (foto cortada): ancora a lateral na borda do card e o título
#    passa para o lado oposto
#  • cada pé recebe a própria sombra de contato (pé levantado não "flutua")
#  • borda do recorte: sem franja clara, rosto/mãos protegidos, camisa rosa não vira "pele"
# ══════════════════════════════════════════════════════════════════════════════
_EXTRA_ESCALA_CENARIO = (
    " GLOBAL COMPOSITION CHECK: keep every plant, pillow, cushion, vase and decorative object at believable real-world scale, "
    "small or medium and subordinate to the person; absolutely no oversized foreground leaves, plants, foliage, pillows or props, "
    "no macro framing and no object filling the frame. Keep the wall and floor visible, calm and proportionate."
)


def _prompt_cenario_v59(estilo, tema, seed, tentativa=0):
    p = (_prompt_cenario_ronilson(estilo, tema, seed) + _texto_clinico_v85(estilo)
         + _EXTRA_ESCALA_CENARIO)
    if tentativa > 0:
        p += (" IMPORTANT: the previous attempt contained a person or oversized elements. Make a simple, "
              "EMPTY interior/architectural scene only. No human figure of any kind, not even a silhouette, "
              "a reflection, a statue or a portrait.")
    return p


def _tem_rosto_haar(img):
    """True se achar rosto (frontal ou de perfil) no cenário."""
    try:
        import cv2
        g = cv2.equalizeHist(np.asarray(img.convert("L").resize((540, 675))))
        for nome, viz in (("haarcascade_frontalface_default.xml", 6), ("haarcascade_frontalface_alt2.xml", 5),
                          ("haarcascade_profileface.xml", 5)):
            c = cv2.CascadeClassifier(cv2.data.haarcascades + nome)
            if c.empty():
                continue
            for im in ((g, cv2.flip(g, 1)) if "profile" in nome else (g,)):
                if len(c.detectMultiScale(im, scaleFactor=1.08, minNeighbors=viz, minSize=(56, 56))):
                    return True
    except Exception as e:
        print(f"[cenario] Haar falhou: {e}")
    return False


def _gemini_tem_pessoa(img):
    """Visão do Gemini: True/False, ou None se não deu para consultar."""
    M = _m()
    chave = getattr(M, "GEMINI_API_KEY", None)
    if not chave:
        return None
    try:
        buf = io.BytesIO()
        img.convert("RGB").resize((384, 480)).save(buf, "JPEG", quality=80)
        payload = {
            "contents": [{"parts": [
                {"text": "Does this image contain any person, face, human body part, hand or human "
                         "silhouette (even blurred, dark, partial, in the background or as a portrait)? "
                         "Answer with exactly one word: SIM or NAO."},
                {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}},
            ]}],
            "generationConfig": {"temperature": 0},
        }
    except Exception as e:
        print(f"[cenario] visao Gemini (preparo) falhou: {e}")
        return None
    for modelo in ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite"):
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
                              f"?key={chave}", json=payload, timeout=20)
            if r.status_code >= 400:
                continue
            partes = r.json()["candidates"][0]["content"]["parts"]
            txt = "".join(p.get("text", "") for p in partes if not p.get("thought")).strip().upper()
            if txt.startswith("SIM"):
                return True
            if txt.startswith("NAO") or txt.startswith("NÃO"):
                return False
        except Exception as e:
            print(f"[cenario] visao Gemini {modelo}: {e}")
    return None


def _pequeno_cinza(img):
    import cv2
    g = np.asarray(img.convert("L").resize((270, 340))).astype(np.float32)
    return cv2.GaussianBlur(g, (0, 0), 3)


def _complexidade_cenario(img):
    """Desvio de luminância na região onde o corpo vai ficar: alto = poluído / objeto grande."""
    g = _pequeno_cinza(img)
    return float(g[int(340 * 0.10):, int(270 * 0.44):].std())


def _cenario_ronilson_v59(estilo, tema, seed):
    """Gera o cenário e VALIDA. Até 2 tentativas; se vier pessoa, cai no gradiente da paleta."""
    M = _m()
    t0 = time.time()
    melhor = None
    for tentativa in range(2):
        img, motivo = _gerar_imagem_ia(_prompt_cenario_v59(estilo, tema, seed + tentativa * 17, tentativa))
        if img is None:
            print(f"[cenario] IA falhou ({motivo})")
            break
        pessoa = _tem_rosto_haar(img)
        if not pessoa:
            pessoa = _gemini_tem_pessoa(img) is True
        score = _complexidade_cenario(img)
        print(f"[cenario] tentativa {tentativa + 1}: pessoa={pessoa} poluicao={score:.1f}")
        if not pessoa and score <= 55:
            return img, None
        if melhor is None or (pessoa, score) < (melhor[0], melhor[1]):
            melhor = (pessoa, score, img)
        if time.time() - t0 > 45:
            break
    if melhor is not None and not melhor[0]:
        return melhor[2], None
    aviso = ("O cenario gerado tinha pessoa ou nao pôde ser gerado; usei o gradiente da paleta."
             if melhor is not None else "O cenario por IA falhou; usei o gradiente da paleta.")
    return M._gerar_fundo_gradiente(M.MARINHO, M.PETROLEO, seed), aviso


def _linha_do_chao(bg):
    """y da transição parede/chão (maior mudança de brilho entre 55% e 95% da altura), ou None."""
    import cv2
    perfil = cv2.GaussianBlur(bg.mean(axis=2).mean(axis=1).astype(np.float32).reshape(-1, 1), (0, 0), 12).ravel()
    d = np.abs(np.diff(perfil))
    a, b = int(_H * 0.55), int(_H * 0.95)
    k = int(np.argmax(d[a:b])) + a
    return k if d[k] > 0.35 else None


def _limpar_borda_v59(rgba):
    """Borda sem franja clara: corta alpha fraco, encolhe ~3px, repinta a borda com a cor de dentro
    e trava qualquer pixel de borda mais claro que o interior vizinho."""
    import cv2
    a = np.asarray(rgba.split()[3]).astype(np.float32) / 255.0
    rgb = np.asarray(rgba.convert("RGB")).astype(np.float32)
    a = np.clip((a - 0.30) / 0.55, 0, 1)
    nucleo = cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    num = cv2.GaussianBlur(rgb * nucleo[..., None], (0, 0), 6)
    den = cv2.GaussianBlur(nucleo, (0, 0), 6)[..., None]
    sangra = num / np.maximum(den, 1e-3)
    banda = (np.clip(1.0 - nucleo, 0, 1)[..., None]) * (den > 0.03)
    rgb = rgb * (1 - banda) + sangra * banda
    rgb = np.where(banda > 0.02, np.minimum(rgb, sangra * 1.06 + 4), rgb)
    a = cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    a = cv2.GaussianBlur(a, (0, 0), 1.0)
    return rgb, a


def _corte_reto(a, lado):
    """True se a lateral do recorte tem um corte reto longo (foto cortada). lado: 'esq' ou 'dir'.
    Reto = borda praticamente constante (desvio <= 0,7px) por pelo menos 18% da altura."""
    m = a > 0.5
    tem = m.any(axis=1)
    if not tem.any():
        return False
    ph = a.shape[0]
    borda = np.argmax(m, axis=1) if lado == "esq" else (m.shape[1] - 1 - np.argmax(m[:, ::-1], axis=1))
    ref = borda[tem].min() if lado == "esq" else borda[tem].max()
    ok = tem & (np.abs(borda - ref) <= 3)
    runs, ini, falhas = [], None, 0
    for i, v in enumerate(ok):
        if v:
            if ini is None:
                ini = i
            falhas = 0
        elif ini is not None:
            falhas += 1
            if falhas > 4:
                runs.append((ini, i - falhas))
                ini, falhas = None, 0
    if ini is not None:
        runs.append((ini, len(ok) - 1 - falhas))
    for r0, r1 in runs:
        if (r1 - r0 + 1) >= 0.18 * ph and float(borda[r0:r1 + 1].std()) <= 0.7:
            return True
    return False


def _integrar_v59(fundo, recorte, estilo, seed):
    """Retorna (imagem RGB, corpo_inteiro, caixa_da_cabeca, info) com info = {lado, x_esq, x_dir}."""
    import cv2
    rgb_r, a_r = _limpar_borda_v59(recorte)
    ys, xs = np.where(a_r > 0.04)
    if len(ys) == 0:
        raise ErroEstilo("O recorte do Ronilson veio vazio.")
    rgb_r = rgb_r[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    a_r = a_r[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    ph, pw = a_r.shape
    prop = ph / pw
    corte_esq, corte_dir = _corte_reto(a_r, "esq"), _corte_reto(a_r, "dir")

    fundo = fundo.convert("RGB").resize((_W, _H), Image.Resampling.LANCZOS)
    fundo = fundo.filter(ImageFilter.GaussianBlur(_BLUR_CENARIO.get(estilo, 2.0)))
    bg = np.asarray(fundo).astype(np.float32)
    y_chao = _linha_do_chao(bg)

    corpo = prop >= 2.2
    feet_y = int(np.clip((y_chao + 0.05 * _H) if y_chao else 0.975 * _H, 0.90 * _H, 0.975 * _H))
    if corpo:
        alt = min(int(_H * 0.86), feet_y - int(_H * 0.07))
    else:
        larg_alvo = int(_W * (0.50 if prop >= 1.35 else 0.54))
        alt = min(int(larg_alvo * prop), _H)
    nw = max(1, int(alt / prop))
    rgb_s = cv2.resize(rgb_r, (nw, alt), interpolation=cv2.INTER_AREA)
    a_s = cv2.resize(a_r, (nw, alt), interpolation=cv2.INTER_AREA)
    y0 = feet_y - alt if corpo else _H - alt

    # lado: foto cortada na lateral -> a lateral reta fica ENCOSTADA na borda do card
    if corte_esq and not corte_dir:
        lado, x0 = "esq", -2
    elif corte_dir and not corte_esq:
        lado, x0 = "dir", _W - nw + 2
    elif corte_esq and corte_dir:
        lado, x0 = "dir", _W - nw + 2
    else:
        lado = "dir"
        x_max = _W - nw - int(_W * 0.02)
        x_min = min(int(_W * 0.46), x_max)
        cands = sorted(set(int(v) for v in np.linspace(x_min, x_max, 4)))
        g = _pequeno_cinza(fundo)
        melhor_c = None
        for cx in cands:
            gx0, gx1 = int(cx / _W * 270), int(min(_W, cx + nw) / _W * 270)
            gy0, gy1 = int(max(0, y0) / _H * 340), 340
            reg = g[gy0:gy1, gx0:max(gx0 + 2, gx1)]
            sc = float(reg.std()) - 0.004 * (cx - x_min)  # leve preferência pela direita
            if melhor_c is None or sc < melhor_c[0]:
                melhor_c = (sc, cx)
        x0 = melhor_c[1]

    # corte reto que NÃO ficou encostado na borda do card: dissolve a lateral (sem "quina" visível)
    rampa = np.ones(nw, np.float32)
    n_r = min(90, nw // 3)
    if lado == "dir" and corte_esq:
        rampa[:n_r] = np.linspace(0, 1, n_r, dtype=np.float32) ** 1.5
    elif lado == "esq" and corte_dir:
        rampa[nw - n_r:] = np.linspace(1, 0, n_r, dtype=np.float32) ** 1.5
    a_s = a_s * rampa[None, :]

    sub = np.zeros((_H, _W, 3), np.float32)
    a_f = np.zeros((_H, _W), np.float32)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    cw, ch = min(nw - sx0, _W - dx0), min(alt - sy0, _H - dy0)
    sub[dy0:dy0 + ch, dx0:dx0 + cw] = rgb_s[sy0:sy0 + ch, sx0:sx0 + cw]
    a_f[dy0:dy0 + ch, dx0:dx0 + cw] = a_s[sy0:sy0 + ch, sx0:sx0 + cw]

    # luz: centro de brilho do cenário em relação à pessoa
    ls = cv2.resize(bg.mean(axis=2), (54, 68), interpolation=cv2.INTER_AREA)
    pesos = np.clip(ls - np.percentile(ls, 40), 0, None) ** 2
    cx_luz = float((pesos * np.arange(54)[None, :]).sum() / max(pesos.sum(), 1e-3)) / 54 * _W
    luz_x = -1.0 if cx_luz < (x0 + nw / 2) else 1.0

    solido = (a_f > 0.5).astype(np.uint8)
    anel = cv2.dilate(solido, np.ones((41, 41), np.uint8)) - solido
    amb = bg[anel > 0].mean(axis=0) if anel.any() else bg.reshape(-1, 3).mean(axis=0)

    # proteção: rosto, pescoço e mãos NÃO recebem ajuste (borda externa de ~3px recebe tratamento)
    orig = sub.copy()
    fm = np.zeros((_H, _W), np.float32)
    zr = _zona_rosto_v58(a_f)
    if zr:
        zr = (zr[0], zr[1], zr[2], zr[1] + int((zr[3] - zr[1]) * 0.88))  # só a cabeça; o pescoço entra pela máscara de pele
        fm[zr[1]:zr[3], zr[0]:zr[2]] = 1.0
        fm = cv2.GaussianBlur(fm, (0, 0), 5)
    ycc = cv2.cvtColor(np.clip(sub, 0, 255).astype(np.uint8), cv2.COLOR_RGB2YCrCb).astype(np.int32)
    Yc, Cr, Cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    R, G, B = sub[..., 0], sub[..., 1], sub[..., 2]
    pele = ((Cr >= 135) & (Cr <= 173) & (Cb >= 77) & (Cb <= 120) & (Yc > 45) & (Yc < 235)
            & (R > G) & (G >= B - 3) & ((R - B) > 18) & (a_f > 0.5)).astype(np.uint8)
    pele = cv2.morphologyEx(pele, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    pele = cv2.morphologyEx(pele, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n_c, lab, st, _ = cv2.connectedComponentsWithStats(pele)
    area_corpo = max(int(solido.sum()), 1)
    for k in range(1, n_c):
        if st[k, cv2.CC_STAT_AREA] > 0.06 * area_corpo:  # mancha grande = roupa, não pele
            pele[lab == k] = 0
    pele = cv2.GaussianBlur(pele.astype(np.float32), (0, 0), 2)
    nucleo_f = cv2.GaussianBlur(cv2.erode(a_f, np.ones((7, 7), np.uint8)), (0, 0), 1.5)
    protege = (np.clip(np.maximum(fm, pele), 0, 1) * np.clip(nucleo_f * 1.4, 0, 1))[..., None]

    # 1) roupa/corpo: cor e exposição da cena + nível de preto do ambiente
    media = sub[solido > 0].mean(axis=0)
    ganho = (amb / max(amb.mean(), 1)) / (media / max(media.mean(), 1))
    ganho = np.clip(1 + 0.42 * (ganho - 1), 0.78, 1.22)
    expo = float(np.clip((amb.mean() + 55) / (media.mean() + 55), 0.58, 1.08))
    sub = sub * ganho * (expo ** 0.85)
    cinza = sub.mean(axis=2, keepdims=True)
    sat = (sub.max(axis=2, keepdims=True) - sub.min(axis=2, keepdims=True)) / (sub.max(axis=2, keepdims=True) + 1.0)
    sub = sub * (1 - 0.22 * np.clip(sat - 0.22, 0, 1)) + cinza * (0.22 * np.clip(sat - 0.22, 0, 1))
    bg_suave = cv2.GaussianBlur(bg, (0, 0), 20)
    sub = sub * 0.94 + bg_suave * 0.06

    # 2) luz direcional suave
    X = np.linspace(0, 1, _W, dtype=np.float32)[None, :]
    t = np.clip((X - x0 / _W) / max(nw / _W, 1e-3), 0, 1)
    t = t if luz_x > 0 else 1 - t
    sub *= (1.04 - 0.12 * t)[..., None]
    sub *= (1.0 - 0.05 * np.linspace(0, 1, _H, dtype=np.float32))[:, None, None]

    # 3) borda: absorve a cor do cenário (mais forte nos 2px externos) + contorno de luz discreto
    n4 = cv2.GaussianBlur(cv2.erode(a_f, np.ones((9, 9), np.uint8)), (0, 0), 2)
    n2 = cv2.GaussianBlur(cv2.erode(a_f, np.ones((5, 5), np.uint8)), (0, 0), 1)
    b4 = np.clip(a_f - n4, 0, 1)[..., None]
    b2 = np.clip(a_f - n2, 0, 1)[..., None]
    s_e = np.clip(0.20 * b4 + 0.32 * b2, 0, 0.55)
    sub = sub * (1 - s_e) + bg_suave * s_e
    lado_luz = np.clip(1 - t * 2.0, 0, 1)[..., None]
    rim = np.array([255, 205, 130], np.float32) * 0.5 + amb * 0.6
    sub = sub + 0.12 * b4 * lado_luz * rim * (1 - sub / 255.0)

    sub = sub * (1 - protege) + orig * protege  # rosto/mãos: pixels originais

    # 4) sombras: projetada curta e suave + contato POR PÉ
    sil = cv2.GaussianBlur(a_f, (0, 0), 14)
    desloc = np.float32([[1, 0, -luz_x * 42], [0, 1, 12]])
    sombra = cv2.warpAffine(sil, desloc, (_W, _H))
    sombra = sombra * (1 - np.clip(cv2.GaussianBlur(a_f, (0, 0), 2), 0, 1))
    if corpo:
        chao = np.zeros((_H, _W), np.float32)
        banda_h = max(12, int(alt * 0.07))
        yb0 = max(0, y0 + alt - banda_h)
        faixa = (a_f[yb0:y0 + alt] > 0.35).astype(np.uint8)
        n_f, _, st_f, cen_f = cv2.connectedComponentsWithStats(faixa)
        pes = [(int(cen_f[k][0]), yb0 + st_f[k, cv2.CC_STAT_TOP] + st_f[k, cv2.CC_STAT_HEIGHT],
                int(st_f[k, cv2.CC_STAT_WIDTH])) for k in range(1, n_f) if st_f[k, cv2.CC_STAT_AREA] >= 40]
        if pes:
            y_max = max(p[1] for p in pes)
            for xk, ylow, wk in pes:
                dif = y_max - ylow
                yy_s = ylow - 2 if dif <= 10 else ylow + int(0.6 * dif) + 3  # pé levantado: sombra no chão abaixo
                forca = 1.0 if dif <= 10 else 0.65
                cv2.ellipse(chao, (xk, yy_s), (int(max(24, wk * 0.8)), int(_H * 0.011) + 4), 0, 0, 360, forca, -1)
        else:
            cv2.ellipse(chao, (x0 + nw // 2, y0 + alt - 4), (int(nw * 0.4), int(_H * 0.012) + 4), 0, 0, 360, 1.0, -1)
        chao = cv2.GaussianBlur(chao, (0, 0), 10)
        sombra = np.clip(sombra + 0.8 * chao, 0, 1)
        degrade = np.clip((np.arange(_H, dtype=np.float32) - (y0 + alt - 30)) / 160.0, 0, 1)
        bg = bg * (1 - 0.16 * degrade)[:, None, None]
    s = (0.32 * sombra)[..., None]
    bg = bg * (1 - s) + (amb * 0.20) * s

    # 5) composição; grão e correção de cor da cena NÃO entram no rosto/mãos
    out = bg * (1 - a_f[..., None]) + sub * a_f[..., None]
    sem_grao = np.clip(out, 0, 255).astype(np.uint8)
    grao = np.random.RandomState(int(seed) % 100000).normal(0, 2.4, (_H, _W, 1)).astype(np.float32)
    graduada = _grade_estilo(Image.fromarray(np.clip(out + grao, 0, 255).astype(np.uint8)),
                             "cinematic" if estilo == "cinematic" else "showcase")
    P = (protege[..., 0] * a_f)[..., None]
    final = np.asarray(graduada).astype(np.float32) * (1 - P) + sem_grao.astype(np.float32) * P
    img = Image.fromarray(np.clip(final, 0, 255).astype(np.uint8))

    r0, r1 = int(_H * 0.35), int(_H * 0.92)
    cols = np.where((a_f[r0:r1] > 0.3).any(axis=0))[0]
    info = {"lado": lado,
            "x_esq": int(cols.min()) if len(cols) else x0,
            "x_dir": int(cols.max()) if len(cols) else x0 + nw}
    return img, corpo, _caixa_cabeca(a_f), info


# ══════════════════════════════════════════════════════════════════════════════
# v60 — VERSÃO LEVE do "Com Ronilson" (corrige 503/429/502 do v59)
#  • memória: recorte reduzido ANTES da limpeza + trabalho só na região do corpo (ROI)
#  • Cloudinary Admin API: pasta lembrada, cache (inclusive "vazio") e limite de chamadas
#  • Gemini: no máx. 2 gerações e só se vier pessoa; visão com 1 modelo e timeout curto
# ══════════════════════════════════════════════════════════════════════════════
def _listar_recortes_ronilson_v60():
    """Lista recortes da pasta ronilson_sem_fundo com cache de 10 min (e 90s se vier vazio/erro)."""
    import cloudinary.api
    M = _m()
    c = _cache_recortes
    agora = time.time()
    if c["lista"] and agora - c["t"] < 600:
        return c["lista"]
    if c.get("neg") and agora - c["neg"] < 90:
        return c["lista"]

    def _ok(r):
        pid = r.get("public_id", "")
        return (M.CLOUDINARY_POSTS not in pid and M.CLOUDINARY_PREVIEW not in pid
                and (r.get("format") or "png").lower() in ("png", "webp", "avif", "tiff", "tif"))

    def _limitado(e):
        t = str(e).lower()
        return "rate limit" in t or "420" in t or "429" in t

    achados, chamadas = [], 0
    prefixos = ([c["prefixo"]] if c.get("prefixo") else []) + \
               [p for p in _PREFIXOS_SEM_FUNDO if p != c.get("prefixo")]
    for pref in prefixos:
        cursor = None
        for _ in range(3):
            kw = dict(type="upload", prefix=pref + "/", max_results=100)
            if cursor:
                kw["next_cursor"] = cursor
            chamadas += 1
            try:
                res = cloudinary.api.resources(**kw)
            except Exception as e:
                print(f"[ronilson] '{pref}': {e}")
                if _limitado(e):
                    c["neg"] = agora
                    return c["lista"]
                break
            achados += [r for r in res.get("resources", []) if _ok(r)]
            cursor = res.get("next_cursor")
            if not cursor:
                break
        if achados:
            c["prefixo"] = pref
            print(f"[ronilson] {len(achados)} recortes em '{pref}' ({chamadas} chamadas)")
            break
        if chamadas >= 8:
            break

    if not achados and chamadas < 8:  # varredura geral, curta
        cursor = None
        for _ in range(3):
            kw = dict(type="upload", max_results=500)
            if cursor:
                kw["next_cursor"] = cursor
            try:
                res = cloudinary.api.resources(**kw)
            except Exception as e:
                print(f"[ronilson] varredura geral: {e}")
                break
            achados += [r for r in res.get("resources", [])
                        if _ok(r) and "sem_fundo" in r.get("public_id", "").lower().replace(" ", "_")]
            cursor = res.get("next_cursor")
            if not cursor:
                break

    if achados:
        c.update(t=time.time(), lista=achados, neg=0.0)
    else:
        c["neg"] = agora
    return achados or c["lista"]


def _carregar_recorte_ronilson_v60():
    """Sorteia (baralho) um recorte e baixa já reduzido pelo Cloudinary (leve). Retorna (RGBA, public_id)."""
    M = _m()
    recursos = _listar_recortes_ronilson_v60()
    if not recursos:
        raise ErroEstilo("Nao encontrei imagens na pasta ronilson_sem_fundo do Cloudinary "
                         "(PNG/WebP com transparencia). Tente de novo em instantes.")
    r = M._proxima_foto_baralho("ronilson_sem_fundo", recursos)
    url, pid = r.get("secure_url"), r.get("public_id", "")
    resp = None
    if "/upload/" in (url or ""):
        try:  # versão reduzida (mantém o alpha); se a conta bloquear transformações, usa o original
            resp = requests.get(url.replace("/upload/", "/upload/c_limit,w_1400,h_1800/", 1), timeout=30)
            if resp.status_code >= 400:
                resp = None
        except Exception as e:
            print(f"[ronilson] versao reduzida falhou: {e}")
    if resp is None:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
    img = Image.open(io.BytesIO(resp.content))
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
    else:
        raise ErroEstilo(f"A imagem {pid} nao tem transparencia (fundo removido).")
    lado = max(img.size)
    if lado > 1600:
        f = 1600 / lado
        img = img.resize((int(img.width * f), int(img.height * f)), Image.Resampling.LANCZOS)
    print(f"[ronilson] recorte: {pid} {img.size}")
    return img, pid


def _gemini_tem_pessoa_v60(img):
    """Visão do Gemini com 1 modelo e timeout curto: True/False, ou None se não deu para consultar."""
    M = _m()
    chave = getattr(M, "GEMINI_API_KEY", None)
    if not chave:
        return None
    try:
        buf = io.BytesIO()
        img.convert("RGB").resize((320, 400)).save(buf, "JPEG", quality=75)
        payload = {
            "contents": [{"parts": [
                {"text": "Does this image contain any person, face, human body part, hand or human "
                         "silhouette (even blurred, dark, partial, in the background or as a portrait)? "
                         "Answer with exactly one word: SIM or NAO."},
                {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}},
            ]}],
            "generationConfig": {"temperature": 0},
        }
        r = requests.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
                          f"?key={chave}", json=payload, timeout=12)
        if r.status_code >= 400:
            return None
        partes = r.json()["candidates"][0]["content"]["parts"]
        txt = "".join(p.get("text", "") for p in partes if not p.get("thought")).strip().upper()
        if txt.startswith("SIM"):
            return True
        if txt.startswith("NAO") or txt.startswith("NÃO"):
            return False
    except Exception as e:
        print(f"[cenario] visao Gemini: {e}")
    return None


def _gemini_revisa_cenario_v95(img):
    """Revisa o cenário antes da integração; False rejeita a imagem, None significa serviço indisponível."""
    M = _m()
    chave = getattr(M, "GEMINI_API_KEY", None)
    if not chave:
        return None
    try:
        buf = io.BytesIO()
        img.convert("RGB").resize((384, 480)).save(buf, "JPEG", quality=78)
        pergunta = (
            "You are a strict composition checker for a 4:5 psychology Instagram post. Inspect ONLY the empty "
            "background image before a person and headline are added. Return ONLY JSON with integer scores 0-10: "
            "{\"escala_objetos\":n,\"luz\":n,\"area_titulo\":n,\"calma_profissional\":n,\"ok\":true_or_false}. "
            "escala_objetos is below 7 if any plant, leaf, pillow, vase or decorative object is oversized, macro, "
            "in the foreground, or larger than a normal small/medium prop for an adult. luz is below 7 for blown "
            "window glare, harsh sun rays or dramatic overexposure. area_titulo is below 7 if the LEFT 45 percent "
            "has foliage, objects, bright rays or busy detail. ok is true ONLY when every score is 7 or higher."
        )
        payload = {"contents": [{"parts": [
            {"text": pergunta},
            {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}},
        ]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}
        r = requests.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
                          f"?key={chave}", json=payload, timeout=14)
        if r.status_code >= 400:
            return None
        partes = r.json()["candidates"][0]["content"]["parts"]
        txt = "".join(p.get("text", "") for p in partes if not p.get("thought"))
        i, j = txt.find("{"), txt.rfind("}")
        d = json.loads(txt[i:j + 1]) if i >= 0 and j > i else {}
        notas = [float(d.get(k, 0)) for k in ("escala_objetos", "luz", "area_titulo", "calma_profissional")]
        ok = bool(d.get("ok")) and min(notas) >= 7
        print(f"[cenario] revisão visual v95: notas={[round(n, 1) for n in notas]} ok={ok}")
        return ok
    except Exception as e:
        print(f"[cenario] revisão visual ignorada: {type(e).__name__}: {e}")
        return None


def _gemini_inspecionar_cenario(img):
    """Chamada única de visão no cenário vazio: detecta pessoa + escala + luz + espaço de título + identidade AlvoreSer.
    Retorna (tem_pessoa: bool, visual_ok: bool|None)."""
    M = _m()
    chave = getattr(M, "GEMINI_API_KEY", None)
    if not chave:
        return False, None
    try:
        buf = io.BytesIO()
        img.convert("RGB").resize((384, 480)).save(buf, "JPEG", quality=78)
        pergunta = (
            "Inspect ONLY this empty background image (before a person and headline are added) for AlvoreSer, "
            "a Brazilian psychology clinic (dawn warmth, soft natural daylight, sage/beige/teal/navy/solar-orange harmony). "
            "Return ONLY JSON: {\"tem_pessoa\":true_or_false,\"escala_objetos\":n,\"luz\":n,\"area_titulo\":n,"
            "\"identidade_idv\":n,\"ok\":true_or_false} (scores 0-10). "
            "tem_pessoa is true if ANY person, face, body part, hand or human silhouette appears. "
            "escala_objetos < 7 if any plant, leaf, pillow or prop is oversized or fills the foreground. "
            "luz < 7 for bright lamps, glowing rectangles, blown glare behind the right side or harsh rays. "
            "area_titulo < 7 if the LEFT 45% has clutter/foliage/glare. "
            "identidade_idv < 7 if neon, hospital-cold, spooky, or plastic CGI. "
            "ok is true ONLY when tem_pessoa is false and all scores >= 7."
        )
        payload = {"contents": [{"parts": [
            {"text": pergunta},
            {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}},
        ]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}
        r = requests.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
                          f"?key={chave}", json=payload, timeout=14)
        if r.status_code >= 400:
            return False, None
        partes = r.json()["candidates"][0]["content"]["parts"]
        txt = "".join(p.get("text", "") for p in partes if not p.get("thought"))
        i, j = txt.find("{"), txt.rfind("}")
        d = json.loads(txt[i:j + 1]) if i >= 0 and j > i else {}
        tem_p = bool(d.get("tem_pessoa"))
        notas = [float(d.get(k, 0)) for k in ("escala_objetos", "luz", "area_titulo", "identidade_idv")]
        ok = (not tem_p) and bool(d.get("ok")) and min(notas) >= 7
        print(f"[cenario] inspeção única: tem_pessoa={tem_p} notas={[round(n, 1) for n in notas]} ok={ok}")
        return tem_p, ok
    except Exception as e:
        print(f"[cenario] inspeção única ignorada: {type(e).__name__}: {e}")
        return False, None


def _cenario_ronilson_v60(estilo, tema, seed):
    """Cenário validado com o MÍNIMO de chamadas: refaz (1x) só se vier pessoa ou reprovação visual/IDV."""
    M = _m()
    t0 = time.time()
    melhor = None
    for tentativa in range(2):
        if tentativa > 0 and time.time() - t0 > 25:
            break
        img, motivo = _gerar_imagem_ia(_prompt_cenario_v59(estilo, tema, seed + tentativa * 17, tentativa))
        if img is None:
            print(f"[cenario] IA falhou ({motivo})")
            break
        pessoa = _tem_rosto_haar(img)
        visual_ok = None
        if not pessoa:
            pessoa, visual_ok = _gemini_inspecionar_cenario(img)
        score = _complexidade_cenario(img)
        if score > 70:
            visual_ok = False
        print(f"[cenario] tentativa {tentativa + 1}: pessoa={pessoa} poluicao={score:.1f} visual={visual_ok}")
        if not pessoa and score <= 70 and visual_ok is not False:
            return img, None
        if visual_ok is None and not pessoa and (melhor is None or score < melhor[1]):
            melhor = (pessoa, score, img)
    if melhor is not None and not melhor[0]:
        return melhor[2], None
    aviso = ("O cenario gerado tinha pessoa; usei o gradiente da paleta." if melhor is not None
             else "O cenario por IA falhou; usei o gradiente da paleta.")
    return M._gerar_fundo_gradiente(M.MARINHO, M.PETROLEO, seed), aviso


def _linha_do_chao_v60(g):
    """y da transição parede/chão a partir da luminância 2D (H,W), ou None."""
    import cv2
    perfil = cv2.GaussianBlur(g.mean(axis=1).astype(np.float32).reshape(-1, 1), (0, 0), 12).ravel()
    d = np.abs(np.diff(perfil))
    a, b = int(_H * 0.55), int(_H * 0.95)
    k = int(np.argmax(d[a:b])) + a
    return k if d[k] > 0.35 else None


def _zona_rosto_roi(a_f):
    """(x0, y0, x1, y1) de cabeça+pescoço em coordenadas da ROI (usa a forma do array)."""
    Hr, Wr = a_f.shape
    m = a_f > 0.04
    tem = m.any(axis=1)
    linhas = np.where(tem)[0]
    if len(linhas) == 0:
        return None
    esq = np.argmax(m, axis=1)
    dire = Wr - 1 - np.argmax(m[:, ::-1], axis=1)
    larg = np.where(tem, dire - esq, 0)
    y_topo = int(linhas[0])
    jan = larg[y_topo: y_topo + max(10, int(_H * 0.05))]
    ref = float(np.median(jan[jan > 0])) if np.any(jan > 0) else 0.0
    y_ombro = y_topo + int(_H * 0.16)
    if ref > 0:
        for r in range(y_topo, min(Hr, y_topo + int(_H * 0.40))):
            if larg[r] > ref * 1.5:
                y_ombro = r
                break
    y1 = max(y_topo + 20, y_ombro - 12)
    y1 = y_topo + int((y1 - y_topo) * 0.88)  # só a cabeça; o pescoço entra pela máscara de pele
    x0 = int(esq[y_topo:y1][tem[y_topo:y1]].min()) - 12
    x1 = int(dire[y_topo:y1][tem[y_topo:y1]].max()) + 12
    return max(0, x0), max(0, y_topo - 12), min(Wr, x1), min(Hr, y1)


def _integrar_v60(fundo, recorte, estilo, seed):
    """Mesma integração da v59, porém leve: reduz o recorte antes de limpar e processa só a ROI.
    Retorna (imagem RGB, corpo_inteiro, caixa_da_cabeca, info) com info = {lado, x_esq, x_dir}."""
    import cv2
    a_raw = np.asarray(recorte.split()[3])
    ys, xs = np.where(a_raw > 10)
    if len(ys) == 0:
        raise ErroEstilo("O recorte do Ronilson veio vazio.")
    recorte = recorte.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    del a_raw, ys, xs
    pw0, ph0 = recorte.size
    prop = ph0 / pw0

    fundo = fundo.convert("RGB").resize((_W, _H), Image.Resampling.LANCZOS)
    fundo = fundo.filter(ImageFilter.GaussianBlur(_BLUR_CENARIO.get(estilo, 2.0)))
    gray = np.asarray(fundo.convert("L"), dtype=np.float32)
    y_chao = _linha_do_chao_v60(gray)

    corpo = prop >= 2.2
    feet_y = int(np.clip((y_chao + 0.05 * _H) if y_chao else 0.975 * _H, 0.90 * _H, 0.975 * _H))
    if corpo:
        alt = min(int(_H * 0.86), feet_y - int(_H * 0.07))
    else:
        larg_alvo = int(_W * (0.50 if prop >= 1.35 else 0.54))
        alt = min(int(larg_alvo * prop), _H)
    nw = max(1, int(alt / prop))
    y0 = feet_y - alt if corpo else _H - alt

    # reduz (com alpha pré-multiplicado) e só então limpa a borda: arrays já no tamanho final
    pes = recorte.convert("RGBa").resize((nw, alt), Image.Resampling.LANCZOS).convert("RGBA")
    del recorte
    rgb_s, a_s = _limpar_borda_v59(pes)
    del pes
    corte_esq, corte_dir = _corte_reto(a_s, "esq"), _corte_reto(a_s, "dir")

    if corte_esq and not corte_dir:
        lado, x0 = "esq", -2
    elif corte_dir and not corte_esq:
        lado, x0 = "dir", _W - nw + 2
    elif corte_esq and corte_dir:
        lado, x0 = "dir", _W - nw + 2
    else:
        lado = "dir"
        x_max = _W - nw - int(_W * 0.02)
        x_min = min(int(_W * 0.46), x_max)
        cands = sorted(set(int(v) for v in np.linspace(x_min, x_max, 4)))
        g = _pequeno_cinza(fundo)
        melhor_c = None
        for cx in cands:
            gx0, gx1 = int(cx / _W * 270), int(min(_W, cx + nw) / _W * 270)
            gy0 = int(max(0, y0) / _H * 340)
            reg = g[gy0:340, gx0:max(gx0 + 2, gx1)]
            sc = float(reg.std()) - 0.004 * (cx - x_min)
            if melhor_c is None or sc < melhor_c[0]:
                melhor_c = (sc, cx)
        x0 = melhor_c[1]

    rampa = np.ones(nw, np.float32)
    n_r = min(90, nw // 3)
    if lado == "dir" and corte_esq:
        rampa[:n_r] = np.linspace(0, 1, n_r, dtype=np.float32) ** 1.5
    elif lado == "esq" and corte_dir:
        rampa[nw - n_r:] = np.linspace(1, 0, n_r, dtype=np.float32) ** 1.5
    a_s = a_s * rampa[None, :]

    # ROI = corpo + 100px de margem (sombras e brilho de borda)
    pad = 100
    rx0, rx1 = max(0, x0 - pad), min(_W, x0 + nw + pad)
    ry0, ry1 = max(0, y0 - pad), min(_H, y0 + alt + pad)
    Wr, Hr = rx1 - rx0, ry1 - ry0
    ox, oy = x0 - rx0, y0 - ry0
    sub = np.zeros((Hr, Wr, 3), np.float32)
    a_f = np.zeros((Hr, Wr), np.float32)
    sx0, sy0 = max(0, -ox), max(0, -oy)
    dx0, dy0 = max(0, ox), max(0, oy)
    cw, ch = min(nw - sx0, Wr - dx0), min(alt - sy0, Hr - dy0)
    sub[dy0:dy0 + ch, dx0:dx0 + cw] = rgb_s[sy0:sy0 + ch, sx0:sx0 + cw]
    a_f[dy0:dy0 + ch, dx0:dx0 + cw] = a_s[sy0:sy0 + ch, sx0:sx0 + cw]
    del rgb_s, a_s

    base = np.array(fundo, dtype=np.uint8)  # cópia gravável do cenário (4MB)
    bg = base[ry0:ry1, rx0:rx1].astype(np.float32)

    ls = cv2.resize(gray, (54, 68), interpolation=cv2.INTER_AREA)
    pesos = np.clip(ls - np.percentile(ls, 40), 0, None) ** 2
    cx_luz = float((pesos * np.arange(54)[None, :]).sum() / max(pesos.sum(), 1e-3)) / 54 * _W
    luz_x = -1.0 if cx_luz < (x0 + nw / 2) else 1.0
    del gray, ls, pesos

    solido = (a_f > 0.5).astype(np.uint8)
    anel = cv2.dilate(solido, np.ones((41, 41), np.uint8)) - solido
    amb = bg[anel > 0].mean(axis=0) if anel.any() else bg.reshape(-1, 3).mean(axis=0)
    del anel

    # proteção: rosto, pescoço e mãos NÃO recebem ajuste
    orig = sub.copy()
    fm = np.zeros((Hr, Wr), np.float32)
    zr = _zona_rosto_roi(a_f)
    if zr:
        fm[zr[1]:zr[3], zr[0]:zr[2]] = 1.0
        fm = cv2.GaussianBlur(fm, (0, 0), 5)
    ycc = cv2.cvtColor(np.clip(sub, 0, 255).astype(np.uint8), cv2.COLOR_RGB2YCrCb)
    Yc, Cr, Cb = ycc[..., 0].astype(np.int16), ycc[..., 1].astype(np.int16), ycc[..., 2].astype(np.int16)
    del ycc
    R, G, B = sub[..., 0], sub[..., 1], sub[..., 2]
    pele = ((Cr >= 135) & (Cr <= 173) & (Cb >= 77) & (Cb <= 120) & (Yc > 45) & (Yc < 235)
            & (R > G) & (G >= B - 3) & ((R - B) > 18) & (a_f > 0.5)).astype(np.uint8)
    del Yc, Cr, Cb
    pele = cv2.morphologyEx(pele, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    pele = cv2.morphologyEx(pele, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n_c, lab, st, _ = cv2.connectedComponentsWithStats(pele)
    area_corpo = max(int(solido.sum()), 1)
    for k in range(1, n_c):
        if st[k, cv2.CC_STAT_AREA] > 0.06 * area_corpo:
            comp = lab == k
            if not (fm[comp] > 0.3).any():  # mancha grande fora do rosto = roupa; rosto+pescoço ficam
                pele[comp] = 0
    del lab
    pele = cv2.GaussianBlur(pele.astype(np.float32), (0, 0), 2)
    nucleo_f = cv2.GaussianBlur(cv2.erode(a_f, np.ones((7, 7), np.uint8)), (0, 0), 1.5)
    protege = (np.clip(np.maximum(fm, pele), 0, 1) * np.clip(nucleo_f * 1.4, 0, 1))[..., None]
    del fm, pele, nucleo_f

    # 1) roupa/corpo: cor e exposição da cena + nível de preto
    media = sub[solido > 0].mean(axis=0)
    ganho = (amb / max(amb.mean(), 1)) / (media / max(media.mean(), 1))
    ganho = np.clip(1 + 0.42 * (ganho - 1), 0.78, 1.22)
    expo = float(np.clip((amb.mean() + 55) / (media.mean() + 55), 0.58, 1.08))
    sub *= (ganho * (expo ** 0.85)).astype(np.float32)
    cinza = sub.mean(axis=2, keepdims=True)
    mx, mn = sub.max(axis=2, keepdims=True), sub.min(axis=2, keepdims=True)
    k_sat = 0.22 * np.clip((mx - mn) / (mx + 1.0) - 0.22, 0, 1)
    sub = sub * (1 - k_sat) + cinza * k_sat
    del cinza, mx, mn, k_sat
    bg_suave = cv2.GaussianBlur(bg, (0, 0), 20)
    sub = sub * 0.94 + bg_suave * 0.06

    # 2) luz direcional suave
    t = np.clip((np.arange(Wr, dtype=np.float32)[None, :] - ox) / max(nw, 1), 0, 1)
    t = t if luz_x > 0 else 1 - t
    sub *= (1.04 - 0.12 * t)[..., None]
    sub *= (1.0 - 0.05 * (np.arange(ry0, ry1, dtype=np.float32) / (_H - 1)))[:, None, None]

    # 3) borda: absorve a cor do cenário + contorno de luz discreto
    n4 = cv2.GaussianBlur(cv2.erode(a_f, np.ones((9, 9), np.uint8)), (0, 0), 2)
    n2 = cv2.GaussianBlur(cv2.erode(a_f, np.ones((5, 5), np.uint8)), (0, 0), 1)
    b4 = np.clip(a_f - n4, 0, 1)[..., None]
    b2 = np.clip(a_f - n2, 0, 1)[..., None]
    s_e = np.clip(0.20 * b4 + 0.32 * b2, 0, 0.55)
    sub = sub * (1 - s_e) + bg_suave * s_e
    lado_luz = np.clip(1 - t * 2.0, 0, 1)[..., None]
    rim = np.array([255, 205, 130], np.float32) * 0.5 + amb * 0.6
    sub = sub + 0.12 * b4 * lado_luz * rim * (1 - sub / 255.0)
    del n4, n2, b4, b2, s_e, bg_suave
    sub = sub * (1 - protege) + orig * protege
    del orig

    # 4) sombras: projetada curta + contato POR PÉ
    sil = cv2.GaussianBlur(a_f, (0, 0), 14)
    sombra = cv2.warpAffine(sil, np.float32([[1, 0, -luz_x * 42], [0, 1, 12]]), (Wr, Hr))
    sombra = sombra * (1 - np.clip(cv2.GaussianBlur(a_f, (0, 0), 2), 0, 1))
    del sil
    if corpo:
        chao = np.zeros((Hr, Wr), np.float32)
        base_y = oy + alt
        banda_h = max(12, int(alt * 0.07))
        yb0 = max(0, base_y - banda_h)
        faixa = (a_f[yb0:min(Hr, base_y)] > 0.35).astype(np.uint8)
        n_f, _, st_f, cen_f = cv2.connectedComponentsWithStats(faixa)
        pes_l = [(int(cen_f[k][0]), yb0 + st_f[k, cv2.CC_STAT_TOP] + st_f[k, cv2.CC_STAT_HEIGHT],
                  int(st_f[k, cv2.CC_STAT_WIDTH])) for k in range(1, n_f) if st_f[k, cv2.CC_STAT_AREA] >= 40]
        if pes_l:
            y_max = max(p[1] for p in pes_l)
            for xk, ylow, wk in pes_l:
                dif = y_max - ylow
                yy_s = ylow - 2 if dif <= 10 else ylow + int(0.6 * dif) + 3
                forca = 1.0 if dif <= 10 else 0.65
                cv2.ellipse(chao, (xk, yy_s), (int(max(24, wk * 0.8)), int(_H * 0.011) + 4), 0, 0, 360, forca, -1)
        else:
            cv2.ellipse(chao, (ox + nw // 2, base_y - 4), (int(nw * 0.4), int(_H * 0.012) + 4), 0, 0, 360, 1.0, -1)
        chao = cv2.GaussianBlur(chao, (0, 0), 10)
        sombra = np.clip(sombra + 0.8 * chao, 0, 1)
        degrade = np.clip((np.arange(Hr, dtype=np.float32) - (base_y - 30)) / 160.0, 0, 1)
        bg = bg * (1 - 0.16 * degrade)[:, None, None]
        del chao, degrade
    s = (0.32 * sombra)[..., None]
    bg = bg * (1 - s) + (amb * 0.20) * s
    del sombra, s

    # 5) composição na ROI; grão e correção de cor da cena NÃO entram no rosto/mãos
    out = bg * (1 - a_f[..., None]) + sub * a_f[..., None]
    del bg, sub
    sem_grao = np.clip(out, 0, 255).astype(np.uint8)
    del out
    base[ry0:ry1, rx0:rx1] = sem_grao
    rng = np.random.RandomState(int(seed) % 100000)
    for r0 in range(0, _H, 225):
        r1 = min(_H, r0 + 225)
        ruido = rng.normal(0, 2.4, (r1 - r0, _W, 1)).astype(np.float32)
        base[r0:r1] = np.clip(base[r0:r1].astype(np.float32) + ruido, 0, 255).astype(np.uint8)
    graduada = np.asarray(_grade_estilo(Image.fromarray(base), "cinematic" if estilo == "cinematic" else "showcase"))
    del base
    final = np.array(graduada, dtype=np.uint8)
    P = protege[..., 0] * a_f
    P3 = P[..., None]
    gr_roi = graduada[ry0:ry1, rx0:rx1].astype(np.float32)
    final[ry0:ry1, rx0:rx1] = np.clip(gr_roi * (1 - P3) + sem_grao.astype(np.float32) * P3, 0, 255).astype(np.uint8)
    del gr_roi, graduada, sem_grao, protege, P3
    img = Image.fromarray(final)

    # geometria para o título (coordenadas do card)
    r0, r1 = max(0, int(_H * 0.35) - ry0), min(Hr, int(_H * 0.92) - ry0)
    cols = np.where((a_f[r0:r1] > 0.3).any(axis=0))[0] if r1 > r0 else []
    info = {"lado": lado,
            "x_esq": int(cols.min()) + rx0 if len(cols) else x0,
            "x_dir": int(cols.max()) + rx0 if len(cols) else x0 + nw}
    cab = _caixa_cabeca(a_f)
    if cab:
        cab = (max(0, cab[0] + rx0), max(0, cab[1] + ry0), min(_W, cab[2] + rx0), min(_H, cab[3] + ry0))
    return img, corpo, cab, info


# v68/v99: classifica gesto + se é corpo inteiro (com pés visíveis) na mesma chamada em cache
_cache_pose = {}  # public_id -> {"gesto": bool, "inteiro": bool|None}


def _analisar_pose_cutout(img, pid):
    """Visão do Gemini (1 chamada por foto, com cache em memória) para gesto/cadeira e corpo inteiro vs meio-corpo."""
    cached = _cache_pose.get(pid)
    if isinstance(cached, dict):
        return cached
    if isinstance(cached, bool):
        return {"gesto": cached, "inteiro": None}
    M = _m()
    chave = getattr(M, "GEMINI_API_KEY", None)
    if not chave:
        return {"gesto": False, "inteiro": None}
    try:
        rgba = img.convert("RGBA")
        fundo_c = Image.new("RGB", rgba.size, (200, 200, 200))
        fundo_c.paste(rgba, mask=rgba.split()[3])
        fundo_c.thumbnail((360, 480))
        buf = io.BytesIO()
        fundo_c.save(buf, "JPEG", quality=75)
        payload = {
            "contents": [{"parts": [
                {"text": "Analyze this person cutout and answer ONLY with JSON {\"pose\":\"...\",\"enquadramento\":\"...\"}:\n"
                         "- pose: GESTO if a hand is raised, fingers counting/pointing, hand on forehead/temple, or waving; "
                         "CADEIRA if sitting/perched/leaning on furniture or any chair/furniture is visible; "
                         "NEUTRO if arms are down, crossed, in pockets, resting on chin or holding an object naturally.\n"
                         "- enquadramento: INTEIRO ONLY if the person's feet/shoes are clearly visible standing at the bottom; "
                         "MEIO if cut off at the waist, hips, thighs, knees or ankles."},
                {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}},
            ]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
        }
        r = requests.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
                          f"?key={chave}", json=payload, timeout=12)
        if r.status_code >= 400:
            return {"gesto": False, "inteiro": None}
        partes = r.json()["candidates"][0]["content"]["parts"]
        txt = "".join(p.get("text", "") for p in partes if not p.get("thought")).strip()
        i, j = txt.find("{"), txt.rfind("}")
        d = json.loads(txt[i:j + 1]) if i >= 0 and j > i else {}
        pose = str(d.get("pose") or "").upper()
        enq = str(d.get("enquadramento") or "").upper()
        gesto = pose.startswith("GESTO") or pose.startswith("CADEIRA")
        inteiro = True if enq.startswith("INTEIRO") else (False if enq.startswith("MEIO") else None)
        res = {"gesto": gesto, "inteiro": inteiro}
        _cache_pose[pid] = res
        print(f"[ronilson] pose {pid}: {'GESTO' if gesto else 'neutra'} | {'corpo_inteiro' if inteiro else 'meio_corpo'}")
        return res
    except Exception as e:
        print(f"[ronilson] classificacao de pose ignorada: {e}")
        return {"gesto": False, "inteiro": None}


def _pose_tem_gesto(img, pid):
    return bool(_analisar_pose_cutout(img, pid).get("gesto"))


def _pose_eh_corpo_inteiro(img, pid):
    return _analisar_pose_cutout(img, pid).get("inteiro")


def _carregar_recorte_neutro():
    """Sorteia uma foto; se a pose tem gesto solto, sorteia outra (ate 4 tentativas)."""
    ultimo = None
    for _ in range(6):  # v69: 6 tentativas (poses sentadas/com cadeira tambem sao descartadas)
        recorte, pid = _carregar_recorte_ronilson_v60()
        ultimo = (recorte, pid)
        if not _pose_tem_gesto(recorte, pid) and not _pose_suspeita_v74(recorte):
            return recorte, pid
        print(f"[ronilson] pose com gesto ({pid}); sorteando outra")
    return ultimo


def _clarear_cenario(img):
    """v66: cenario escuro demais (o Gemini ignora 'claro') ganha luz: eleva a mediana e o preto, sem estourar."""
    try:
        a = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
        lum_d = a[:, int(a.shape[1] * 0.40):].mean(axis=2)  # area onde o corpo fica (60% da direita)
        med = float(np.median(lum_d))
        if med >= 0.30:
            return img
        g = float(np.clip(np.log(0.30) / np.log(max(med, 0.02)), 0.55, 1.0))
        a = 0.07 + np.power(a, g) * 0.93
        print(f"[cenario] escuro (mediana {med:.2f}); clareado com gamma {g:.2f}")
        return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    except Exception as e:
        print(f"[cenario] clarear ignorado: {e}")
        return img


def _responder_com_ronilson(M, tema, legenda, erros_leg, estilo, seed):
    """Card = cenário por estilo/tema + Ronilson (ronilson_sem_fundo) integrado + título."""
    rotulo = ESTILOS[estilo]["rotulo"] if estilo in ESTILOS else "Automático"
    aviso = None
    _t_func0 = time.time()  # v84: tempo desde o início da geração (guarda o timeout do Render ao refazer a foto)
    try:
        _ETAPA["v"] = "escolher recorte do Ronilson"
        recorte, pid = _carregar_recorte_neutro()
        _ETAPA["v"] = "gerar cenario"
        fundo, aviso = _cenario_ronilson(estilo, tema, seed)
        fundo = _clarear_cenario(fundo)
        try:  # v90: luz dramática (raios de sol, janela estourada) não combina com a luz suave do recorte e denuncia a colagem: suaviza antes de integrar
            import qualidade_v84 as _v84s
            fundo = _v84s.suavizar_luz_dramatica(fundo)
        except Exception as _e90a:
            print(f"[cenario] suavizar luz ignorado: {type(_e90a).__name__}: {_e90a}")
        _ETAPA["v"] = "integrar o Ronilson ao cenario"
        _corpo_int = _pose_eh_corpo_inteiro(recorte, pid)
        img, em_pe, cabeca, x_esq, lado_x, x_dir = _integrar_v58(fundo, recorte, estilo, seed, corpo_forcado=_corpo_int)
        foto_rel = None
        try:  # v84/v99: revisão da foto/cenário + identidade AlvoreSer. Se reprovar, corrige ou refaz
            import qualidade_v84 as _v84
            _f_atual = _v84.revisar_foto(M, img, tema, estilo, com_pessoa=True)
            try:  # v87/v90: integração, identidade ou espaço do título reprovados -> corrige localmente antes de gastar outra geração
                _est90 = {}
                img, _f_atual, _ = _v84.corrigir_foto_local(
                    M, img, _f_atual, tema, estilo, lado_x, x_esq, x_dir,
                    reintegrar=lambda _r: _integrar_v58(fundo, recorte, estilo, seed, reforco=_r, corpo_forcado=_corpo_int),
                    estado=_est90, com_pessoa=True)
                if _est90.get("geom"):
                    _g90 = _est90["geom"]
                    em_pe, cabeca, x_esq, lado_x, x_dir = _g90[1], _g90[2], _g90[3], _g90[4], _g90[5]
            except Exception as _e87a:
                print(f"[qa-foto] correcao local ignorada: {type(_e87a).__name__}: {_e87a}")
            _melhor_f = (_f_atual, img, em_pe, cabeca, x_esq, lado_x, x_dir, pid, aviso)
            _n_f = 0
            while (_f_atual is not None and not _f_atual.get("ok") and _n_f < _v84.MAX_REFAZER_FOTO
                   and time.time() - _t_func0 < _v84.ORCAMENTO_FOTO_SEG):
                _n_f += 1
                print(f"[qa-foto] reprovada (nota {_f_atual['nota']}): refazendo pose e cenario ({_n_f})")
                _ETAPA["v"] = "refazer cenario/pose (revisao da foto)"
                _sd2 = (int(seed) + 7919 * _n_f) % 999983
                _rec2, _pid2 = _carregar_recorte_neutro()
                _corpo2 = _pose_eh_corpo_inteiro(_rec2, _pid2)
                try:
                    _ctx_v85.lugar = _v84.lugar_clinico(_n_f, getattr(_ctx_v85, "ultimo", None))
                    _ctx_v85.extra = _v84.instrucoes_da_revisao(_f_atual)
                    _fun2, _av2 = _cenario_ronilson(estilo, tema, _sd2)
                finally:
                    _ctx_v85.lugar = None
                    _ctx_v85.extra = ""
                _fun2 = _clarear_cenario(_fun2)
                try:
                    _fun2 = _v84.suavizar_luz_dramatica(_fun2)
                except Exception as _e90b:
                    print(f"[cenario] suavizar luz ignorado: {type(_e90b).__name__}: {_e90b}")
                _r2 = _integrar_v58(_fun2, _rec2, estilo, _sd2, corpo_forcado=_corpo2)
                _f2 = _v84.revisar_foto(M, _r2[0], tema, estilo, com_pessoa=True)
                if _f2 is None:
                    break
                try:
                    _est2 = {}
                    _img2c, _f2c, _ok2c = _v84.corrigir_foto_local(
                        M, _r2[0], _f2, tema, estilo, _r2[4], _r2[3], _r2[5],
                        reintegrar=lambda _r: _integrar_v58(_fun2, _rec2, estilo, _sd2, reforco=_r, corpo_forcado=_corpo2),
                        estado=_est2, com_pessoa=True)
                    if _ok2c:
                        _r2 = (_img2c,) + tuple((_est2.get("geom") or _r2)[1:])
                        _f2 = _f2c
                except Exception as _e87b:
                    print(f"[qa-foto] correcao local ignorada: {type(_e87b).__name__}: {_e87b}")
                if _f2["nota"] > _melhor_f[0]["nota"]:
                    _melhor_f = (_f2, _r2[0], _r2[1], _r2[2], _r2[3], _r2[4], _r2[5], _pid2, _av2)
                _f_atual = _f2
            (foto_rel, img, em_pe, cabeca, x_esq, lado_x, x_dir, pid, aviso) = _melhor_f
        except Exception as _efq:
            print(f"[qa-foto] revisao da foto ignorada: {type(_efq).__name__}: {_efq}")
        try:
            haar = M._detectar_rosto(img)
            if haar:
                cabeca = haar
        except Exception as e:
            print(f"[ronilson] Haar ignorado: {e}")
        _ETAPA["v"] = "montar o card (titulo/layout)"
        cor_dest, cor_fundo_txt = M._escolher_cor_destaque(seed)
        _margem = getattr(M, "SAFE_MARGIN", 80)
        if lado_x == "esq":
            x_texto = int(min(_W * 0.62, x_dir + 36))
            disponivel = int(max(320, _W - x_texto - 70))
        else:
            x_texto = int(_margem * 0.78)
            disponivel = int(max(340, x_esq - x_texto - 18))
            if cabeca:
                disponivel = int(max(disponivel, min(_W * 0.68, _W - 100) - x_texto))
        _teto_px = 720 if (cabeca and lado_x != "esq") else 640
        max_px = int(max(340, min(_teto_px, disponivel)))
        escala = max(1.00, min(1.38, 0.94 * max_px / 352.0))
        _kw = dict(cor_dest=cor_dest, cor_fundo_txt=cor_fundo_txt, cor_overlay=None, tem_pessoa=True,
                   em_pe=em_pe, cabeca_bbox=cabeca, respiro=1.24, gap_fator=0.22, x_texto=x_texto,
                   zona_teto=(None if em_pe else (int(_H * 0.36), int(_H * 0.72))),
                   zona_livre=True, altura_min_sub=56)
        try:
            alvo = min(int(_W * (0.54 if (cabeca and lado_x != "esq") else 0.50)), disponivel)
            teste, _ = M.desenhar_titulo(img, tema, seed, max_px_pessoa=max_px, escala_pessoa=escala, **_kw)
            _larg_txt = None
            try:
                _lp = (getattr(getattr(M, "_TL", None), "info", None) or {}).get("linhas_pos") or []
                _x0s = [p["x0"] for _l in _lp for p in _l["palavras"]]
                _x1s = [p["x1"] for _l in _lp for p in _l["palavras"]]
                if _x0s and _x1s:
                    _larg_txt = int(max(_x1s) - min(_x0s))
            except Exception as _e89:
                print(f"[titulo] largura so do texto indisponivel: {_e89}")
            dif = np.abs(np.asarray(teste.convert("RGB"), dtype=np.int16)
                         - np.asarray(img.convert("RGB"), dtype=np.int16)).max(axis=2) > 45
            if lado_x == "esq":
                dif[:, :max(0, x_texto - 10)] = False
            else:
                dif[:, max(0, x_esq - 10):] = False
            cols = np.where(dif.any(axis=0))[0]
            del teste, dif
            if _larg_txt or len(cols) > 20:
                largura = int(_larg_txt) if _larg_txt else int(cols.max() - cols.min())
                fator = alvo / max(largura, 1)
                try:
                    _inf91 = getattr(getattr(M, "_TL", None), "info", None) or {}
                    _h91 = int(_inf91.get("y_fim") or 0) - int(_inf91.get("y") or 0)
                    if _h91 > 0.58 * _H:
                        fator = min(fator, 0.58 * _H / _h91)
                except Exception:
                    pass
                if fator < 0.88 or fator > 1.08:
                    escala = float(np.clip(escala * fator, 0.65, 1.40 if (cabeca and lado_x != "esq") else 1.24))
                    max_px = int(min(disponivel, max(320, alvo + 40)))
                    print(f"[titulo] bloco {largura}px -> alvo {alvo}px; escala {escala:.2f}")
        except Exception as e:
            print(f"[titulo] normalizacao ignorada: {e}")
        try:  # v76: portão de qualidade (se falhar, segue como antes)
            import qualidade_card as _qa
            card = _qa.renderizar_titulo(M, img, tema, seed, dict(_kw, max_px_pessoa=max_px, escala_pessoa=escala),
                                         foto_rel=foto_rel)  # v84
        except Exception as _eqa:
            print(f"[qa] portao de qualidade indisponivel: {_eqa}")
            card, _ = M.desenhar_titulo(img, tema, seed, max_px_pessoa=max_px, escala_pessoa=escala, **_kw)
        # v104: os 7 agentes analisam e CORRIGEM o card ANTES de salvar (aditivo; qualquer falha é ignorada).
        _ag_rel = None
        try:
            import agentes_pensantes as _ag
            card, _ag_rel = _ag.orquestrar(M, card, tema=tema, legenda=legenda, foto_rel=foto_rel)
            if _ag_rel and _ag_rel.get("legenda"):
                legenda = _ag_rel["legenda"]
        except Exception as _eag:
            traceback.print_exc()
            print(f"[agentes] orquestracao ignorada: {_eag}")
        card_id = f"preview_{uuid.uuid4().hex[:10]}"
        saida = io.BytesIO()
        card.save(saida, format="JPEG", quality=93)
        card_bytes = saida.getvalue()
        M._cards_pendentes[card_id] = {
            "tema": tema, "legenda": legenda, "imagem_fundo": "",
            "pid_fundo": f"ronilson_sem_fundo:{estilo}:{pid}", "card_bytes": card_bytes,
        }
        try:  # v76
            import qualidade_card as _qa
            _qa_resp = _qa.registrar(card_id, card)
        except Exception as _eqa:
            _qa_resp = None
            print(f"[qa] registro ignorado: {_eqa}")
        if _qa_resp and card_id in M._cards_pendentes:
            M._cards_pendentes[card_id]["qa"] = _qa_resp.get("qa")
    except ErroEstilo as e:
        return jsonify({"erro": f"Com Ronilson ({rotulo}): {e}"}), 502
    except Exception as e:
        traceback.print_exc()
        return jsonify({"erro": f"Erro Com Ronilson ({rotulo}) (etapa: {_ETAPA['v']}): "
                                f"{type(e).__name__}: {str(e)[:200]}"}), 500
    resp = {
        "card_id": card_id,
        "preview_url": f"data:image/jpeg;base64,{base64.b64encode(card_bytes).decode()}",
        "legenda": legenda, "imagem_fundo": "", "foto_ronilson": pid,
    }
    if _qa_resp:  # v76
        resp.update(_qa_resp)
    if _ag_rel:  # v104: relatório dos 7 agentes
        resp["agentes"] = _ag_rel
    if erros_leg:
        resp["aviso_legenda"] = erros_leg
    if aviso:
        resp["aviso_estilo"] = aviso
    return jsonify(resp)


@bp.route("/estilos-conceitos", methods=["GET"])
def rota_estilos_conceitos():
    """Fonte unica do texto de cada estilo: o MESMO prompt que a IA de texto le (ESTILOS_V71[estilo]['conceito']); a tela mostra este texto."""
    try:
        import estilos_prompts_v71 as _v71
        return jsonify({k: v.get("conceito", "") for k, v in _v71.ESTILOS_V71.items()})
    except Exception as e:
        return jsonify({"erro": str(e)[:200]}), 500


@bp.route("/preview-card-estilo", methods=["POST"])
def rota_preview_card_estilo():
    import cloudinary.uploader

    M = _m()

    data = request.get_json() or {}
    tema = data.get("tema", "").strip()
    legenda = data.get("legenda", "").strip()
    estilo = (data.get("estilo") or "").strip().lower()
    if not tema:
        return jsonify({"erro": "Tema obrigatorio"}), 400
    com_ronilson = bool(data.get("com_ronilson"))  # v57: foto sem fundo do Ronilson integrada ao cenario
    if com_ronilson and estilo in ("", "auto"):
        estilo = "auto"
    elif estilo not in ESTILOS:
        return jsonify({"erro": "Estilo invalido"}), 400

    # Legenda: mesmo tratamento do /preview-card
    erros_leg = None
    if not legenda:
        try:
            legenda = M.gerar_legenda_ia(tema, data.get("referencias_aprovadas") or [])
        except Exception as e:
            erros_leg = str(e)
            legenda = ""
    if legenda and "CRP 04/57327" not in legenda:
        legenda = legenda.rstrip() + M.ASSINATURA

    seed = M._seed_variavel(tema, data.get("seed"))
    print(f"[estilo] tema='{tema}' estilo='{estilo}' seed={seed}")

    if com_ronilson:  # v57: caminho novo; os demais estilos seguem abaixo, intactos
        return _responder_com_ronilson(M, tema, legenda, erros_leg, estilo, seed)

    tmp_pid = ""
    _ETAPA["v"] = "gerar imagem-base"
    _t_est0 = time.time()
    try:
        base, aviso = _base_cena(estilo, seed, tema, data.get("variante"))
        _aviso_leitura = _ETAPA.get("aviso_traducao")  # leitura psicologica falhou? (vai para a tela)
        _ctx_psi = _contexto_psi(estilo, tema, seed)
        foto_rel = None
        try:  # v99: avalia e corrige cenário sem Ronilson contra a identidade AlvoreSer e legibilidade
            import qualidade_v84 as _v84
            foto_rel = _v84.revisar_foto(M, base, tema, estilo, com_pessoa=False, contexto=_ctx_psi)
            _nao_conferida = _pessoa_sem_conferencia(_ctx_psi, foto_rel)
            if _nao_conferida or (foto_rel and (foto_rel.get("risco") or foto_rel.get("deformada"))):  # SEGURANCA/qualidade: nunca entregar imagem que sugira autoagressao ou com rosto/maos deformados
                _motivo_desc = ("pessoa sem conferencia da revisao por IA" if _nao_conferida else
                                "risco de leitura de autoagressao" if foto_rel.get("risco") else "pessoa com rosto ou maos deformados")
                print(f"[qa-foto] {_motivo_desc}: imagem descartada, gerando outra")
                _seed_r = (int(seed) + 104729) % 999983
                _base_r, _av_r = _base_cena(estilo, _seed_r, tema, data.get("variante"))
                _aviso_leitura_r = _ETAPA.get("aviso_traducao")
                _ctx_r = _contexto_psi(estilo, tema, _seed_r)
                _f_r = _v84.revisar_foto(M, _base_r, tema, estilo, com_pessoa=False, contexto=_ctx_r)
                if _f_r and not _f_r.get("risco") and not _f_r.get("deformada") and not _pessoa_sem_conferencia(_ctx_r, _f_r) and _av_r is None:
                    base, aviso, foto_rel, _aviso_leitura, _ctx_psi = _base_r, _av_r, _f_r, _aviso_leitura_r, _ctx_r
                else:
                    print(f"[qa-foto] {_motivo_desc} persistiu: usando o gradiente da paleta")
                    base = M._gerar_fundo_gradiente(M.MARINHO, M.PETROLEO, seed)
                    aviso = f"A imagem gerada foi descartada ({_motivo_desc}); usei o gradiente da paleta."
                    foto_rel, _aviso_leitura = None, None
            if foto_rel and not foto_rel.get("ok"):
                base, foto_rel, _ = _v84.corrigir_foto_local(
                    M, base, foto_rel, tema, estilo, "dir", int(_W * 0.52), int(_W * 0.52), com_pessoa=False, contexto=_ctx_psi
                )
            # v126: defeito descrito pela revisao (mesmo com nota suficiente) gera outra imagem ja sabendo o que corrigir
            def _peso(r):
                return (not r.get("ok"), len(r.get("problemas") or []), -int(r.get("nota") or 0))
            import traducao_psi as _tp126
            for _i126 in (1, 2):
                if not (foto_rel and (foto_rel.get("problemas") or not foto_rel.get("ok"))):
                    break
                if time.time() - _t_est0 >= 50.0 or aviso is not None:
                    break
                print(f"[qa-foto] defeito apontado (nota {foto_rel.get('nota')}): nova imagem {_i126} com a correcao")
                _seed_2 = (int(seed) + _i126 * 7919) % 999983
                try:
                    _tp126.definir_correcao(" ".join(foto_rel.get("problemas") or []))
                    _base2, _av2 = _base_cena(estilo, _seed_2, tema, data.get("variante"))
                finally:
                    _tp126.definir_correcao("")
                _aviso_leitura_2 = _ETAPA.get("aviso_traducao")
                _ctx_2 = _contexto_psi(estilo, tema, _seed_2)
                _f2 = _v84.revisar_foto(M, _base2, tema, estilo, com_pessoa=False, contexto=_ctx_2)
                if _f2 and not _f2.get("ok"):
                    _base2, _f2, _ = _v84.corrigir_foto_local(
                        M, _base2, _f2, tema, estilo, "dir", int(_W * 0.52), int(_W * 0.52), com_pessoa=False, contexto=_ctx_2
                    )
                if (_f2 and _av2 is None and _f2.get("modelo") != "auditoria_local" and not _f2.get("risco")
                        and not _f2.get("deformada") and _peso(_f2) < _peso(foto_rel)):
                    base, aviso, foto_rel, _aviso_leitura, _ctx_psi = _base2, _av2, _f2, _aviso_leitura_2, _ctx_2
            if foto_rel and foto_rel.get("problemas"):
                foto_rel = dict(foto_rel, ok=False)  # o que restou sem correcao nao aparece como aprovado
        except Exception as _ef_est:
            print(f"[qa-foto] revisao estilo sem Ronilson ignorada: {_ef_est}")
        if _aviso_leitura:  # a leitura psicologica falhou e o banco antigo de cenas foi usado: a tela precisa saber
            aviso = f"{aviso} | {_aviso_leitura}" if aviso else _aviso_leitura

        # Envia a base como arquivo temporário no Cloudinary para usar o motor de tipografia
        _ETAPA["v"] = "upload temporario no Cloudinary"
        buf = io.BytesIO()
        base.convert("RGB").save(buf, format="JPEG", quality=95)
        buf.seek(0)
        res = cloudinary.uploader.upload(
            buf,
            public_id=f"{M.CLOUDINARY_PREVIEW}/estilo_tmp_{uuid.uuid4().hex[:10]}",
            resource_type="image",
            overwrite=True,
        )
        url_tmp = res.get("secure_url", "")
        tmp_pid = res.get("public_id", "")
        if not url_tmp:
            raise ErroEstilo("Falha ao preparar a imagem do estilo (upload temporario).")

        _ETAPA["v"] = "montar o card (titulo/layout)"
        card = None
        if _TITULO_INTELIGENTE and estilo in _ESTILOS_COM_PESSOA:
            try:
                card = _card_titulo_inteligente(M, base, tema, seed, foto_rel=foto_rel)
            except Exception as e:
                print(f"[estilo] titulo inteligente falhou, usando o caminho padrao: {e}")
                card = None
        if card is None:
            card = M.gerar_card_imagem(tema, legenda, url_tmp, tmp_pid, seed=seed, foto_rel=foto_rel)

        # v104: os 7 agentes analisam e CORRIGEM o card ANTES de salvar (aditivo; qualquer falha é ignorada).
        _ag_rel = None
        try:
            import agentes_pensantes as _ag
            card, _ag_rel = _ag.orquestrar(M, card, tema=tema, legenda=legenda, foto_rel=foto_rel)
            if _ag_rel and _ag_rel.get("legenda"):
                legenda = _ag_rel["legenda"]
        except Exception as _eag:
            traceback.print_exc()
            print(f"[agentes] orquestracao ignorada: {_eag}")

        card_id = f"preview_{uuid.uuid4().hex[:10]}"
        saida = io.BytesIO()
        card.save(saida, format="JPEG", quality=93)
        card_bytes = saida.getvalue()
        preview_url = f"data:image/jpeg;base64,{base64.b64encode(card_bytes).decode()}"
        M._cards_pendentes[card_id] = {
            "tema": tema,
            "legenda": legenda,
            "imagem_fundo": "",
            "pid_fundo": f"estilo:{estilo}",
            "card_bytes": card_bytes,
        }
        try:
            import qualidade_card as _qa
            _qa_resp = _qa.registrar(card_id, card)
        except Exception as _eqa:
            _qa_resp = None
            print(f"[qa] registro ignorado: {_eqa}")
        if _qa_resp and card_id in M._cards_pendentes:
            M._cards_pendentes[card_id]["qa"] = _qa_resp.get("qa")
    except ErroEstilo as e:
        return jsonify({"erro": f"Estilo {ESTILOS[estilo]['rotulo']}: {e}"}), 502
    except Exception as e:
        traceback.print_exc()
        return (
            jsonify(
                {
                    "erro": f"Erro no estilo {ESTILOS[estilo]['rotulo']} "
                    f"(etapa: {_ETAPA['v']}): {type(e).__name__}: {str(e)[:200]}"
                }
            ),
            500,
        )
    finally:
        if tmp_pid:
            try:
                cloudinary.uploader.destroy(tmp_pid)
            except Exception as e:
                print(f"[estilo] nao apagou temporario {tmp_pid}: {e}")

    resp = {
        "card_id": card_id,
        "preview_url": preview_url,
        "legenda": legenda,
        "imagem_fundo": "",
    }
    if erros_leg:
        resp["aviso_legenda"] = erros_leg
    if _ETAPA.get("variante") and _ETAPA["variante"] != "-":
        resp["variante"] = _ETAPA["variante"]
    if _qa_resp:  # v76
        resp.update(_qa_resp)
    if _ag_rel:  # v104: relatório dos 7 agentes
        resp["agentes"] = _ag_rel
    if aviso:
        resp["aviso_estilo"] = aviso
    return jsonify(resp)
