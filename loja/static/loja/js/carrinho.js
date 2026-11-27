// Página do carrinho + finalização do pedido.
// Todo valor mostrado aqui vem calculado do back-end.

const blocoCarrinho = document.getElementById("carrinho");
const blocoVazio = document.getElementById("carrinho-vazio");
const lista = document.getElementById("lista-itens");
const form = document.getElementById("form-pedido");
const estado = document.getElementById("carregando");
const MAXIMO = 10;

function formaPagamento() {
  return form.querySelector("input[name=forma_pagamento]:checked").value;
}

// ------------------------------------------------------------ desenhar carrinho

function itemHtml(item) {
  const p = item.produto;
  return `
    <li class="item" data-id="${p.id}">
      <a href="/produto/${p.id}/" class="item__imagem"><img src="${p.imagem}" alt="${escapar(p.nome)}"></a>
      <div class="item__info">
        <a href="/produto/${p.id}/" class="item__nome">${escapar(p.nome)}</a>
        <span class="item__unitario">${reais(p.preco)} cada</span>
        <div class="item__acoes">
          <div class="seletor-qtd seletor-qtd--pequeno">
            <button type="button" data-acao="menos" aria-label="Diminuir" ${item.quantidade <= 1 ? "disabled" : ""}>−</button>
            <span aria-live="polite">${item.quantidade}</span>
            <button type="button" data-acao="mais" aria-label="Aumentar" ${item.quantidade >= MAXIMO ? "disabled" : ""}>+</button>
          </div>
          <button type="button" class="link-perigo" data-acao="remover">Remover</button>
        </div>
      </div>
      <strong class="item__subtotal">${reais(item.subtotal)}</strong>
    </li>`;
}

function desenhar(carrinho) {
  estado.hidden = true;
  atualizarContador(carrinho.quantidade_itens);

  if (carrinho.itens.length === 0) {
    blocoCarrinho.hidden = true;
    blocoVazio.hidden = false;
    return;
  }
  blocoVazio.hidden = true;
  blocoCarrinho.hidden = false;

  lista.innerHTML = carrinho.itens.map(itemHtml).join("");
  desenharResumo(carrinho);
}

function desenharResumo(c) {
  document.getElementById("resumo-subtotal").textContent = reais(c.subtotal);
  document.getElementById("resumo-frete").textContent = reais(c.frete);
  document.getElementById("resumo-total").textContent = reais(c.total);

  const temDesconto = Number(c.desconto) > 0;
  document.getElementById("linha-desconto").hidden = !temDesconto;
  document.getElementById("resumo-desconto").textContent = "− " + reais(c.desconto);

  // opções de parcelas (calculadas no back-end)
  const select = document.getElementById("parcelas");
  const escolhida = select.value || "1";
  select.innerHTML = c.parcelamento
    .map((op) => `<option value="${op.vezes}">${op.vezes}x de ${reais(op.valor)} sem juros</option>`)
    .join("");
  select.value = escolhida;

  const ultima = c.parcelamento[c.parcelamento.length - 1];
  const parcelasTexto = document.getElementById("resumo-parcelas");
  parcelasTexto.hidden = !ultima;
  if (ultima) parcelasTexto.textContent = `ou ${ultima.vezes}x de ${reais(ultima.valor)} no cartão`;

  const avisos = {
    pix: "O código Pix é gerado após a confirmação. 5% de desconto já aplicado.",
    boleto: "O boleto vence em 3 dias úteis. O pedido é enviado após a compensação.",
    cartao: "Não guardamos o número completo nem o CVV do seu cartão.",
  };
  document.getElementById("aviso-pagamento").textContent = avisos[formaPagamento()];
}

async function carregar() {
  try {
    desenhar(await api(`/api/carrinho/?pagamento=${formaPagamento()}`));
  } catch (e) {
    estado.textContent = e.mensagem;
    aviso(e.mensagem, "erro");
  }
}

// ------------------------------------------------------------ ações dos itens

lista.addEventListener("click", async (evento) => {
  const botao = evento.target.closest("button[data-acao]");
  if (!botao) return;

  const li = botao.closest(".item");
  const id = li.dataset.id;
  const atual = parseInt(li.querySelector(".seletor-qtd span").textContent);
  const acao = botao.dataset.acao;
  botao.disabled = true;

  try {
    let resposta;
    if (acao === "remover") {
      resposta = await api(`/api/carrinho/itens/${id}/`, { method: "DELETE" });
    } else {
      const quantidade = acao === "mais" ? atual + 1 : atual - 1;
      resposta = await api(`/api/carrinho/itens/${id}/`, { method: "PUT", dados: { quantidade } });
    }
    aviso(resposta.mensagem, acao === "remover" ? "info" : "sucesso");
    // busco de novo pra vir com o desconto da forma de pagamento selecionada
    await carregar();
  } catch (e) {
    aviso(e.mensagem, "erro");
    botao.disabled = false;
  }
});

document.getElementById("esvaziar").addEventListener("click", async () => {
  if (!confirm("Tem certeza que deseja esvaziar o carrinho?")) return;
  try {
    const resposta = await api("/api/carrinho/", { method: "DELETE" });
    aviso(resposta.mensagem, "info");
    desenhar(resposta.carrinho);
  } catch (e) {
    aviso(e.mensagem, "erro");
  }
});

// ------------------------------------------------------------ máscaras dos campos

const mascaras = {
  cpf: (v) => v.slice(0, 11).replace(/(\d{3})(\d)/, "$1.$2").replace(/(\d{3})(\d)/, "$1.$2").replace(/(\d{3})(\d{1,2})$/, "$1-$2"),
  cep: (v) => v.slice(0, 8).replace(/(\d{5})(\d)/, "$1-$2"),
  telefone: (v) => {
    v = v.slice(0, 11);
    if (v.length > 10) return v.replace(/(\d{2})(\d{5})(\d{0,4})/, "($1) $2-$3");
    if (v.length > 6) return v.replace(/(\d{2})(\d{4})(\d{0,4})/, "($1) $2-$3");
    if (v.length > 2) return v.replace(/(\d{2})(\d+)/, "($1) $2");
    return v;
  },
  cartao: (v) => v.slice(0, 19).replace(/(\d{4})(?=\d)/g, "$1 "),
  validade: (v) => v.slice(0, 4).replace(/(\d{2})(\d)/, "$1/$2"),
};

form.querySelectorAll("[data-mascara]").forEach((campo) => {
  campo.addEventListener("input", () => {
    campo.value = mascaras[campo.dataset.mascara](campo.value.replace(/\D/g, ""));
  });
});
document.getElementById("cartao_cvv").addEventListener("input", (e) => {
  e.target.value = e.target.value.replace(/\D/g, "");
});

// ------------------------------------------------------------ forma de pagamento

form.querySelectorAll("input[name=forma_pagamento]").forEach((radio) => {
  radio.addEventListener("change", () => {
    document.getElementById("campos-cartao").hidden = formaPagamento() !== "cartao";
    carregar(); // recalcula o total no back-end (Pix tem desconto)
  });
});

// ------------------------------------------------------------ erros nos campos

function limparErros() {
  form.querySelectorAll(".campo--erro").forEach((c) => c.classList.remove("campo--erro"));
  form.querySelectorAll(".erro-campo").forEach((p) => {
    if (p.dataset.erro === "forma_pagamento") p.textContent = "";
    else p.remove();
  });
}

function mostrarErros(erros) {
  let primeiro = null;
  for (const [nome, mensagem] of Object.entries(erros)) {
    const campo = form.querySelector(`[name="${nome}"]`);
    if (!campo) continue;
    const caixa = campo.closest(".campo");
    if (caixa) {
      caixa.classList.add("campo--erro");
      const p = document.createElement("p");
      p.className = "erro-campo";
      p.textContent = mensagem;
      caixa.appendChild(p);
    } else {
      form.querySelector(`[data-erro="${nome}"]`).textContent = mensagem;
    }
    primeiro = primeiro || campo;
  }
  if (primeiro) primeiro.focus();
}

// tira o erro do campo assim que a pessoa começa a corrigir
form.addEventListener("input", (e) => {
  const caixa = e.target.closest(".campo--erro");
  if (caixa) {
    caixa.classList.remove("campo--erro");
    caixa.querySelector(".erro-campo")?.remove();
  }
});

// ------------------------------------------------------------ enviar pedido

form.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  limparErros();

  const dados = Object.fromEntries(new FormData(form).entries());
  if (dados.forma_pagamento === "cartao") dados.parcelas = Number(dados.parcelas);
  else ["cartao_numero", "cartao_titular", "cartao_validade", "cartao_cvv", "parcelas"].forEach((c) => delete dados[c]);

  const botao = document.getElementById("botao-finalizar");
  botao.disabled = true;
  botao.textContent = "Enviando pedido...";

  try {
    const resposta = await api("/api/pedidos/", { method: "POST", dados });
    aviso(resposta.mensagem, "sucesso");
    window.location.href = `/pedido/${resposta.pedido.id}/`;
  } catch (e) {
    aviso(e.mensagem, "erro");
    mostrarErros(e.erros || {});
    botao.disabled = false;
    botao.textContent = "Confirmar pedido";
  }
});

carregar();
