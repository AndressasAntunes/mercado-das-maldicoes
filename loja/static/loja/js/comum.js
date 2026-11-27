// Funções usadas em todas as páginas.

// Lê um cookie pelo nome (preciso do csrftoken que o Django manda)
function lerCookie(nome) {
  const item = document.cookie.split("; ").find((c) => c.startsWith(nome + "="));
  return item ? decodeURIComponent(item.split("=")[1]) : null;
}

// Wrapper do fetch: manda JSON, coloca o token CSRF e já devolve o JSON da resposta.
// Se a resposta não for 2xx, lança um erro com a mensagem que veio do back-end.
async function api(url, opcoes = {}) {
  const config = {
    method: opcoes.method || "GET",
    headers: { Accept: "application/json" },
    credentials: "same-origin", // manda o cookie da sessão (onde fica o carrinho)
  };

  if (config.method !== "GET") {
    config.headers["X-CSRFToken"] = lerCookie("csrftoken");
  }
  if (opcoes.dados) {
    config.headers["Content-Type"] = "application/json";
    config.body = JSON.stringify(opcoes.dados);
  }

  let resposta;
  try {
    resposta = await fetch(url, config);
  } catch (e) {
    throw { mensagem: "Não foi possível conectar ao servidor." };
  }

  const corpo = await resposta.json().catch(() => ({}));
  if (!resposta.ok) {
    throw {
      status: resposta.status,
      mensagem: corpo.mensagem || "Algo deu errado. Tente novamente.",
      erros: corpo.erros || {},
    };
  }
  return corpo;
}

// "1234.5" -> "R$ 1.234,50"
function reais(valor) {
  return Number(valor).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

// Evita que texto vindo da API vire HTML (proteção contra XSS)
function escapar(texto) {
  const div = document.createElement("div");
  div.textContent = texto ?? "";
  return div.innerHTML;
}

// Mensagens de acompanhamento/erro (tipo: "sucesso", "erro", "info")
function aviso(mensagem, tipo = "info") {
  const caixa = document.getElementById("avisos");
  const el = document.createElement("div");
  el.className = `aviso aviso--${tipo}`;
  el.setAttribute("role", tipo === "erro" ? "alert" : "status");
  el.innerHTML = `<span class="aviso__icone">${tipo === "sucesso" ? "✓" : tipo === "erro" ? "!" : "i"}</span><span>${escapar(mensagem)}</span>`;
  caixa.appendChild(el);

  setTimeout(() => el.classList.add("aviso--saindo"), 3500);
  setTimeout(() => el.remove(), 3900);
}

// Atualiza a bolinha com a quantidade de itens no ícone do carrinho
function atualizarContador(quantidade) {
  const contador = document.getElementById("contador-carrinho");
  contador.textContent = quantidade;
  contador.hidden = quantidade === 0;
  contador.classList.remove("contador--pulo");
  void contador.offsetWidth; // reinicia a animação
  contador.classList.add("contador--pulo");
}

const NOMES_GRAU = { especial: "Grau Especial", 1: "1º Grau", 2: "2º Grau", 3: "3º Grau", 4: "4º Grau" };

// Ao abrir qualquer página, busca o carrinho só pra mostrar o contador
document.addEventListener("DOMContentLoaded", () => {
  api("/api/carrinho/")
    .then((c) => {
      const contador = document.getElementById("contador-carrinho");
      contador.textContent = c.quantidade_itens;
      contador.hidden = c.quantidade_itens === 0;
    })
    .catch(() => {});

  // mantém o texto da busca no campo do topo
  const termo = new URLSearchParams(location.search).get("q");
  if (termo) document.getElementById("campo-busca").value = termo;
});
