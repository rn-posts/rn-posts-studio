import { useState, useRef } from "react";
import TituloEditor from "./TituloEditor";  // v79: editor local do título
import { db } from "../firebase";
import { collection, addDoc, doc, updateDoc, serverTimestamp } from "firebase/firestore";

const RENDER_URL = import.meta.env.DEV
  ? (import.meta.env.VITE_RENDER_URL || "http://localhost:5000")
  : "";

// v41: estilos visuais selecionáveis antes de gerar o card (enviados como `estilo`).
// grupo "cena" = imagem-metáfora criada com a paleta; "pessoa" = foto do Ronilson com fundo novo.
const ESTILOS = [
  { id: "",          grupo: "base", label: "Automático",   desc: "Padrão: foto do banco de imagens, como sempre." },
  { id: "cinematic", grupo: "cena", label: "🎬 Cinematic", desc: "/cinematic — visual cinematográfico sofisticado, iluminação dramática e natural, luz suave e volumétrica, profundidade de campo, contraste equilibrado, composição de filme, enquadramento profissional, atmosfera envolvente, textura realista, tons elegantes, sombras suaves, aparência fotográfica premium, lente cinematográfica, bokeh sutil, alta definição, sem aparência artificial." },
  { id: "showcase",  grupo: "cena", label: "📸 Showcase",  desc: "/showcase — apresentação premium do elemento principal, composição limpa e sofisticada, foco absoluto no objeto ou personagem, iluminação de estúdio cuidadosamente posicionada, fundo elegante e discreto, profundidade visual, detalhes nítidos, aparência profissional, estética de campanha publicitária, realismo elevado, acabamento premium, composição visual equilibrada." },
  { id: "gold",      grupo: "cena", label: "✦ Kintsugi",   desc: "/gold — Kintsugi como metáfora psicológica: a marca que fica e passa a fazer parte da história, a ferida que não precisa ser escondida para ter valor, a integração do que doeu. Laca dourada real com brilho sutil e irregularidades, nunca uma linha amarela chapada, aplicada sobre o que o tema pede e não só sobre algo quebrado. Luz suave de amanhecer, textura artesanal e imperfeita, fundo calmo em marinho, petróleo e sálvia. Trauma, luto, recomeço e aceitação." },
  { id: "smoke",     grupo: "cena", label: "🌫 Fumaça",     desc: "/smoke — o que pesa por dentro se dissolvendo e abrindo espaço: pensamentos acelerados que perdem força, a ansiedade que não se resolve mas se solta. Vapor translúcido com movimento lento e crível, sem fogo, sem cigarro e sem aspecto de computação gráfica, luz suave por trás e ar limpo e calmo no terço superior esquerdo. Tons de petróleo e marinho com um ponto de luz quente. Ansiedade, ruminação e sobrecarga mental." },
  { id: "portal",    grupo: "cena", label: "🚪 Portal",    desc: "/portal — a passagem entre o que a pessoa conhece e o que ainda não sabe: a hesitação diante do primeiro passo, o medo de pedir ajuda, o acolhimento do outro lado. Porta, arco ou abertura com luz de amanhecer vindo de dentro, convidativa e nunca ameaçadora, em escala humana e sem ninguém em cena. Materiais reais como pedra, madeira e reboco, luz volumétrica suave e sombras longas. Primeira consulta, recomeço e decisão de mudar." },
  { id: "ice",       grupo: "cena", label: "🧊 Gelo",      desc: "/ice — a emoção congelada que começa a descongelar: o entorpecimento depois da perda, a depressão que anestesia, o primeiro sinal de calor. Geada, vidro embaçado, cristal ou neve derretendo em escala de mesa, com transparência e refração críveis, sem cubo de gelo clássico e sem corpos d'água. Um único ponto de luz quente mostra o degelo começando. Luto, depressão e entorpecimento emocional." },
  { id: "floating",  grupo: "cena", label: "🍃 Flutuante", desc: "/floating — poucos elementos suspensos que representam as forças em jogo na mente: o que pesa, o que sustenta, o que falta, o que ficou solto. Três a cinco objetos em escala real e bem nítidos, sem fios visíveis nem desfoque de movimento, com muito espaço vazio em volta de cada um e sombras suaves e coerentes. Composição calma em tons de marinho, petróleo e sálvia. Sobrecarga, equilíbrio e perda de chão." },
  { id: "macro",     grupo: "cena", label: "🔍 Macro",     desc: "/macro — o detalhe mínimo que carrega o significado inteiro do tema: uma fresta, um fio, uma textura, uma ausência que só aparece de perto. Lente macro com um único plano nítido e fundo cremoso, escala sem confusão, sem inseto nem gota de orvalho por padrão. Luz de contra suave que realça a estrutura, tons elegantes e acabamento premium. Sutileza, cuidado e o que passa despercebido." },
  { id: "museum",    grupo: "cena", label: "🖼 Museu",     desc: "/museum — o tema tratado como obra, com dignidade: um objeto, um quadro vazio ou uma poça de luz exposta como se merecesse atenção, porque o que a pessoa sente também merece. Parede lisa com textura real de reboco, luz precisa e suave, sem placas, sem texto legível e sem visitantes. Composição de galeria silenciosa em tons discretos. Autovalor, memória e o que merece ser olhado." },
  { id: "sprout",    grupo: "cena", label: "🌱 Broto",     desc: "/sprout — o que volta a crescer depois da crise, frágil e persistente: a esperança que não faz barulho, a vida que insiste em lugares improváveis. Um único broto tenro em lugar crível (fresta, xícara, tronco, beira de janela), nunca uma mata cheia, com luz dourada de amanhecer que deixa as folhas translúcidas e faz do broto o único verde fresco do quadro. Recomeço, esperança e recuperação." },
  { id: "roots",     grupo: "cena", label: "🌳 Raízes",    desc: "/roots — o que sustenta e vem de longe: a história familiar que moldou a pessoa, o pertencimento, a base invisível que segura quando tudo balança. Raízes, anéis de tronco e casca reais sob luz quente que dá sensação de segurança, nunca sombrias ou ameaçadoras. Textura rica, tons terrosos com marinho e sálvia. Família, origem, pertencimento e estabilidade." },
  { id: "stone",     grupo: "cena", label: "🪨 Pedra",     desc: "/stone — peso e ancoragem: o que firma quando tudo oscila, a presença que acalma o corpo no meio do pânico. Pedras naturais foscas com peso, veios e imperfeições, equilíbrio fisicamente possível, sem cristais neon nem gemas. Luz suave lateral, fundo calmo em petróleo e marinho, sensação de estabilidade. Ansiedade, pânico e aterramento." },
  { id: "bluehour",  grupo: "cena", label: "🌅 Hora azul", desc: "/bluehour — a travessia entre a noite difícil e o amanhecer, o momento em que ainda dói mas já clareia: insônia, espera, esperança que chega devagar. Degradê suave do marinho ao petróleo até uma linha fina de laranja quente, sem faixas, sem mar, sem lua e estrelas de cartão-postal. Atmosfera íntima e silenciosa. Insônia, luto e transição." },
  { id: "shadow",    grupo: "cena", label: "🌓 Sombra e luz", desc: "/shadow — luz e sombra mostrando o que ainda não se vê em si: a ambivalência, o que a pessoa esconde de si mesma, as partes em penumbra. Só sombras de objetos, plantas e arquitetura (nunca de pessoas), com bordas suaves e detalhe preservado dos dois lados, parede ou chão liso como tela. Contraste elegante e calmo. Autoconhecimento e ambivalência." },
  { id: "lamp",      grupo: "cena", label: "🕯 Abrigo de luz", desc: "/lamp — a pequena luz que faz companhia no escuro: a presença silenciosa de quem fica, o acolhimento que não pede nada. Uma única fonte quente com queda natural, sem estouro de brilho e sem clima romântico de vela, numa penumbra de marinho e petróleo que nunca vira preto. Sensação de abrigo e calma. Luto, solidão e cuidado." },
  { id: "thread",    grupo: "cena", label: "🧶 Fio e tecido", desc: "/thread — nós, laços e tramas que o tema descreve: o que prende, o que une, o que se desfaz e pode ser reorganizado. Fibras e nós reais, com um único fio dourado como destaque e pontas soltas visíveis, sem emaranhado de desenho animado nem teia de aranha. Luz suave com textura tátil e tons de marinho e sálvia. Vínculos, ansiedade e padrões que se repetem." },
  { id: "mirror",    grupo: "cena", label: "🪞 Espelho",   desc: "/mirror — como a pessoa se vê e como acredita ser vista: a autoimagem, a identidade, a distância entre o que se mostra e o que se sente. Espelhos e superfícies que refletem apenas luz, céu, plantas ou paredes vazias, nunca pessoas, rostos ou silhuetas, com vidro de aparência real (bordas, espessura, poeira fina) e sem distorção de parque de diversões. Autoimagem, identidade e autoestima." },
  { id: "paper",     grupo: "cena", label: "📓 Papel",     desc: "/paper — o espaço em branco onde o sentimento ganha forma: escrever para elaborar, dobrar, rasurar, recomeçar a página. Papel com fibra e dobras reais, páginas em branco ou marcas abstratas, sem letras, números ou palavras legíveis e sem mesa bagunçada. Luz suave de janela e tons de creme, marinho e sálvia. Escrita terapêutica, elaboração e expressão." },
  { id: "mosaic",    grupo: "cena", label: "🧩 Mosaico",   desc: "/mosaic — partes diferentes de si se organizando num todo: integrar o que parecia não combinar, aceitar as peças que faltam. Cerâmica, vidro ou tecido com esmalte e textura reais, ritmo deliberado, uma lacuna ou uma peça dourada contando a história, sem caleidoscópio nem padrão psicodélico. Luz suave e tons da paleta da clínica. Integração, identidade e partes de si." },
  { id: "shelter",   grupo: "cena", label: "🏠 Refúgio",   desc: "/shelter — o lugar interno de segurança: o canto onde o corpo descansa, a infância que protegeu, o autocuidado como abrigo. Ambiente vivido em escala humana, com luz quente vinda de dentro, sem ninguém em cena, sem cara de catálogo nem chalé de conto de fadas. Tons de sálvia, creme e petróleo e sensação de aconchego. Proteção, descanso e autocuidado." },
  { id: "path",      grupo: "cena", label: "🛤 Caminho",   desc: "/path — o processo terapêutico em movimento: avançar sem pressa, uma etapa de cada vez, com luz à frente. Caminho claramente transitável com a textura do chão visível, sem figura humana, sem penhasco e sem floresta ameaçadora. Luz de manhã ao fundo, tons calmos e sensação de constância. Processo, perseverança e seguir em frente." },
  { id: "watercolor", grupo: "cena", label: "🎨 Aquarela", desc: "/watercolor — abstrato puro para emoções que ainda não têm nome: cor, fluxo e pigmento guiados pela emoção central do tema, sem objetos, paisagem, figuras ou texto escondidos nas manchas. Papel com grão real, pigmento empoçando naturalmente, teal, marinho e sálvia com fios de dourado. Calmo, nunca caótico. Emoções difusas e sem nome." },
  { id: "ripple",    grupo: "cena", label: "🌊 Ondas",     desc: "/ripple — como um acontecimento pequeno repercute por dentro e depois assenta: o impacto de uma notícia, uma frase ou uma perda, e o tempo que a calma leva para voltar. Anéis concêntricos e ondulações em escala de mesa ou jardim (bacia rasa, areia, tecido, capim ao vento), nunca o mar. Luz baixa de amanhecer com um ponto quente. Impacto emocional, intensidade e acomodação." },
  { id: "maze",      grupo: "cena", label: "🌀 Labirinto", desc: "/maze — a confusão de quem tem uma decisão difícil e se sente perdido, com o sinal discreto de que existe caminho. Labirinto de pedra, areia, madeira ou sebe visto de um ângulo calmo, com um fio ou uma luz sugerindo a saída, nunca escuro nem claustrofóbico e sem ninguém dentro. Luz dourada suave e texturas reais. Indecisão, confusão e orientação." },
  { id: "time",      grupo: "cena", label: "⏳ Tempo",      desc: "/time — o tempo que cura, desgasta e pede paciência: o luto que tem seu ritmo, o cuidado acumulado, o presente que só existe agora. Luz que se moveu, areia, pátina e estágios de crescimento no lugar de um relógio com números. Calor suave, sem pressa, com poeira fina na luz e tons quentes da paleta. Espera, luto e aceitação." },
  { id: "table",     grupo: "cena", label: "🍽 Mesa",       desc: "/table — encontro e pertencimento: quem é bem-vindo, o que se divide e o que fica sem ser dito. Ninguém em cena; as pessoas aparecem no que a mesa sugere (duas xícaras, um lugar posto, um pão partido), em cerâmica artesanal e madeira real, nunca com cara de restaurante ou anúncio. Luz de janela morna. Vínculos, família e presença." },
  { id: "network",   grupo: "cena", label: "🔗 Conexões",   desc: "/network — ligações entre pensamentos, memórias e pessoas: como a atenção se prende, como uma lembrança chama outra, como um vínculo sustenta outro. Padrões de ramificação da natureza e do artesanato (nervuras, micélio, galhos, fios, pontos de luz), delicados e precisos, nunca cérebro literal, circuito ou gráfico digital. Luz de contra que faz as linhas brilharem. Atenção, memória e conexão." },
  { id: "boundary",  grupo: "cena", label: "🧱 Limite",     desc: "/boundary — o limite como cuidado e não como rejeição: o lugar onde uma pessoa termina e outra começa, o direito de dizer não. Linha, cerca, portão ou soleira firme e gentil que protege um lado acolhedor e aquecido, sem grades, arame, correntes, cadeados pesados nem aspecto de prisão, e sem ninguém em cena. Luz quente do lado protegido. Limites, autopreservação e respeito." },
];
const GRUPOS_ESTILO = [
  { grupo: "base", titulo: "" },
  { grupo: "cena", titulo: "Estilos Visuais & Metáforas (IA com a paleta da clínica)" },
];

function abrirTamanhoReal(previewUrl) {
  try {
    if (previewUrl.startsWith("data:")) {
      const [header, data] = previewUrl.split(",");
      const mime = header.match(/:(.*?);/)[1];
      const bin  = atob(data);
      const arr  = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
      const blob    = new Blob([arr], { type: mime });
      const blobUrl = URL.createObjectURL(blob);
      const janela  = window.open(blobUrl, "_blank");
      if (janela) janela.addEventListener("load", () => URL.revokeObjectURL(blobUrl));
    } else {
      window.open(previewUrl, "_blank");
    }
  } catch (e) {
    console.error("Erro ao abrir preview:", e);
  }
}

// Insere um símbolo no início de uma nova linha no textarea
function inserirSimbolo(valor, cursor, simbolo, setTema, ref) {
  const antes  = valor.substring(0, cursor);
  const depois = valor.substring(cursor);
  // Se o cursor está no meio de uma linha, quebra a linha antes
  const prefixo = antes.length > 0 && !antes.endsWith("\n") ? "\n" : "";
  const novo    = antes + prefixo + simbolo + depois;
  setTema(novo);
  // Reposiciona o cursor após o símbolo inserido
  setTimeout(() => {
    if (ref.current) {
      const pos = (antes + prefixo + simbolo).length;
      ref.current.selectionStart = pos;
      ref.current.selectionEnd   = pos;
      ref.current.focus();
    }
  }, 0);
}

// Pré-visualização do que cada linha vai gerar no card
function PreviewLinhas({ tema }) {
  if (!tema.trim()) return null;
  const linhas = tema.split("\n").filter(l => l.trim());
  return (
    <div style={{ marginTop: "0.5rem", display: "flex", flexDirection: "column", gap: "0.2rem" }}>
      {linhas.map((linha, i) => {
        const l = linha.trim();
        let estilo = "normal";
        let icone  = "✦";
        let cor    = "var(--branco, #f4f6f8)";
        let fundo  = "transparent";
        let label  = "Agilera";
        if (l.startsWith(":")) { estilo = "malgun";      icone = ":"; cor = "#aac9d0"; label = "Malgun"; }
        if (l.startsWith("*")) { estilo = "agilera_est"; icone = "*"; cor = "var(--laranja, #F9AB0B)"; label = "Agilera estilizada"; }
        if (l.startsWith("-")) { estilo = "fundo";       icone = "-"; cor = "var(--marinho, #024059)"; fundo = "var(--laranja, #F9AB0B)"; label = "Fundo preenchido"; }
        const texto = l.replace(/^[:*-]/, "").trim() || "(vazio)";
        return (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.74rem" }}>
            <span style={{
              fontFamily: "monospace", fontWeight: 700, fontSize: "0.9rem",
              color: "var(--laranja, #F9AB0B)", minWidth: 14,
            }}>{icone}</span>
            <span style={{
              background: fundo, color: cor,
              padding: fundo !== "transparent" ? "1px 8px" : "0",
              borderRadius: 4, fontWeight: estilo === "malgun" ? 400 : 600,
              fontStyle: estilo === "agilera_est" ? "italic" : "normal",
              letterSpacing: estilo === "agilera_est" ? "0.12em" : "normal",
              opacity: texto === "(vazio)" ? 0.4 : 1,
            }}>{texto}</span>
            <span style={{ color: "var(--texto-suave, #888)", fontSize: "0.68rem" }}>({label})</span>
          </div>
        );
      })}
    </div>
  );
}

export default function PostEditor({ post, onClose, onNotify }) {
  const isEdit = Boolean(post);

  const [tema,          setTema]          = useState(post?.tema || "");
  const [legenda,       setLegenda]       = useState(post?.legenda || "");
  const [previewUrl,    setPreviewUrl]    = useState(post?.cloudinaryUrl || "");
  const [modo,          setModo]          = useState(post?.modo || "manual");
  const [dadosCard,     setDadosCard]     = useState(null);
  const [estilo,         setEstilo]        = useState("");
  const [comRonilson,    setComRonilson]   = useState(false);

  // v76: revisão automática + ajuste manual do título
  const [qa,            setQa]            = useState(null);
  const [ajustavel,     setAjustavel]     = useState(false);
  const [caixa,         setCaixa]         = useState(null);
  const [ajuste,        setAjuste]        = useState({ escala: 1, dx: 0, dy: 0, cor: "", palavras: {} });
  const [loadingAjuste, setLoadingAjuste] = useState(false);
  const [arrasto,       setArrasto]       = useState(null);
  const [redim,         setRedim]         = useState(null);  // v77: redimensionar a caixa do título
  const [palavras,      setPalavras]      = useState([]);    // v78: palavras do título (cor/tamanho por palavra)
  const [palavraSel,    setPalavraSel]    = useState("");
  const [editando,      setEditando]      = useState(false); // v79: editor local do título aberto

  const [loadingCard,    setLoadingCard]    = useState(false);
  const [loadingLegenda, setLoadingLegenda] = useState(false);
  const [loadingAprovar, setLoadingAprovar] = useState(false);

  const temaRef = useRef(null);

  const getCursor = () => temaRef.current?.selectionStart ?? tema.length;

  const handleGerarLegenda = async () => {
    if (!tema.trim()) { onNotify("Informe o tema.", "error"); return; }
    setLoadingLegenda(true);
    try {
      const res  = await fetch(`${RENDER_URL}/gerar-legenda`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tema }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.erro || "Erro ao gerar legenda");
      setLegenda(data.legenda);
      onNotify("Legenda gerada ✓");
    } catch (e) {
      onNotify(e.message, "error");
    } finally {
      setLoadingLegenda(false);
    }
  };

  const handleGerarCard = async () => {
    if (!tema.trim()) { onNotify("Informe o tema.", "error"); return; }
    setLoadingCard(true);
    setDadosCard(null);
    setPreviewUrl("");
    try {
      // v45: estilo escolhido -> rota propria (/preview-card-estilo); "Automático" segue
      // na rota de sempre (/preview-card), que nao conhece os estilos.
      // v57: "Com Ronilson" (foto sem fundo integrada ao cenario) usa a mesma rota de estilos.
      const rota = (estilo || comRonilson) ? "/preview-card-estilo" : "/preview-card";
      const res = await fetch(`${RENDER_URL}${rota}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify((estilo || comRonilson)
          ? { tema, legenda: legenda || "", estilo, ...(comRonilson ? { com_ronilson: true } : {}) }
          : { tema, legenda: legenda || "" }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.erro || "Erro ao gerar card");
      setDadosCard(data);
      setPreviewUrl(data.preview_url);
      setQa(data.qa || null);                 // v76
      setAjustavel(Boolean(data.ajustavel));
      setCaixa(data.caixa || null);
      setAjuste({ escala: 1, dx: 0, dy: 0, cor: "", palavras: {} });
      setPalavras(data.palavras || []);
      setPalavraSel("");
      setLegenda(data.legenda);
      if (data.aviso_estilo) onNotify(data.aviso_estilo, "error");
      else if (data.aviso_legenda) onNotify("Card gerado, mas a legenda automática falhou: " + String(data.aviso_legenda).slice(0, 220), "error");
      else onNotify("Card gerado — revise e aprove ✓");
    } catch (e) {
      onNotify(e.message, "error");
    } finally {
      setLoadingCard(false);
    }
  };

  // v76: reenvia o título ao servidor com o ajuste pedido (tamanho/cor/posição) ou sorteia outra composição
  const ajustarCard = async (patch, acao = "ajustar") => {
    if (!dadosCard || loadingAjuste) return;
    const { tema: temaPatch, ...restoPatch } = patch || {};  // v80: tema editado (Enter/Backspace) vai ao servidor, não fica no ajuste
    const proximo = acao === "novo_texto"
      ? { escala: 1, dx: 0, dy: 0, cor: "", palavras: {} }
      : { ...ajuste, ...restoPatch };
    setLoadingAjuste(true);
    try {
      const res = await fetch(`${RENDER_URL}/ajustar-card`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ card_id: dadosCard.card_id, acao, ...proximo, ...(temaPatch ? { tema: temaPatch } : {}) }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.erro || "Erro ao ajustar o título");
      setPreviewUrl(data.preview_url);
      setQa(data.qa || null);
      setCaixa(data.caixa || null);
      if (data.palavras) setPalavras(data.palavras);
      setAjuste(proximo);
      if (temaPatch) setTema(temaPatch);
    } catch (e) {
      onNotify(e.message, "error");
    } finally {
      setLoadingAjuste(false);
    }
  };

  const iniciarArrasto = (e) => {
    if (!ajustavel || loadingAjuste) return;
    e.preventDefault();
    e.stopPropagation();
    if (e.currentTarget.setPointerCapture) e.currentTarget.setPointerCapture(e.pointerId);
    const larg = e.currentTarget.parentElement.getBoundingClientRect().width || 1;
    setArrasto({ x0: e.clientX, y0: e.clientY, dx: 0, dy: 0, fator: 1080 / larg });
  };
  const moverArrasto = (e) => {
    if (!arrasto) return;
    setArrasto(a => (a ? { ...a, dx: e.clientX - a.x0, dy: e.clientY - a.y0 } : a));
  };
  const soltarArrasto = () => {
    if (!arrasto) return;
    const { dx, dy, fator } = arrasto;
    setArrasto(null);
    if (Math.abs(dx) + Math.abs(dy) < 4) return;
    ajustarCard({ dx: Math.round(ajuste.dx + dx * fator), dy: Math.round(ajuste.dy + dy * fator) });
  };

  // v77: redimensionar a caixa do título pelas abas e quinas (o texto cresce/encolhe junto)
  const calcRedim = (r, cx) => {
    const ddx = r.dx * r.fator, ddy = r.dy * r.fator;
    const { x, y, w, h } = cx;
    const hd = r.h;
    const sx = hd.includes("e") ? (w + ddx) / w : hd.includes("w") ? (w - ddx) / w : null;
    const sy = hd.includes("s") ? (h + ddy) / h : hd.includes("n") ? (h - ddy) / h : null;
    let s = (sx !== null && sy !== null)
      ? Math.sqrt(Math.max(0.05, sx) * Math.max(0.05, sy))
      : (sx !== null ? sx : sy);
    s = Math.min(2, Math.max(0.5, s || 1));
    return {
      x: hd.includes("w") ? x + w - w * s : x,
      y: hd.includes("n") ? y + h - h * s : y,
      w: w * s, h: h * s, s,
    };
  };
  const iniciarRedim = (hd) => (e) => {
    if (!ajustavel || loadingAjuste) return;
    e.preventDefault();
    e.stopPropagation();
    if (e.currentTarget.setPointerCapture) e.currentTarget.setPointerCapture(e.pointerId);
    const larg = e.currentTarget.parentElement.parentElement.getBoundingClientRect().width || 1;
    setRedim({ h: hd, x0: e.clientX, y0: e.clientY, dx: 0, dy: 0, fator: 1080 / larg });
  };
  const moverRedim = (e) => {
    if (!redim) return;
    setRedim(r => (r ? { ...r, dx: e.clientX - r.x0, dy: e.clientY - r.y0 } : r));
  };
  const soltarRedim = () => {
    if (!redim || !caixa) return;
    const nb = calcRedim(redim, caixa);
    setRedim(null);
    if (Math.abs(nb.s - 1) < 0.02) return;
    ajustarCard({
      escala: Math.min(1.6, Math.max(0.5, +(ajuste.escala * nb.s).toFixed(3))),
      dx: Math.round(ajuste.dx + (nb.x - caixa.x)),
      dy: Math.round(ajuste.dy + (nb.y - caixa.y)),
    });
  };
  const caixaVisivel = (redim && caixa) ? calcRedim(redim, caixa) : caixa;
  const CURSOR_REDIM = { nw: "nwse-resize", se: "nwse-resize", ne: "nesw-resize", sw: "nesw-resize",
                        n: "ns-resize", s: "ns-resize", e: "ew-resize", w: "ew-resize" };

  // v79: clicar na caixa tracejada abre o editor local (mover, alças, cor/tamanho por palavra; aplica ao clicar fora)
  // v83: o editor local compôs e guardou a imagem final (edição manual soberana): só atualiza a tela
  const manualAplicado = (d) => {
    setPreviewUrl(d.preview_url);
    setQa(d.qa || null);
    setCaixa(d.caixa || null);
    if (d.palavras) setPalavras(d.palavras);
    setAjuste({ escala: 1, dx: 0, dy: 0, cor: "", palavras: {} });
    setPalavraSel("");
  };

  const abrirEditor = (e) => {
    if (e && e.preventDefault) { e.preventDefault(); e.stopPropagation(); }
    if (ajustavel && !loadingAjuste) setEditando(true);
  };

  // v78: cor/tamanho de UMA palavra do título (vale para todas as ocorrências dela)
  const setEstiloPalavra = (chave, patch) => {
    const mapa = { ...(ajuste.palavras || {}) };
    const novo = { ...(mapa[chave] || {}), ...patch };
    const semCor = !novo.cor;
    const semEscala = !novo.escala || Math.abs(novo.escala - 1) < 0.01;
    if (semCor && semEscala) delete mapa[chave];
    else mapa[chave] = novo;
    ajustarCard({ palavras: mapa });
  };

  const estiloBtnAj = (ativo = false) => ({
    fontSize: "0.76rem", padding: "3px 10px", borderRadius: 999,
    cursor: loadingAjuste ? "wait" : "pointer",
    border: ativo ? "1.5px solid var(--laranja, #F9AB0B)" : "1px solid var(--creme-escuro, #ddd)",
    background: ativo ? "var(--marinho, #024059)" : "var(--creme, #faf6f0)",
    color: ativo ? "#fff" : "var(--marinho, #024059)",
    fontWeight: ativo ? 700 : 500,
  });
  const CORES_AJUSTE = [
    { id: "branco",  hex: "#F4F6F8", nome: "Branco" },
    { id: "marinho", hex: "#024059", nome: "Marinho" },
    { id: "amarelo", hex: "#FFDD00", nome: "Amarelo" },
    { id: "laranja", hex: "#F9AB0B", nome: "Laranja" },
    { id: "teal",    hex: "#049DBF", nome: "Teal" },
    { id: "citrico", hex: "#92CC1D", nome: "Verde" },
  ];

  const handleAprovar = async () => {
    if (!dadosCard) { onNotify("Gere o card antes de aprovar.", "error"); return; }
    if (qa && qa.ok === false && !qa.manual) {
      onNotify("A aprovação está bloqueada: corrija o título/cenário ou gere outro card até a revisão passar.", "error");
      return;
    }
    setLoadingAprovar(true);
    try {
      const res = await fetch(`${RENDER_URL}/aprovar-card`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ card_id: dadosCard.card_id, tema, legenda, modo }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.erro || "Erro ao aprovar card");

      const payload = {
        tema, legenda,
        cloudinaryUrl: data.cloudinary_url,
        modo,
        linhaSheet: data.linha_planilha,
        status: modo === "automatico" ? "aprovado" : "pendente",
        atualizadoEm: serverTimestamp(),
      };

      if (isEdit) {
        await updateDoc(doc(db, "posts", post.id), payload);
        onNotify("Post atualizado ✓");
      } else {
        await addDoc(collection(db, "posts"), { ...payload, criadoEm: serverTimestamp() });
        onNotify("Post aprovado e adicionado à fila ✓");
      }
      onClose();
    } catch (e) {
      onNotify(e.message, "error");
    } finally {
      setLoadingAprovar(false);
    }
  };

  const handleDescartar = () => {
    setDadosCard(null);
    setPreviewUrl("");
    onNotify("Card descartado.");
  };

  // Botões de inserção de símbolo
  const botoesFormato = [
    { simbolo: "",  label: "Agilera",           desc: "Título principal",      cor: "#f4f6f8" },
    { simbolo: ":", label: ": Malgun",           desc: "Texto complementar",    cor: "#aac9d0" },
    { simbolo: "*", label: "* Agilera estilizada", desc: "Destaque expandido", cor: "#F9AB0B" },
    { simbolo: "-", label: "- Fundo preenchido", desc: "Highlight com cor",    cor: "#024059", bg: "#F9AB0B" },
  ];

  return (
    <div>
      <div className="section-header">
        <h1>{isEdit ? "Editar Post" : "Novo Post"}</h1>
        <p>Digite o tema — cada linha pode ter um estilo diferente usando os símbolos abaixo.</p>
      </div>

      <div className="editor-card">

        {/* ── Campo Tema ── */}
        <div className="field">
          <label>Tema / Assunto</label>

          {/* Botões de formatação acima do campo */}
          <div style={{ display: "flex", gap: "0.4rem", marginBottom: "0.5rem", flexWrap: "wrap" }}>
            {botoesFormato.map(({ simbolo, label, desc, cor, bg }) => (
              <button
                key={label}
                title={desc}
                style={{
                  fontSize: "0.72rem", padding: "3px 10px", borderRadius: 6, cursor: "pointer",
                  border: "1px solid var(--creme-escuro, #ddd)",
                  background: bg || "var(--creme, #faf6f0)",
                  color: cor, fontWeight: 600, fontFamily: "monospace",
                  transition: "opacity 0.15s",
                }}
                onClick={() => inserirSimbolo(tema, getCursor(), simbolo, setTema, temaRef)}
              >
                {label}
              </button>
            ))}
            <span style={{ fontSize: "0.68rem", color: "var(--texto-suave)", alignSelf: "center", marginLeft: "0.25rem" }}>
              — clique para inserir na posição do cursor
            </span>
          </div>

          {/* Textarea multiline — suporta \n para múltiplas linhas formatadas */}
          <textarea
            ref={temaRef}
            value={tema}
            onChange={e => setTema(e.target.value)}
            placeholder={"Ansiedade Generalizada\n:Uma desordem sem fim"}
            rows={3}
            style={{ fontFamily: "monospace", fontSize: "0.92rem", resize: "vertical" }}
          />

          {/* Pré-visualização das linhas */}
          {tema.trim() && (
            <div style={{
              marginTop: "0.5rem", padding: "0.6rem 0.8rem",
              background: "var(--marinho, #024059)", borderRadius: 8,
            }}>
              <div style={{ fontSize: "0.68rem", color: "#aac9d0", marginBottom: "0.35rem", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                Pré-visualização das linhas
              </div>
              <PreviewLinhas tema={tema} />
            </div>
          )}

          <p className="field__hint" style={{ marginTop: "0.5rem" }}>
            Cada linha = um bloco de texto no card. Sem símbolo = Agilera (título). Use <code>:</code> <code>*</code> <code>-</code> no início da linha para mudar o estilo.
          </p>
        </div>

        {/* ── Estilo visual (opcional) ── */}
        <div className="field">
          <label>
            Estilo visual
            <span style={{ fontSize: "0.72rem", color: "var(--texto-suave)", marginLeft: "0.5rem", fontWeight: 400 }}>
              — opcional, vale para o próximo card gerado
            </span>
          </label>
          {/* v57: foto do Ronilson SEM FUNDO (Cloudinary: ronilson_sem_fundo) integrada ao cenario do estilo */}
          <div style={{ marginBottom: "0.5rem" }}>
            <button
              type="button"
              onClick={() => setComRonilson(v => !v)}
              disabled={loadingCard}
              title="Usa as fotos sem fundo da pasta ronilson_sem_fundo e cria o cenário conforme o tema, a paleta e o estilo escolhido abaixo (Automático = cenário pelo tema)."
              style={{
                fontSize: "0.8rem", padding: "6px 14px", borderRadius: 999, cursor: "pointer",
                border: comRonilson ? "1.5px solid var(--laranja, #F9AB0B)" : "1px dashed var(--marinho, #024059)",
                background: comRonilson ? "var(--marinho, #024059)" : "transparent",
                color: comRonilson ? "#fff" : "var(--marinho, #024059)",
                fontWeight: 700, transition: "all 0.15s",
              }}
            >
              {comRonilson ? "🧍 Com Ronilson: ATIVADO" : "🧍 Com Ronilson (fundo personalizado)"}
            </button>
            {comRonilson && (
              <span style={{ fontSize: "0.72rem", color: "var(--texto-suave)", marginLeft: "0.5rem" }}>
                escolha abaixo a variação do cenário — cada geração sorteia outra foto dele
              </span>
            )}
          </div>
          {GRUPOS_ESTILO.map(({ grupo, titulo }) => (
            <div key={grupo} style={{ marginBottom: "0.4rem" }}>
              {titulo && (
                <div style={{ fontSize: "0.68rem", color: "var(--texto-suave)", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.05em", margin: "0.35rem 0 0.25rem" }}>
                  {titulo}
                </div>
              )}
              <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                {ESTILOS.filter(e => e.grupo === grupo).map(e => {
                  const ativo = estilo === e.id;
                  return (
                    <button
                      key={e.id || "auto"}
                      type="button"
                      title={e.desc}
                      onClick={() => setEstilo(e.id)}
                      disabled={loadingCard}
                      style={{
                        fontSize: "0.76rem", padding: "4px 11px", borderRadius: 999, cursor: "pointer",
                        border: ativo ? "1.5px solid var(--laranja, #F9AB0B)" : "1px solid var(--creme-escuro, #ddd)",
                        background: ativo ? "var(--marinho, #024059)" : "var(--creme, #faf6f0)",
                        color: ativo ? "#fff" : "var(--marinho, #024059)",
                        fontWeight: ativo ? 700 : 500,
                        transition: "all 0.15s",
                      }}
                    >
                      {e.label}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
          <p className="field__hint" style={{ marginTop: "0.4rem" }}>
            {(ESTILOS.find(e => e.id === estilo) || ESTILOS[0]).desc}
          </p>
        </div>

        {/* ── Botões de geração ── */}
        <div style={{ display: "flex", gap: "0.75rem", marginBottom: "1.5rem", flexWrap: "wrap" }}>
          <button
            className="btn btn--outline"
            onClick={handleGerarLegenda}
            disabled={loadingLegenda || loadingCard}
          >
            {loadingLegenda
              ? <><span className="spinner" style={{ borderTopColor: "var(--verde-medio)" }} /> Gerando...</>
              : "✨ Gerar Legenda"}
          </button>

          <button
            className="btn btn--primary"
            onClick={handleGerarCard}
            disabled={loadingCard || loadingLegenda}
          >
            {loadingCard
              ? <><span className="spinner" /> Gerando card...</>
              : dadosCard ? "🔄 Gerar outro" : "⚡ Gerar Card"}
          </button>
        </div>

        {/* ── Preview do card gerado ── */}
        {previewUrl && (
          <div className="field">
            <label>
              Card Gerado — 1080×1350
              <span style={{ fontSize: "0.72rem", color: "var(--aviso)", marginLeft: "0.5rem", fontWeight: 600 }}>
                {qa && qa.ok === false && !qa.manual
                  ? "⚠ Aprovação bloqueada — corrija o card antes de enviar ao Cloudinary"
                  : "⏳ Aguardando aprovação — não enviado ao Cloudinary ainda"}
              </span>
            </label>

            <div
              style={{
                width: "100%", maxWidth: 420,
                borderRadius: 12, overflow: "hidden",
                marginBottom: "0.75rem",
                boxShadow: "var(--sombra-media)",
                border: "2px solid var(--creme-escuro)",
                cursor: "zoom-in", position: "relative",
              }}
              onClick={() => abrirTamanhoReal(previewUrl)}
              title="Clique para ver em tamanho real (1080×1350)"
            >
              <img src={previewUrl} alt="card preview" style={{ width: "100%", display: "block" }} />
              {ajustavel && caixa && !editando && (
                <div
                  onPointerDown={abrirEditor}
                  onPointerMove={moverArrasto}
                  onPointerUp={soltarArrasto}
                  onPointerCancel={() => setArrasto(null)}
                  onClick={e => e.stopPropagation()}
                  title="Arraste para mover o título"
                  style={{
                    position: "absolute",
                    left: `${(caixaVisivel.x / 1080) * 100}%`, top: `${(caixaVisivel.y / 1350) * 100}%`,
                    width: `${(caixaVisivel.w / 1080) * 100}%`, height: `${(caixaVisivel.h / 1350) * 100}%`,
                    border: "1.5px dashed rgba(249,171,11,0.95)", borderRadius: 6,
                    cursor: arrasto ? "grabbing" : "grab", touchAction: "none",
                    transform: arrasto ? `translate(${arrasto.dx}px, ${arrasto.dy}px)` : "none",
                    background: arrasto ? "rgba(249,171,11,0.12)" : "transparent",
                  }}
                >
                  {[["nw", 0, 0], ["n", 50, 0], ["ne", 100, 0], ["e", 100, 50],
                    ["se", 100, 100], ["s", 50, 100], ["sw", 0, 100], ["w", 0, 50]].map(([hd, lx, ly]) => (
                    <div key={hd}
                      onPointerDown={abrirEditor}
                      onPointerMove={moverRedim}
                      onPointerUp={soltarRedim}
                      onPointerCancel={() => setRedim(null)}
                      onClick={e => e.stopPropagation()}
                      title="Arraste para aumentar ou diminuir o texto"
                      style={{
                        position: "absolute", left: `${lx}%`, top: `${ly}%`, width: 12, height: 12,
                        transform: "translate(-50%, -50%)", background: "#fff",
                        border: "2px solid #F9AB0B", borderRadius: 3, zIndex: 2,
                        cursor: CURSOR_REDIM[hd], touchAction: "none",
                      }} />
                  ))}
                </div>
              )}
              {loadingAjuste && (
                <div style={{ position: "absolute", inset: 0, background: "rgba(255,255,255,0.35)",
                              display: "flex", alignItems: "center", justifyContent: "center" }}>
                  <span className="spinner" />
                </div>
              )}
              {editando && dadosCard && (
                <TituloEditor
                  renderUrl={RENDER_URL}
                  cardId={dadosCard.card_id}
                  ajuste={ajuste}
                  tema={tema}
                  onAplicar={ajustarCard}
                  onManualAplicado={manualAplicado}
                  onFechar={() => setEditando(false)}
                  onNotify={onNotify}
                />
              )}
            </div>

            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
              <button className="btn btn--primary" style={{ fontSize: "0.82rem" }}
                onClick={() => abrirTamanhoReal(previewUrl)}>
                🔍 Ver tamanho real (1080×1350)
              </button>
              <button className="btn btn--outline" style={{ fontSize: "0.8rem" }}
                onClick={handleGerarCard} disabled={loadingCard}>
                🔄 Gerar outro
              </button>
              <button className="btn btn--outline" style={{ fontSize: "0.8rem", color: "var(--erro)" }}
                onClick={handleDescartar}>
                🗑 Descartar
              </button>
            </div>

            {/* v76: revisão automática */}
            {qa && (
              <div style={{
                marginTop: "0.75rem", padding: "0.6rem 0.8rem", borderRadius: 8, fontSize: "0.78rem", maxWidth: 420,
                background: qa.ok ? "rgba(46,125,50,0.10)" : "rgba(249,171,11,0.14)",
                border: `1px solid ${qa.ok ? "rgba(46,125,50,0.35)" : "rgba(249,171,11,0.55)"}`,
              }}>
                <strong>{qa.manual ? "✋ Edição manual aplicada — vale exatamente o que você fez" : (qa.ok ? (qa.parcial ? "✓ Título aprovado (foto e cenário não avaliados)" : "✓ Passou na revisão automática") : "⚠ Revise antes de aprovar")}</strong>
                {typeof qa.nota === "number" && (
                  <span style={{ marginLeft: 6, color: "var(--texto-suave)" }}>
                    (nota {qa.nota}/100{qa.criterios && Object.keys(qa.criterios).length > 0 ? " = menor critério" : ""}{qa.tentativas > 1 ? ` · ${qa.tentativas} tentativas` : ""})
                  </span>
                )}
                {qa.criterios && Object.keys(qa.criterios).length > 0 && (
                  <div style={{ display: "flex", gap: "0.3rem", flexWrap: "wrap", marginTop: "0.4rem" }}>
                    {[["legibilidade", "Legibilidade"], ["tamanho", "Tamanho"], ["destaque", "Destaque"], ["foto", "Foto e cenário"]].map(([k, rot]) => {
                      const c = qa.criterios[k];
                      if (!c) return null;
                      const medido = c.medido !== false && typeof c.nota === "number";
                      return (
                        <span key={k} style={{
                          fontSize: "0.7rem", padding: "1px 8px", borderRadius: 999, fontWeight: 600,
                          background: !medido ? "rgba(120,120,120,0.15)" : c.ok ? "rgba(46,125,50,0.15)" : "rgba(249,171,11,0.25)",
                          color: !medido ? "var(--texto-suave, #666)" : "inherit",
                        }}>
                          {rot}: {medido ? `${c.nota} ${c.ok ? "✓" : "⚠"}` : "não avaliada"}
                        </span>
                      );
                    })}
                    {qa.criterios.foto?.itens?.identidade_idv != null && (() => {
                      const idv = Number(qa.criterios.foto.itens.identidade_idv) * 10;
                      const okIdv = idv >= 70;
                      return (
                        <span style={{
                          fontSize: "0.7rem", padding: "1px 8px", borderRadius: 999, fontWeight: 600,
                          background: okIdv ? "rgba(46,125,50,0.15)" : "rgba(249,171,11,0.25)",
                        }}>
                          Identidade IDV: {idv} {okIdv ? "✓" : "⚠"}
                        </span>
                      );
                    })()}
                  </div>
                )}
                {qa.problemas && qa.problemas.length > 0 && (
                  <ul style={{ margin: "0.35rem 0 0", paddingLeft: "1.1rem" }}>
                    {qa.problemas.map((p, i) => <li key={i}>{p}</li>)}
                  </ul>
                )}
              </div>
            )}

            {/* v76: ajuste do título (tamanho, cor, posição) */}
            {ajustavel && (
              <div style={{ marginTop: "0.75rem", maxWidth: 420, display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                <div style={{ fontSize: "0.68rem", color: "var(--texto-suave)", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  Editar título — clique na caixa tracejada sobre o card: arraste, puxe as alças, clique numa palavra; clique fora para aplicar
                </div>
                <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap", alignItems: "center" }}>
                  <span style={{ fontSize: "0.74rem", minWidth: 52 }}>Tamanho</span>
                  <button type="button" disabled={loadingAjuste} style={estiloBtnAj()}
                    onClick={() => ajustarCard({ escala: Math.max(0.5, +(ajuste.escala - 0.08).toFixed(2)) })}>A−</button>
                  {[["P", 0.85], ["M", 1], ["G", 1.2]].map(([rot, v]) => (
                    <button key={rot} type="button" disabled={loadingAjuste}
                      style={estiloBtnAj(Math.abs(ajuste.escala - v) < 0.02)}
                      onClick={() => ajustarCard({ escala: v })}>{rot}</button>
                  ))}
                  <button type="button" disabled={loadingAjuste} style={estiloBtnAj()}
                    onClick={() => ajustarCard({ escala: Math.min(1.6, +(ajuste.escala + 0.08).toFixed(2)) })}>A+</button>
                </div>
                <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap", alignItems: "center" }}>
                  <span style={{ fontSize: "0.74rem", minWidth: 52 }}>Cor</span>
                  <button type="button" disabled={loadingAjuste} style={estiloBtnAj(ajuste.cor === "")}
                    onClick={() => ajustarCard({ cor: "" })}>Auto</button>
                  {CORES_AJUSTE.map(c => (
                    <button key={c.id} type="button" disabled={loadingAjuste} title={c.nome}
                      onClick={() => ajustarCard({ cor: c.id })}
                      style={{
                        width: 24, height: 24, borderRadius: "50%", cursor: loadingAjuste ? "wait" : "pointer",
                        background: c.hex, padding: 0,
                        border: ajuste.cor === c.id ? "2.5px solid var(--laranja, #F9AB0B)" : "1px solid #9aa",
                      }} />
                  ))}
                </div>
                <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap", alignItems: "center" }}>
                  <span style={{ fontSize: "0.74rem", minWidth: 52 }}>Posição</span>
                  {[["←", -24, 0], ["↑", 0, -24], ["↓", 0, 24], ["→", 24, 0]].map(([rot, ddx, ddy]) => (
                    <button key={rot} type="button" disabled={loadingAjuste} style={estiloBtnAj()}
                      onClick={() => ajustarCard({ dx: ajuste.dx + ddx, dy: ajuste.dy + ddy })}>{rot}</button>
                  ))}
                  <button type="button" disabled={loadingAjuste} style={estiloBtnAj()}
                    onClick={() => ajustarCard({ escala: 1, dx: 0, dy: 0, cor: "", palavras: {}, largura: 1, espaco: 1 })}>↩ Restaurar</button>
                </div>
                {palavras.length > 0 && (
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
                    <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap", alignItems: "center" }}>
                      <span style={{ fontSize: "0.74rem", minWidth: 52 }}>Palavra</span>
                      {palavras.map(p => {
                        const o = (ajuste.palavras || {})[p.id];
                        return (
                          <button key={p.id} type="button" disabled={loadingAjuste}
                            style={{ ...estiloBtnAj(palavraSel === p.id),
                                     textDecoration: o ? "underline" : "none" }}
                            onClick={() => setPalavraSel(palavraSel === p.id ? "" : p.id)}>
                            {p.texto}
                          </button>
                        );
                      })}
                    </div>
                    {palavraSel && (() => {
                      const o = (ajuste.palavras || {})[palavraSel] || {};
                      const esc = o.escala || 1;
                      return (
                        <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem",
                                      padding: "0.5rem 0.6rem", borderRadius: 8,
                                      border: "1px dashed var(--creme-escuro, #ddd)" }}>
                          <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap", alignItems: "center" }}>
                            <span style={{ fontSize: "0.74rem", minWidth: 52 }}>Cor</span>
                            <button type="button" disabled={loadingAjuste} style={estiloBtnAj(!o.cor)}
                              onClick={() => setEstiloPalavra(palavraSel, { cor: "" })}>Padrão</button>
                            {CORES_AJUSTE.map(c => (
                              <button key={c.id} type="button" disabled={loadingAjuste} title={c.nome}
                                onClick={() => setEstiloPalavra(palavraSel, { cor: c.id })}
                                style={{
                                  width: 22, height: 22, borderRadius: "50%", padding: 0,
                                  cursor: loadingAjuste ? "wait" : "pointer", background: c.hex,
                                  border: o.cor === c.id ? "2.5px solid var(--laranja, #F9AB0B)" : "1px solid #9aa",
                                }} />
                            ))}
                          </div>
                          <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap", alignItems: "center" }}>
                            <span style={{ fontSize: "0.74rem", minWidth: 52 }}>Tamanho</span>
                            <button type="button" disabled={loadingAjuste} style={estiloBtnAj()}
                              onClick={() => setEstiloPalavra(palavraSel, { escala: Math.max(0.6, +(esc - 0.1).toFixed(2)) })}>A−</button>
                            <span style={{ fontSize: "0.74rem", minWidth: 36, textAlign: "center" }}>{Math.round(esc * 100)}%</span>
                            <button type="button" disabled={loadingAjuste} style={estiloBtnAj()}
                              onClick={() => setEstiloPalavra(palavraSel, { escala: Math.min(1.8, +(esc + 0.1).toFixed(2)) })}>A+</button>
                            <button type="button" disabled={loadingAjuste} style={estiloBtnAj()}
                              onClick={() => setEstiloPalavra(palavraSel, { cor: "", escala: 1 })}>↩ Limpar palavra</button>
                          </div>
                        </div>
                      );
                    })()}
                  </div>
                )}
                <div>
                  <button type="button" disabled={loadingAjuste} style={estiloBtnAj()}
                    onClick={() => ajustarCard({}, "novo_texto")}>
                    🔁 Novo texto (mantém o fundo)
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── Legenda ── */}
        <div className="field">
          <label>
            Legenda
            {legenda && (
              <span style={{ fontSize: "0.72rem", color: "var(--texto-suave)", marginLeft: "0.5rem" }}>
                — editável antes de aprovar
              </span>
            )}
          </label>
          <textarea
            value={legenda}
            onChange={e => setLegenda(e.target.value)}
            placeholder="A legenda será gerada automaticamente ao clicar em Gerar Card ou Gerar Legenda..."
            rows={9}
          />
          <p className="field__hint">
            A assinatura (Ronilson Nogueira · CRP 04/57327) é incluída automaticamente.
          </p>
        </div>

        {/* ── Modo de publicação ── */}
        <div className="field">
          <label>Modo de Publicação</label>
          <div className="mode-toggle">
            <button className={modo === "manual" ? "active" : ""} onClick={() => setModo("manual")}>
              🖐 Manual
            </button>
            <button className={modo === "automatico" ? "active" : ""} onClick={() => setModo("automatico")}>
              ⚡ Automático
            </button>
          </div>
          <p className="field__hint">
            {modo === "manual"
              ? "O post aguarda sua aprovação na fila antes de ser enviado ao Make."
              : "O post é enviado automaticamente ao Make assim que aprovado."}
          </p>
        </div>

        {/* ── Ações finais ── */}
        <div style={{ display: "flex", gap: "0.75rem", marginTop: "0.75rem", flexWrap: "wrap" }}>
          {dadosCard && (
            <button
              className="btn btn--primary"
              onClick={handleAprovar}
              disabled={loadingAprovar || Boolean(qa && qa.ok === false && !qa.manual)}
              style={{ background: "var(--sucesso, #2E7D32)", opacity: (qa && qa.ok === false && !qa.manual) ? 0.55 : 1 }}
            >
              {loadingAprovar
                ? <><span className="spinner" /> Aprovando...</>
                : (qa && qa.ok === false && !qa.manual ? "⚠ Corrija antes de aprovar" : "✅ Aprovar e salvar")}
            </button>
          )}
          <button className="btn btn--outline" onClick={onClose}>
            Cancelar
          </button>
        </div>

      </div>
    </div>
  );
}
