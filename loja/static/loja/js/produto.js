// Página de detalhes: galeria com as 3 imagens, descrição, preço e adicionar ao carrinho.

const artigo = document.getElementById("detalhe");
const estado = document.getElementById("carregando");
const produtoId = artigo.dataset.produtoId;
const campoQtd = document.getElementById("quantidade");
const MAXIMO = 10;

function trocarImagem(url, nome, botao) {
  const principal = document.getElementById("imagem-principal");
  principal.src = url;
  principal.alt = nome;
  document.querySelectorAll(".miniatura").forEach((b) => b.classList.remove("miniatura--ativa"));
  botao.classList.add("miniatura--ativa");
}

function mostrarNoCarrinho(qtd) {
  const el = document.getElementById("no-carrinho");
  el.hidden = qtd === 0;
  el.innerHTML = `Você já tem <strong>${qtd}</strong> no carrinho. <a href="/carrinho/">Ver carrinho</a>`;
}

function preencher(p) {
  document.title = `${p.nome} · Mercado das Maldições`;
  document.getElementById("nome").textContent = p.nome;
  document.getElementById("preco").textContent = reais(p.preco);
  document.getElementById("condicoes").innerHTML =
    `ou até ${p.parcela_maxima.vezes}x de <strong>${reais(p.parcela_maxima.valor)}</strong> sem juros · <strong>${reais(p.preco_pix)}</strong> no Pix`;

  const grau = document.getElementById("grau");
  grau.textContent = p.grau_nome;
  grau.classList.add(`selo-grau--${p.grau}`);

  // descrição: cada quebra de linha dupla vira um parágrafo
  document.getElementById("descricao").innerHTML = p.descricao
    .split("\n\n")
    .map((par) => `<p>${escapar(par)}</p>`)
    .join("");

  // galeria
  const miniaturas = document.getElementById("miniaturas");
  p.imagens.forEach((url, i) => {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "miniatura";
    botao.setAttribute("aria-label", `Imagem ${i + 1} de ${p.imagens.length}`);
    botao.innerHTML = `<img src="${url}" alt="">`;
    botao.addEventListener("click", () => trocarImagem(url, `${p.nome} - imagem ${i + 1}`, botao));
    miniaturas.appendChild(botao);
    if (i === 0) trocarImagem(url, p.nome, botao);
  });

  mostrarNoCarrinho(p.no_carrinho);
  artigo.hidden = false;
  estado.hidden = true;
}

// botões + e − do seletor de quantidade
document.querySelectorAll(".seletor-qtd button").forEach((b) => {
  b.addEventListener("click", () => {
    let qtd = parseInt(campoQtd.value) || 1;
    qtd += b.dataset.acao === "mais" ? 1 : -1;
    campoQtd.value = Math.min(MAXIMO, Math.max(1, qtd));
  });
});

document.getElementById("form-comprar").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const botao = document.getElementById("botao-adicionar");
  const quantidade = Number(campoQtd.value);

  // validação rápida no front só pra dar retorno imediato; quem decide é o back-end
  if (!Number.isInteger(quantidade) || quantidade < 1) {
    aviso("Informe uma quantidade válida.", "erro");
    return;
  }

  botao.disabled = true;
  botao.textContent = "Adicionando...";
  try {
    const resposta = await api("/api/carrinho/itens/", {
      method: "POST",
      dados: { produto_id: Number(produtoId), quantidade },
    });
    aviso(resposta.mensagem, "sucesso");
    atualizarContador(resposta.carrinho.quantidade_itens);
    const item = resposta.carrinho.itens.find((i) => i.produto.id === Number(produtoId));
    mostrarNoCarrinho(item ? item.quantidade : 0);
    campoQtd.value = 1;
  } catch (e) {
    aviso(e.mensagem, "erro");
  } finally {
    botao.disabled = false;
    botao.textContent = "Adicionar ao carrinho";
  }
});

api(`/api/produtos/${produtoId}/`)
  .then(preencher)
  .catch((e) => {
    estado.innerHTML = `${escapar(e.mensagem)} <a href="/">Voltar ao catálogo</a>`;
    aviso(e.mensagem, "erro");
  });
