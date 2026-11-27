// Página do catálogo: lista todos os produtos ou o resultado da busca.

const grade = document.getElementById("grade-produtos");
const info = document.getElementById("info-catalogo");
const titulo = document.getElementById("titulo-catalogo");

function cardProduto(p) {
  return `
    <a class="card" href="/produto/${p.id}/">
      <div class="card__imagem">
        <img src="${p.imagem}" alt="${escapar(p.nome)}" loading="lazy">
        <span class="selo-grau selo-grau--${p.grau}">${escapar(p.grau_nome)}</span>
      </div>
      <div class="card__corpo">
        <h3>${escapar(p.nome)}</h3>
        <p class="card__preco">${reais(p.preco)}</p>
        <span class="card__link">Ver detalhes →</span>
      </div>
    </a>`;
}

async function carregar() {
  const termo = new URLSearchParams(location.search).get("q")?.trim();

  // com termo usa o endpoint de busca, sem termo lista tudo
  const url = termo ? `/api/produtos/busca/?q=${encodeURIComponent(termo)}` : "/api/produtos/";

  try {
    const dados = await api(url);

    if (termo) {
      titulo.textContent = `Resultados para "${termo}"`;
      document.getElementById("limpar-busca").hidden = false;
      document.getElementById("destaque").hidden = true;
    }

    if (dados.quantidade === 0) {
      info.textContent = termo
        ? "Nenhuma ferramenta encontrada. Tente outro termo (ex: lança, katana, corrente)."
        : "Nenhum produto cadastrado ainda.";
      grade.innerHTML = "";
      return;
    }

    info.textContent = `${dados.quantidade} ${dados.quantidade === 1 ? "ferramenta encontrada" : "ferramentas encontradas"}`;
    grade.innerHTML = dados.produtos.map(cardProduto).join("");
  } catch (e) {
    info.textContent = e.mensagem;
    aviso(e.mensagem, "erro");
  }
}

carregar();
