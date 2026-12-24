"""
python-api/estilos_novos_v99.py  —  v99  —  6 estilos novos + regras especificas por estilo

1) ESTILOS_V99: Ondas, Labirinto, Tempo, Mesa, Conexoes e Limite (mesmo formato do v72; entram em ESTILOS_NOVOS).
   Cada um traduz uma ideia psicologica (efeito que se espalha, confusao, passagem do tempo, encontro, ligacoes,
   protecao) e nao um objeto literal. Com a traducao do tema (traducao_psi) a cena vem do sentido do tema; as familias
   abaixo sao a reserva e tambem alimentam o "Com Ronilson".
2) REGRAS_ESTILOS: regra propria de cada estilo (o que evitar e o que garantir), ACRESCENTADA a regra geral em
   estilos_prompts_v71.montar. Vale para os 20 estilos poeticos/novos; Cinematic e Showcase ja tem a sua.
3) ACABAMENTO_NOVOS / MATERIAL_NOVOS / AMBIENTES_NOVOS: acabamento fotografico, material e cenario humano dos 6 novos
   (mesclados em estilos_acabamento_v88 e cenario_ronilson_v73).
Para desligar um estilo novo, apague a chave dele em ESTILOS_V99.
"""

ESTILOS_V99 = {
    # ───────────────────────── ONDAS ─────────────────────────
    "ripple": {
        "rotulo": "Repercussão",
        "v71": {
            "conceito": (
                "a photograph about how one small event spreads through a person: impact, reverberation and the slow "
                "settling afterwards. Concentric rings, soft undulations and gentle waves in small, tactile materials "
                "(a still basin, sand, cloth, tall grass, light), shown at tabletop or garden scale only, never the sea. "
                "The feeling is intensity rising and then calming, in the clinic palette with a warm dawn glow"
            ),
            "luz": (
                "low warm sunrise light skimming the rings so every ripple has a thin bright edge",
                "soft window light with delicate reflections moving across the surface",
                "cool teal ambience with one warm point of orange reflected in the rings",
                "diffused morning light with a gentle sparkle on the crests",
            ),
            "familias": {
                "agua_em_pequeno": {"g": "tensao vinculo tristeza visto", "s": (
                    "a single drop caught just after landing in a shallow dark ceramic basin, the first rings spreading, a pale dawn sky reflected",
                    "two sets of rings from two drops meeting and crossing in a shallow stone basin, calm and symmetrical",
                    "a glass bowl of still water with one slow ring widening around a floating sage leaf",
                )},
                "areia_e_marcas": {"g": "tensao vazio recomeco visto", "s": (
                    "fine pale sand in a wooden tray with concentric rings raked outward from one smooth stone",
                    "rings in sand fading toward the edges of a stone dish, the last ones almost smooth, soft raking light",
                    "a smooth sand surface with a single circular ripple pattern and one footprint-free calm area beside it",
                )},
                "tecido_em_onda": {"g": "tensao vinculo tristeza recomeco", "s": (
                    "a long linen cloth lifted by a breeze into slow waves, backlit by sunrise",
                    "teal silk fabric rippling in soft folds across a pale wooden surface, light running along the crests",
                    "a sheer white curtain forming one wide slow wave in front of a bright window",
                )},
                "campo_ao_vento": {"g": "recomeco novo_dia tensao autoestima", "s": (
                    "tall golden grass bending in one long wave across a meadow at sunrise, soft haze, no water",
                    "a wheat field with a slow wave of wind passing through it, warm backlight",
                )},
                "luz_que_vibra": {"g": "visto novo_dia vazio vinculo", "s": (
                    "rings of light cast on a plain wall by a glass of water in morning sun, softly moving",
                    "caustic ripples of dawn light across a pale plaster wall and a wooden shelf",
                )},
            },
            "onde": ("on a dark slate surface", "on aged oak", "on pale linen", "in a quiet garden corner", "against a soft teal wall"),
            "comp": ("close and calm, the rings filling the lower two thirds", "soft top-down angle on the rings", "low angle at the surface with shallow depth", "wide with generous calm space above"),
            "atmo": ("quiet, the intensity settling", "hushed, one small movement in a still world", "gentle, the surface slowly returning to calm"),
        },
    },
    # ───────────────────────── LABIRINTO ─────────────────────────
    "maze": {
        "rotulo": "Desorientação",
        "v71": {
            "conceito": (
                "a photograph about confusion, hard decisions and feeling lost, with the quiet sign that a way through exists: "
                "mazes and winding patterns made of real materials (stone, sand, wood, hedge, thread) seen from a calm angle, "
                "with one thin line or one warm light that suggests the way. The viewer feels understood, never trapped; "
                "no dead-end dread, no darkness"
            ),
            "luz": (
                "soft golden dawn light entering from one side of the pattern, long gentle shadows along the walls",
                "diffused morning light with a warm glow at the centre of the pattern",
                "low sunrise raking across the paths so every line is crisp",
                "cool teal shade with one warm point at the exit",
            ),
            "familias": {
                "labirinto_de_chao": {"g": "tensao tristeza visto recomeco", "s": (
                    "a walking labyrinth laid in pale stones on raked gravel, seen from a high angle, a warm glow at its centre, nobody on it",
                    "a spiral labyrinth drawn in sand with a path marked by small dark pebbles, soft raking sunrise light",
                    "a stone labyrinth pattern set into old paving, moss in the joints, one warm patch of sun at the centre",
                )},
                "maquete_de_mesa": {"g": "tensao vazio autoestima visto", "s": (
                    "a small hand-built maze of wooden blocks seen top-down, one thin gold thread tracing the way out",
                    "a maze cut from cream card on a dark table, a single bright line of light running through its paths",
                    "a shallow tray of sand with a hand-drawn maze and a smooth pebble waiting at the entrance",
                )},
                "jardim_de_sebes": {"g": "recomeco tristeza tensao novo_dia", "s": (
                    "a low clipped boxwood maze seen from above in morning mist, a warm light at the centre, no people",
                    "a garden maze of low hedges with a pale gravel path, golden dawn at the far end",
                )},
                "arcadas_repetidas": {"g": "vazio visto tensao recomeco", "s": (
                    "a plaster arcade of repeating arches casting rhythmic bands of light, one passage glowing brighter",
                    "a whitewashed passage branching in two directions, warm light on one of them",
                )},
                "fios_e_caminhos": {"g": "tensao vinculo recomeco visto", "s": (
                    "a tangled teal thread on dark linen that straightens into one clear gold line leaving the frame",
                    "a winding gold thread laid through a pattern of small stones like a path through a maze",
                )},
            },
            "onde": ("on pale gravel", "on dark wood", "on raked sand", "on aged stone paving", "on dark linen"),
            "comp": ("a high angle looking down on the pattern", "a soft top-down view with the entrance at lower left", "a three-quarter view with the centre glowing", "a wide framing with the pattern small and calm space around"),
            "atmo": ("patient and calm, the way is there to be found", "quiet attention, no hurry", "orderly and reassuring, never claustrophobic"),
        },
    },
    # ───────────────────────── TEMPO ─────────────────────────
    "time": {
        "rotulo": "Paciência",
        "v71": {
            "conceito": (
                "a photograph about time as the thing that heals, wears and asks for patience: waiting, grief that takes its "
                "time, the slow accumulation of care, the present moment. Shown through light that has moved, sand, patina, "
                "growth stages and slow change, never through a clock with readable numbers. Warm, gentle, unhurried, in the "
                "clinic palette"
            ),
            "luz": (
                "a low sunrise patch of light that has just reached the object, long soft shadows",
                "warm late-afternoon light with a soft glow and a slow falloff",
                "soft window light with floating dust motes catching the beam",
                "diffused morning light with a warm rim on the edges",
            ),
            "familias": {
                "areia_e_vidro": {"g": "tensao vazio tristeza visto", "s": (
                    "an old glass hourglass on a windowsill, the upper chamber half empty, backlit by dawn, no numbers anywhere",
                    "sand falling in a thin steady thread from one glass vessel into another, soft backlight",
                    "a small glass jar of pale sand beside a single smooth pebble on pale stone, quiet window light",
                )},
                "luz_que_passa": {"g": "visto vazio novo_dia recomeco", "s": (
                    "a wooden floor with three bands of sunlight lying at different positions, as if the light had slowly crossed the room, empty room",
                    "a garden sundial with a long soft shadow, dew on the surrounding grass, no numbers legible",
                    "a stripe of sun moving across a plain plaster wall, a plant shadow stretched along it",
                )},
                "ciclos_naturais": {"g": "recomeco tristeza novo_dia autoestima", "s": (
                    "one branch holding a green leaf, an amber leaf and a bare tip, soft dawn light",
                    "a bud, an open flower and a seed head of the same plant lined up on pale linen",
                    "a candle burned down halfway in a simple holder beside a fresh unlit one",
                )},
                "marcas_do_tempo": {"g": "autoestima vinculo tristeza visto", "s": (
                    "a worn stone step with a smooth shallow hollow made by years of use, warm morning light",
                    "an old ceramic cup with fine crazing in the glaze and a soft patina, resting on dark wood",
                    "a wooden table edge polished by years of hands, grain and small marks lit from the side",
                )},
                "espera": {"g": "tensao vazio tristeza novo_dia", "s": (
                    "a kettle steaming softly on a stove ring in a quiet kitchen at dawn, a cup waiting beside it",
                    "a loaf of dough rising under a linen cloth on a wooden board, window light",
                )},
            },
            "onde": ("on a wooden windowsill", "on aged oak", "on pale stone", "on a linen cloth", "in a quiet garden corner"),
            "comp": ("a calm centred composition with generous space", "side view at eye level with shallow depth", "a low angle with the light crossing the frame", "wide with the object small and the light large"),
            "atmo": ("unhurried, time passing gently", "still, patient, nothing to rush", "slow warmth, the day arriving"),
        },
    },
    # ───────────────────────── MESA ─────────────────────────
    "table": {
        "rotulo": "Encontro",
        "v71": {
            "conceito": (
                "a photograph about meeting, belonging and who is welcome: a table as the place where people share, or fail to "
                "share, food, silence and presence. Nobody in the frame; the people are implied by what is on the table "
                "(two cups, a place set for someone, bread broken in two). Warm, human, quiet, in the clinic palette, never "
                "a restaurant ad"
            ),
            "luz": (
                "soft morning window light falling across the tabletop with a warm edge",
                "warm lamp glow at dusk with cool teal shadows around the table",
                "diffused daylight with a faint warm rim on the ceramics",
                "low sunrise light raking along the wood grain",
            ),
            "familias": {
                "mesa_de_cozinha": {"g": "vinculo visto vazio recomeco", "s": (
                    "a wooden kitchen table by a window at sunrise with two cups of tea steaming, one chair pulled slightly out",
                    "two matching cups and a small teapot on a worn wooden table, soft light, a plant on the sill",
                )},
                "mesa_posta": {"g": "vinculo visto tristeza autoestima", "s": (
                    "a table set for two in plain teal and cream ceramics, one place already warm with steam, the other waiting",
                    "a long wooden table with several different cups and one clean empty place at its end",
                )},
                "partilha": {"g": "vinculo recomeco novo_dia autoestima", "s": (
                    "a loaf of bread broken in two halves on linen, a knife resting beside it, soft light",
                    "a pot of tea being poured into two cups, a thin curve of steam, no hands in the frame",
                )},
                "cadeiras_e_espaco": {"g": "vazio vinculo tristeza visto", "s": (
                    "two wooden chairs angled toward each other beside a small round table, a lamp glowing between them",
                    "a small table with one cup and a second cup placed on the opposite side, a window behind",
                )},
                "restos_de_encontro": {"g": "vinculo tristeza vazio visto", "s": (
                    "a table after a quiet conversation: two empty cups, a folded napkin, a sprig of sage, golden evening light",
                    "a wooden table with a single open notebook between two cups, soft lamp light",
                )},
            },
            "onde": ("in a quiet kitchen", "by a large window", "in a dim warm room", "on a sunlit porch", "against a soft sage wall"),
            "comp": ("a three-quarter view at table height", "a soft top-down view of the table", "a wide quiet view with the table in the lower third", "a close, intimate crop on the cups"),
            "atmo": ("warm, welcoming, unhurried", "a held silence that feels safe", "gentle company without anyone in the room"),
        },
    },
    # ───────────────────────── CONEXÕES ─────────────────────────
    "network": {
        "rotulo": "Conexão",
        "v71": {
            "conceito": (
                "a photograph about connections: memory, attention, how thoughts and people link to each other. Branching "
                "and linking patterns found in nature and craft (leaf veins, mycelium, branches, threads, small points of light "
                "joined by fine lines), delicate and precise, never a literal brain or computer graphic. Calm, luminous, "
                "intelligent, in the clinic palette with warm points of light"
            ),
            "luz": (
                "soft backlight making the fine veins and threads glow from within",
                "a warm dawn glow behind the branching pattern with cool teal around it",
                "low raking light that makes every fine line stand out",
                "diffused light with a few small warm points of orange at the junctions",
            ),
            "familias": {
                "veias_e_folhas": {"g": "visto autoestima recomeco vinculo", "s": (
                    "a single sage leaf backlit by dawn, its veins glowing like a delicate map",
                    "a translucent skeleton leaf with a fine network of veins on dark slate, a warm point of light at one junction",
                )},
                "micelio_e_raizes": {"g": "vinculo recomeco tristeza visto", "s": (
                    "fine white mycelium threads spreading through dark soil under a beam of warm light",
                    "tiny hair roots of a seedling spreading in a glass jar of soil, softly lit from behind",
                )},
                "galhos_e_ramificacao": {"g": "novo_dia recomeco autoestima vazio", "s": (
                    "bare branches branching against a teal-to-orange dawn sky, every twig sharp",
                    "frost veining a window pane in branching patterns, dawn light starting to warm it",
                )},
                "constelacao_de_pontos": {"g": "vinculo visto vazio tristeza", "s": (
                    "small glass beads joined by thin gold thread, laid like a constellation on dark linen, each bead holding a spark of light",
                    "tiny warm lights scattered on a deep navy surface, a few linked by fine lines of gold, calm and sparse",
                )},
                "fios_de_luz": {"g": "visto novo_dia vinculo tensao", "s": (
                    "thin beams of dawn light crossing dusty air in a loose lattice, a plain wall behind",
                    "a spiderweb beaded with dew between two branches, backlit by the first sun",
                )},
            },
            "onde": ("against a dark slate", "against deep navy", "on pale linen", "against a soft teal blur", "in a quiet garden corner"),
            "comp": ("close and detailed with shallow depth", "soft top-down on the pattern", "wide with the network small and calm space around", "a diagonal flow of the lines across the frame"),
            "atmo": ("delicate, precise and calm", "quiet intelligence, everything linked", "luminous and still"),
        },
    },
    # ───────────────────────── LIMITE ─────────────────────────
    "boundary": {
        "rotulo": "Limite",
        "v71": {
            "conceito": (
                "a photograph about boundaries as care, not rejection: a line, edge, gate or threshold that protects a "
                "warm, safe space and says where one person ends and another begins. Calm, firm and kind; the boundary is "
                "clear but never harsh, and the side it protects is lit warmly. No bars, no barbed wire, no chains, no "
                "heavy locks, no gloom; nobody in the frame"
            ),
            "luz": (
                "warm golden dawn light on the protected side, cooler soft teal shade on the other",
                "soft morning light along the line with a gentle shadow marking the edge",
                "diffused daylight with a warm glow beyond the boundary",
                "low sunrise raking across the edge so it reads clearly",
            ),
            "familias": {
                "cerca_e_portao": {"g": "tensao autoestima vinculo recomeco", "s": (
                    "a low wooden garden fence with a closed gate and a simple latch on the inside, a warm sunlit garden behind it",
                    "a whitewashed low wall with a closed wooden gate, a path of pale stones leading to a glowing garden beyond",
                )},
                "linha_no_chao": {"g": "tensao visto autoestima vazio", "s": (
                    "a clean line of pale stones dividing a courtyard, one side warmly sunlit, the other in soft shade",
                    "a thin gold line inlaid in an old stone floor, a patch of dawn light on one side of it",
                    "a straight line drawn in raked sand across a calm tray, a smooth stone resting on one side",
                )},
                "soleira_e_porta": {"g": "tensao vinculo autoestima tristeza", "s": (
                    "a closed wooden door with warm light glowing through its frosted glass pane, a doormat and a small plant outside",
                    "a doorstep of worn stone before a closed painted door, a lamp glowing softly inside, the street in cool shade",
                )},
                "borda_cuidada": {"g": "autoestima tensao novo_dia visto", "s": (
                    "a neatly clipped low hedge edge along a gravel path, sunlit on one side",
                    "the edge of a woven rug where it meets a bare wooden floor, warm light resting on the rug",
                )},
                "janela_fechada": {"g": "tristeza tensao vazio vinculo", "s": (
                    "a closed window with linen curtains and a warm lamp glowing behind the glass, a plant on the sill, blue dawn outside",
                    "a half-drawn curtain at a window, the room beyond warmly lit and quiet",
                )},
            },
            "onde": ("in a quiet garden", "in a stone courtyard", "on a wooden porch", "against a soft sage wall", "in a calm interior"),
            "comp": ("seen straight on with the line clear across the frame", "a low angle along the boundary", "a three-quarter view with the protected side glowing", "wide with calm space around"),
            "atmo": ("firm and kind, safe on one side", "calm certainty, nothing harsh", "quiet protection"),
        },
    },
}

REGRAS_ESTILOS = {
    "gold": "EMOTION RULES: a symbolic, non-literal composition about marks that stay and become part of the story, never a broken object being repaired; any warm accent is a subtle real sheen with tiny irregularities, never a flat yellow line, glitter or neon; the matter is matte, handmade and imperfect, never pristine or new; nothing reads as damage.",
    "smoke": "BRUMA RULES: soft atmosphere with translucent edges and believable slow fluid motion; no fire, no cigarette or incense-stick cliché, no explosion, no dirty haze over the whole frame; clear calm air stays open in the upper-left third; never a CGI swirl and never a visible source.",
    "ice": "ICE RULES: tabletop or small scale only; avoid the plain ice-cube cliché and any body of water; frost, glass, crystal and melting shown with believable transparency and refraction; one warm point of light shows the thaw beginning.",
    "floating": "FLOATING RULES: three to five objects only, each at believable real size and in sharp focus; no visible wires or supports, no motion blur, no scattered clutter; consistent soft shadows or none; generous empty space around every object.",
    "macro": "MACRO RULES: the subject is exactly the one described, not a dewdrop on a leaf by default; one sharp focal plane with creamy background; no confusing scale, no insects unless named; the detail must carry the meaning of the theme.",
    "museum": "MUSEUM RULES: one object, one empty frame or one pool of light only; no readable labels, plaques or text, no visitors, no crowded gallery; plain walls with real plaster texture; the light pool is precise and soft.",
    "sprout": "SPROUT RULES: one clear, tender living shoot in a believable place, small and fragile; never a lush jungle or crowded flower bed; the new growth is the only fresh green accent in the frame.",
    "roots": "ROOTS RULES: realistic roots, bark and trunk rings with warm light so depth feels safe; never gloomy, menacing or horror-like; no dead twisted trees.",
    "stone": "STONE RULES: matte natural stones with real weight, grain and imperfections; balance that is physically possible; no neon crystals or gemstones; the mood is steady and grounding.",
    "bluehour": "BLUE HOUR RULES: a smooth sky gradient from navy through teal to a thin warm orange line, without banding; no sea, no moon-and-stars cliché, no postcard skyline; quiet and intimate.",
    "shadow": "SHADOW RULES: only shadows of objects, plants and architecture, never of people; soft natural edges with detail kept in both light and shade; the wall or floor is plain and the shadow is the artwork.",
    "lamp": "LAMP RULES: one small warm light source with natural falloff and no blown-out highlights; no romantic-candlelit look and no fire-hazard imagery; the surrounding dusk stays navy and teal, never pure black.",
    "thread": "THREAD RULES: real fibres (sewing thread, embroidery floss or wool yarn) with one gold thread as the accent; never rope, cord or cable, never anything hanging, looped or knotted into a shape; no cartoonish tangles; loose ends visible; a spiderweb only if the subject names one.",
    "mirror": "MIRROR RULES: reflections show only light, sky, plants or empty walls, never a person, face or silhouette; no fun-house distortion; the glass looks real with edges, thickness and tiny dust.",
    "paper": "PAPER RULES: blank pages or abstract marks only, no readable letters, numbers or words; real paper fibre and folds; no cluttered desk.",
    "mosaic": "MOSAIC RULES: pieces fit with deliberate rhythm; real glaze, glass or fabric texture; one gap or one gold piece carries the story; no kaleidoscope or psychedelic pattern.",
    "shelter": "SHELTER RULES: a lived-in, safe place with nobody in it, at small human scale with warm light from inside; no catalogue staging, no fairy-tale cottage, no gloom.",
    "path": "PATH RULES: the path is clearly walkable and unhurried with light ahead; no figure on it; no cliff edge or dark forest dread; ground texture clearly visible.",
    "watercolor": "WATERCOLOR RULES: entirely abstract, with no objects, landscape, figures or text hidden in the washes; real paper grain and natural pigment pooling; calm, never chaotic.",
    "ripple": "RIPPLE RULES: tabletop or garden scale only, never the sea or a lake; the rings are clean, concentric and believable; one small cause and a calm settling effect.",
    "maze": "MAZE RULES: seen from a calm angle with a clear hint of a way through; never a dark or claustrophobic maze; no figure inside it; real materials such as stone, sand, wood or hedge.",
    "time": "TIME RULES: no clock face with readable numbers or hands showing a time; time is shown by moved light, sand, patina or growth stages; warm and unhurried.",
    "table": "TABLE RULES: nobody in the frame; the people are implied by cups, plates and chairs; plain handmade ceramics, never a restaurant or advertising look; real wood grain.",
    "network": "NETWORK RULES: branching patterns from nature or craft only (veins, mycelium, branches, thread, small lights); never a literal brain, neurons diagram, circuit or digital graphic; delicate and precise.",
    "boundary": "BOUNDARY RULES: the boundary reads clearly but kindly; no bars, barbed wire, chains, heavy padlocks or prison look; the protected side is warm and lit; nobody in the frame.",
}

ACABAMENTO_NOVOS = {
    "ripple": (
        "sophisticated fine-art still life photography, 100mm macro-capable lens, shallow depth of field with the nearest rings "
        "tack-sharp, believable specular edges on every ripple, authentic ceramic, sand and linen texture, elegant cool tones with "
        "one warm point of light, soft shadows, balanced contrast, premium photographic appearance, high definition, authentic "
        "photographic realism, without artificial appearance"
    ),
    "maze": (
        "sophisticated fine-art photography, 50mm lens from a high calm angle, crisp lines with a gentle falloff at the edges, "
        "authentic stone, sand, wood and hedge texture, soft natural light with long gentle shadows, elegant muted tones, "
        "balanced contrast, premium photographic appearance, high definition, authentic photographic realism, without "
        "artificial appearance"
    ),
    "time": (
        "sophisticated still life photography with a cinematic feel, 85mm lens, shallow depth of field, authentic glass, sand, "
        "stone and patina detail, soft window light with natural dust motes, elegant warm tones, soft shadows, balanced "
        "contrast, premium photographic appearance, high definition, authentic photographic realism, without artificial "
        "appearance"
    ),
    "table": (
        "sophisticated editorial still life photography, 50mm lens, shallow-to-moderate depth of field, authentic wood grain, "
        "handmade ceramic glaze and linen texture, soft window light with natural falloff, elegant warm-and-cool tones, soft "
        "shadows, balanced contrast, premium photographic appearance, high definition, authentic photographic realism, never "
        "an advertisement, without artificial appearance"
    ),
    "network": (
        "sophisticated fine-art macro photography, 90mm macro lens, shallow depth of field with the finest lines tack-sharp, "
        "translucent backlit detail, authentic leaf, thread and soil texture, elegant tones with small warm points of light, "
        "soft shadows, balanced contrast, premium photographic appearance, high definition, authentic photographic realism, "
        "without artificial appearance"
    ),
    "boundary": (
        "sophisticated architectural and garden photography, 35mm lens, moderate depth of field, authentic wood, plaster, "
        "stone and gravel texture, warm light on the protected side and soft cool shade on the other, elegant tones, soft "
        "shadows, balanced contrast, premium photographic appearance, high definition, authentic photographic realism, "
        "without artificial appearance"
    ),
}

MATERIAL_NOVOS = {
    "ripple": "crisp believable ripples with clean specular edges, authentic ceramic, sand and linen texture",
    "maze": "authentic stone, sand, wood and hedge texture, crisp lines with natural shadows",
    "time": "authentic glass, sand, stone and patina detail with soft natural dust in the light",
    "table": "authentic wood grain, handmade ceramic glaze and linen texture, never an advertising look",
    "network": "translucent backlit veins and fine threads, authentic leaf, soil and fibre texture",
    "boundary": "authentic wood, plaster, stone and gravel texture, warm light on the protected side",
}

AMBIENTES_NOVOS = {
    "ripple": (
        "a sunlit porch with a sheer white curtain at the left forming one wide slow wave in the breeze, a wide wooden deck in front, soft sunrise",
        "a raked sand garden at dawn with concentric rings raked around a stone on the left, a pale gravel path in front",
        "a sunlit meadow edge where tall grass bends in one long wave on the left, a mown path in front",
    ),
    "maze": (
        "a walking labyrinth of pale stones laid on gravel on the left of a quiet courtyard, a wide gravel foreground, morning light",
        "a low clipped garden maze at the left with a wide gravel path in front, soft mist, warm light at its centre",
        "a plaster arcade of repeating arches on the left with a wide stone floor and rhythmic bands of light",
    ),
    "time": (
        "a quiet stone terrace at sunrise with a garden sundial on the left and a long soft shadow across the flagstones",
        "a bright room with a wooden floor where bands of sunlight lie across the boards from a tall window on the left",
        "a garden path beside an old stone wall on the left with a worn stone step and warm morning light",
    ),
    "table": (
        "a sunlit porch with a wooden table set with two teacups on the left, a wide wooden deck in front, morning light",
        "a kitchen with a long wooden table along the left wall holding cups and bread, big window, wooden floor",
        "a garden terrace with a small stone table at left set for tea, gravel ground, soft dawn",
    ),
    "network": (
        "a garden path beneath bare branching trees on the left against a teal-to-orange dawn sky, packed earth ground",
        "a stone wall on the left covered with fine veins of ivy and lichen in soft light, a path in front",
        "a woodland edge with a delicate spiderweb beaded with dew between shrubs on the left, a mown path",
    ),
    "boundary": (
        "a low whitewashed garden wall on the left with a closed wooden gate and a warm sunlit garden beyond, flagstone path in front",
        "a stone courtyard divided by a clean line of pale stones across the floor, the left side warmly sunlit, a wide open ground on the right",
        "a wooden fence with a latched gate along the left of a sunlit garden path, gravel ground, dawn light",
    ),
}
