"""Traducao psicologica do tema para a cena da imagem (todos os estilos).

Em vez de escolher o objeto pela palavra-chave do tema (ex. "vazio" virava comodo vazio),
uma chamada curta a IA de texto le o tema como psicologo e devolve:
  - leitura: o que a imagem precisa dizer, em uma frase;
  - sujeito: uma cena simples, NAO literal, que mostra essa ideia de relance, com o elemento-simbolo do estilo
    como VEICULO da ideia (a unica coisa diferente, a parte escondida, o que esta mudando).
A cada imagem sorteia-se um "mundo de cenas" (jardim, fachada, pedra, caminho...) para as imagens nao
sairem todas como natureza-morta de mesa (copo, xicara, tigela).
Se algo falhar (sem chave, erro, resposta fora do formato), devolve None e o fluxo antigo segue como estava.
"""
import json
import random
import re
import zlib

import requests

_CACHE = {}
_HUMANO = re.compile(r"\b(person|people|man|woman|girl|boy|child|children|hand|hands|finger|fingers|face|faces|silhouette|figure|portrait|body)\b", re.I)
_LOUCA = re.compile(r"\b(cup|cups|mug|mugs|glass|glasses|bowl|bowls|jar|jars|bell jar|teacup|teacups|teapot|bottle|bottles|thermos|plate|plates|saucer|vase)\b", re.I)

# Quando pessoa e permitida (sem Ronilson): so rosto, maos, dedos e retrato continuam proibidos (o gerador deforma).
_HUMANO_ROSTO = re.compile(r"\b(face|faces|hand|hands|finger|fingers|portrait|selfie)\b|close-up of a (?:person|man|woman)", re.I)

_MUNDOS = (
    "a garden or meadow outdoors, in plants, grass and flowers",
    "an ordinary home at a particular hour (living room, hallway, bedroom or kitchen doorway), shown through its light and the quiet traces of a day: a light left on, a door ajar, an unmade bed, a coat on a chair",
    "an ordinary workplace, classroom, clinic waiting room or shop at a particular hour of the day, the lights on",
    "an ordinary street, stairwell, doorway or bus stop at a particular hour of the day, seen from a normal human height",
    "trees, branches, leaves, roots or a forest clearing",
    "a quiet public place in a town (a bench in a square, a library corner, a bakery before opening, a laundromat at night, a bus or train window seat), at a particular hour",
    "fabric, curtains, sheets or ribbon moving in light near a window or on a line outdoors",
    "an interior shown only through light, shadow and architecture (doors, arches, corridors, windows), without tableware",
    "a kitchen, hallway or bathroom in the early morning or late at night, shown through its light and the traces of someone's routine",
    "a courtyard, terrace or garden wall with plants and weathered surfaces",
)

# Nome psicologico de cada estilo: so o que a IA de texto le (as chaves e os rotulos da tela nao mudam).
# Evita que o nome do estilo seja lido como um objeto literal.
_NOME_PSI = {
    "gold": "Integration (what stayed and became part of the story)",
    "smoke": "Release (a racing mind loosening)",
    "portal": "Welcome (the first step toward being received)",
    "ice": "Thaw (numbed feeling slowly returning)",
    "floating": "Breathing room (few things, a lot of space)",
    "macro": "Attention (noticing the small, precious detail)",
    "museum": "Dignity (a personal story treated as worthy of respect)",
    "sprout": "Beginning again (fragile life that persists)",
    "roots": "Belonging (what holds a person up)",
    "stone": "Grounding (steadiness when everything speeds up)",
    "bluehour": "Threshold hour (between what ended and what begins)",
    "shadow": "Contrast (what is understood by its shadow)",
    "lamp": "Company in the dark (a small steady warmth)",
    "thread": "Connection (what ties, tangles and mends)",
    "mirror": "Self-perception (how a person sees themselves)",
    "paper": "Blank page (room to begin, nothing written yet)",
    "mosaic": "Many pieces, one whole",
    "shelter": "Safety (feeling protected and held)",
    "path": "Direction (moving forward without hurry)",
    "watercolor": "Feeling without edges (emotion with no fixed shape)",
    "ripple": "Reverberation (how one event spreads and settles)",
    "maze": "Disorientation and the way through",
    "time": "Patience (time as what heals)",
    "table": "Being welcome (belonging at a shared place)",
    "network": "Connections (memory, attention, links between things)",
    "boundary": "Protective limit (a boundary as care)",
}

# Conceito psicologico (em vez do conceito com o objeto do estilo) para a leitura da IA de texto.
_CONCEITO_PSI = {
    "gold": ("healing as integration: the mark that stays and becomes part of the story, the wound that does not have to be hidden "
             "to have value, what hurt being absorbed into who the person is. Shown in a believable everyday place in soft, warm dawn "
             "light, calm and welcoming: nothing glowing, burning or surreal, no broken or mended object. "
             "Themes: trauma, grief, starting again, acceptance"),
    "smoke": ("the relief of a racing mind: what weighs inside losing force and opening space, anxiety that is not solved but loosens. "
              "Pure atmosphere: translucent vapor in slow believable motion with no visible source, soft light behind it, clean calm air "
              "above. Themes: anxiety, rumination, mental overload"),
}

# Gramatica visual de cada estilo: como a ideia psicologica do estilo aparece numa FOTO real e crivel (a IA de texto le isto).
# Sem isso, o mundo sorteado vira cartao-postal (arvore sozinha num campo) que nao expressa o estilo.
_GRAMATICA_VISUAL = {
    "gold": ("marks that stay and become part of the story, still cared for: a worn, mended or scarred thing that is clearly still loved "
             "and used, with the mark visible and calmly accepted (a stair step polished hollow by years, a wall crack painted over with "
             "the crack still showing, a coat with a visible patch on a hook by the door, an old wooden table with scars in a warm lived-in "
             "room, a tree with a healed old scar and new growth around it). The mark is part of the whole and warmly lit, never an open wound"),
    "smoke": ("the weight in the mind easing and leaving room: something dense thinning into open air in a real place (natural morning "
              "mist lifting off a quiet street or valley, a hazy room clearing as a window opens, a dim crowded corridor opening onto a "
              "bright empty space), tension giving way to space"),
    "portal": ("standing at the threshold between what is known and what could begin, fear and possibility together: a door ajar onto a "
               "lit space, a gate, the end of a corridor, a doorway between dim and bright, real materials, warm light beyond"),
    "ice": ("feeling returning after numbness: something cold and still beginning to soften in one small believable place (a frosted "
            "window with one clear patch of warm morning light, frost melting off a single branch in the first sun, one warm sunbeam "
            "reaching the floor of a cold room)"),
    "floating": ("overload and the effort to keep balance: several things held up at once with calm space around them, in believable "
                 "physics (objects stacked, balanced, carried or hung from a line or hooks); nothing levitates"),
    "macro": ("noticing the small thing that carries a whole story: a close, sharp look at an ordinary detail of daily life that holds "
              "feeling (a worn door handle, a folded note, a thread on a sleeve, a key in a lock, a first leaf), soft background"),
    "museum": ("a personal story treated as worthy of respect: one humble, worn, personal thing given the quiet dignity of a gallery, "
               "lit with care on a plain wall or floor, no labels and no text"),
    "sprout": ("fragile life that persists: something small and new growing where it is hard (a seedling in a crack of a wall or "
               "pavement, a new leaf on an old pruned branch, a plant on a windowsill reaching the light), tender, never triumphant"),
    "roots": ("what holds a person up, unseen: the strong hidden base beneath something that stands (an old tree gripping stone, roots "
              "in a bank, the foundations of an old house, a doorstep worn by generations), warm and safe, never gloomy"),
    "stone": ("steadiness while everything speeds up: a solid, still thing that keeps its place while the world moves around it (a bench "
              "or doorstep in a hurried street with soft motion around it, a heavy gatepost, a worn stone step), calm and grounded"),
    "bluehour": ("the in-between hour when the hard night is not over but something is changing: an ordinary real place at the blue hour "
                 "with one thin warm line or a single lit window beginning, quiet and intimate, no tourist skyline"),
    "shadow": ("parts of oneself not yet understood living side by side: light and shade sharing the same space without conflict (a room "
               "split by window light and soft shade, a wall with the shadow of a plant), never shadows of people"),
    "lamp": ("a small steady warmth when there are no answers: one warm light inside a larger dim place, keeping company (a lamp left on "
             "in a window at dusk, a hallway light for someone coming home, a porch light), calm, not romantic"),
    "thread": ("what ties, tangles and mends between people: real threads, cords or ropes connecting things, partly knotted and partly "
               "smooth, with one clear line continuing (a knitting in progress, a cord being untangled, a clothesline between two windows)"),
    "mirror": ("how one sees oneself versus how one is: a reflection that differs gently from what is in front of it (a window showing a "
               "softer, warmer version of the room, a puddle holding the sky), never a face or a person"),
    "paper": ("feelings finding form: blank or lightly marked paper with room to begin (an open notebook with empty pages and a pencil "
              "laid across it at a window, crumpled pages beside one smooth page), no readable words"),
    "mosaic": ("parts that did not fit starting to coexist: many different pieces forming one whole with the differences visible (a "
               "patchwork quilt, an old floor of mismatched tiles, a wall of stones of different kinds), warm and whole"),
    "shelter": ("being protected and held, guard lowered: a small, warm, lived-in refuge at human scale (a blanket on a chair by a "
                "window, a reading corner, a hallway with coats, a bed with a lamp), nothing threatening, soft light"),
    "path": ("moving forward slowly without certainty: a plainly walkable way with light ahead (a footpath, a staircase, a long "
             "corridor), ordinary and patient, never an epic mountain trail"),
    "watercolor": ("emotion without words, abstract on purpose: soft overlapping washes of real wet pigment on paper; no objects, no "
                   "landscape and no people"),
    "ripple": ("how one event spreads and settles: a small cause and widening calm rings on a still surface at garden or tabletop scale "
               "(a puddle, a basin, raked sand), never the sea"),
    "maze": ("feeling lost with a hint of a way through: a pattern of paths seen calmly from above with one clear way lit warmly (a "
             "garden hedge maze, a stone labyrinth, narrow alleys with one lit passage), never claustrophobic"),
    "time": ("time as what heals and asks for patience: a real place that shows time passing (bands of sunlight lying at different "
             "places on a floor, a worn doorstep, a plant in three stages), no readable clock"),
    "table": ("who is welcome to sit and share: a table that holds presence and absence (set for several with one place left open, two "
              "chairs facing each other, the table after a conversation), warm and human"),
    "network": ("how thoughts, memories and people link: branching and linking patterns in real things (leaf veins, branches against a "
                "dawn sky, a dewy spider web, roots), delicate and calm, never a brain or a digital graphic"),
    "boundary": ("a limit as care, not rejection: a clear but kind edge that protects a warm side (a closed gate with a lit garden "
                 "behind it, a closed door with warm light under it, a line of stones dividing sun and shade), no bars or heavy locks"),
}

_PROMPT = (
    "You are the art director of a psychology clinic's Instagram. Translate a post theme into ONE image whose composition "
    "tells the emotional, psychological or social meaning of the theme at first glance, without any caption.\n\n"
    "THEME (Portuguese, read it exactly as written and keep its meaning): \"{tema}\"\n"
    "VISUAL STYLE: {rotulo}. Its feel: {conceito}\n\n"
    "{gramatica}"
    "STYLE AS VEHICLE: the style's signature quality of light and matter must be visibly present, but as the carrier of the idea: "
    "the one thing that differs, the hidden part, the thing that is changing. Never as decoration and never as the whole subject.\n\n"
    "SCENE WORLD for this image: {mundo}. Build the scene in this world; it keeps the images varied.\n\n"
    "Think in this order and fill the JSON:\n"
    "1. mecanismo: the mechanism behind the theme in one sentence (for example social comparison, suffering hidden behind a "
    "normal surface, exhaustion from pleasing others, grief with no place, anxiety about what has not happened). Do not flip "
    "the meaning: emptiness inside a busy life is meaning missing under constant activity, NOT an empty room.\n"
    "2. relacao: the single visual relation that expresses it, understandable at a glance: many versus one, inside versus "
    "outside, surface versus depth, before versus after, near versus far, held versus released.\n"
    "3. estilo_visivel: one sentence naming the concrete, believable detail of the scene that carries the style's idea described above.\n"
    "4. leitura: one sentence on what the viewer must feel.\n"
    "5. sujeito: 25 to 50 words. ONE simple scene with at most three kinds of things, in a believable setting, built on that "
    "relation, with the style's signature element as the vehicle. Name materials, scale, the hour of the day and where the "
    "light falls. Image models fail on busy scenes, so keep it simple and sharp.\n\n"
    "Rules:\n"
    "- PSYCHOLOGICAL, NOT LITERAL: the image shows the inner state of the theme, never the scene its words describe. Do not "
    "illustrate the caption: no buildings, windows, streets, crowds, people or objects appear just because the text names them. "
    "Express the state through the mood, light and details of a believable place (weight versus openness, warmth versus cold, tension "
    "versus release, one element out of step with the rest), not by drawing what the words literally say.\n"
    "- The style name is a feeling, not an object: render its quality of light and matter and never add the literal object or scene "
    "its name happens to suggest.\n"
    "- Integration, not injury: never show a hole, cavity, knot, crack, spike, scar or any eye-like or mouth-like shape as the subject. "
    "Hidden pain is carried by warmth, light and calm surface, not by a drawn wound; any mark sits quietly inside a whole, warm surface.\n"
    "- BELIEVABLE AND RECOGNISABLE: a real, physically possible place photographed as it is. Nothing glows from within, burns, floats, "
    "melts, levitates or looks magical or surreal (no glowing stones, embers, lava, fire, impossible light). The reader must recognise "
    "a real moment of their own inner life in it (how thoughts, emotions, behaviours or the question of existence feel from the inside), "
    "carried by an ordinary place and the quiet traces of everyday life (a light left on, a door ajar, an unmade bed, a coat on a chair, "
    "an empty bench), not by a strange symbolic object.\n"
    "- Never illustrate a keyword literally (emptiness = empty room, anxiety = storm, sadness = rain, busy = clock or calendar, "
    "healing = bandage).\n"
    "- Prefer scenes with atmosphere and space (landscape, architecture, light, nature) over tabletop still lifes. {loica}\n"
    "- No desk plants, stacks of books, laptops or planners unless the theme is about work or study.\n"
    "- {pessoas}\n"
    "- No readable text, numbers, letters, logos or screens. No sea, lake or beach.\n"
    "- Keep only the style's hard limits (an abstract style stays abstract; a mirror style never shows people).\n"
    "- Calm, dignified, hopeful in tone, never gloomy or clinical.\n\n"
    "Examples of the level expected, each in a different world (other themes; never copy their objects):\n"
    "- Theme \"ansiedade pelo que ainda nem aconteceu\", style smoke: {{\"mecanismo\": \"the mind rehearsing a danger that does not "
    "exist yet\", \"relacao\": \"dense versus open\", \"leitura\": \"a threat that stays in the distance while the mind tightens\", \"sujeito\": \"A quiet residential street at dawn in "
    "a thin natural morning mist, grey and dense at the far end of the road and thinning to clear pale sky above, one warm window "
    "light far away, nobody in sight\"}}\n"
    "- Theme \"cansaco de agradar todo mundo\", style gold: {{\"mecanismo\": \"carrying others while being worn down yourself\", "
    "\"relacao\": \"held versus released\", \"leitura\": \"quiet weight borne without complaint\", \"sujeito\": \"A tidy living room at dawn seen from the doorway, cushions straightened and shoes lined up by the door "
    "for everyone else, one armchair by the window left empty and softly lit by the first warm light, nothing glowing, nobody in sight\"}}\n"
    "- Theme \"o luto que ninguem ve\", style ice: {{\"mecanismo\": \"grief that has no place to be shown\", \"relacao\": \"outside "
    "versus inside\", \"leitura\": \"a hidden cold inside an ordinary day\", \"sujeito\": \"A garden in full bloom at dawn, every plant "
    "dusted with dew, except one small shrub in the middle crusted white with frost\"}}\n\n"
    "Answer with JSON only, in English, exactly: {{\"mecanismo\": \"...\", \"relacao\": \"...\", \"estilo_visivel\": \"...\", \"leitura\": \"...\", \"sujeito\": \"...\"}}"
)


def _extrair(txt, permitir_louca=False, permitir_pessoa=False):
    m = re.search(r"\{.*\}", txt or "", re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except Exception:
        return None
    leitura = str(d.get("leitura", "")).strip()
    sujeito = str(d.get("sujeito", "")).strip()
    if len(leitura) < 20 or len(sujeito) < 25:
        return None
    if (_HUMANO_ROSTO if permitir_pessoa else _HUMANO).search(sujeito):
        return None
    if not permitir_louca and _LOUCA.search(sujeito):
        return None
    return {"leitura": leitura.rstrip("."), "sujeito": sujeito.rstrip("."),
            "mecanismo": str(d.get("mecanismo", "")).strip(), "relacao": str(d.get("relacao", "")).strip(),
            "estilo_visivel": str(d.get("estilo_visivel", "")).strip()}


def traduzir(M, estilo, rotulo, conceito, tema, seed, com_pessoa=False):
    """Devolve {'leitura','sujeito',...} ou None. M = modulo principal (chaves e modelos do Groq)."""
    tema = " ".join((tema or "").split())
    if not tema or M is None:
        return None
    chave = (estilo, tema, int(seed or 0), bool(com_pessoa))
    if chave in _CACHE:
        return _CACHE[chave]
    api_key = getattr(M, "GROQ_API_KEY", None)
    if not api_key:
        print("[traducao_psi] GROQ_API_KEY ausente no servidor: usando o fluxo antigo")
        return None
    pessoas = ("A person may be added later by another step: describe only the setting, props and light, never a person."
               if com_pessoa else
               "ONE person may appear, only when it makes the idea clearer: seen from behind or from a distance, small in the frame, "
               "face not visible, doing something ordinary that carries the theme (sitting alone on a bench, standing at a window, "
               "walking down a street, sitting a little apart from a group). Never faces, hands, fingers or close-ups of people. "
               "No person at all is also fine.")
    mesa = (estilo == "table")  # o estilo Mesa e justamente sobre a mesa: louca permitida
    loica = ("Tableware is allowed because this style is about the table." if mesa else
             "Do NOT use cups, mugs, glasses, bowls, jars, bell jars, teapots, bottles, thermos, plates or vases: they are overused.")
    rnd = random.Random(zlib.crc32(f"{estilo}|{tema}|{int(seed or 0)}".encode()))
    mundo = rnd.choice(_MUNDOS)
    _gv = _GRAMATICA_VISUAL.get(estilo)
    gramatica = ("HOW THIS STYLE SHOWS UP IN A REAL PHOTOGRAPH (the scene must use this idea, adapted to the theme): " + _gv + ".\n"
                 "A generic pretty landscape or postcard (a lone tree, a field at sunset, a mountain, the sea, a road to the horizon) "
                 "fails the brief unless it carries this idea.\n\n") if _gv else ""
    prompt = _PROMPT.format(tema=tema, rotulo=_NOME_PSI.get(estilo, rotulo), conceito=conceito, gramatica=gramatica, pessoas=pessoas, mundo=mundo, loica=loica)
    for modelo in getattr(M, "GROQ_MODELOS", ()):
        try:
            corpo = {"model": modelo, "messages": [{"role": "user", "content": prompt}],
                     "max_tokens": 900, "temperature": 0.8}
            if modelo.startswith("openai/gpt-oss"):
                corpo["max_tokens"] = 2500
                corpo["reasoning_effort"] = "medium"
            r = requests.post(M.GROQ_URL,
                              headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                              json=corpo, timeout=40)
            r.raise_for_status()
            _txt = r.json()["choices"][0]["message"].get("content") or ""
            res = _extrair(_txt, permitir_louca=mesa, permitir_pessoa=not com_pessoa)
            if not res:
                print(f"[traducao_psi] {modelo}: resposta fora do formato ou com louca/pessoa: {_txt[:160]!r}")
            if res:
                res["pessoa_permitida"] = not com_pessoa
                print(f"[traducao_psi] {estilo} | mundo={mundo[:35]} | mecanismo={res['mecanismo'][:60]} | relacao={res['relacao'][:30]} | estilo_visivel={res.get('estilo_visivel', '')[:70]} | {res['sujeito'][:90]}")
                if len(_CACHE) > 200:
                    _CACHE.clear()
                _CACHE[chave] = res
                return res
        except Exception as e:
            print(f"[traducao_psi] {modelo} falhou: {e}")
    return None
