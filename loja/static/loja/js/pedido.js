// Página de confirmação do pedido.

const secao = document.getElementById("confirmacao");
const estado = document.getElementById("carregando");
const pedidoId = secao.dataset.pedidoId;

function linha(rotulo, valor, classe = "") {
  return `<div class="${classe}"><dt>${rotulo}</dt><dd>${valor}</dd></div>`;
}

api(`/api/pedidos/${pedidoId}/`)
  .then((p) => {
    document.getElementById("numero-pedido").textContent = `#${p.id}`;

    const mensagens = {
      Pix: `Obrigado, ${p.cliente.split(" ")[0]}! Pague ${reais(p.total)} via Pix para liberar o envio.`,
      Boleto: `Obrigado, ${p.cliente.split(" ")[0]}! O boleto de ${reais(p.total)} foi enviado para ${p.email}.`,
    };
    document.getElementById("mensagem-pagamento").textContent =
      mensagens[p.forma_pagamento] ||
      `Obrigado, ${p.cliente.split(" ")[0]}! Pagamento no cartão em ${p.parcelas}x de ${reais(p.valor_parcela)}.`;

    document.getElementById("itens-pedido").innerHTML = p.itens
      .map((i) => `<li><span>${i.quantidade}x ${escapar(i.nome)}</span><span>${reais(i.subtotal)}</span></li>`)
      .join("");

    let totais = linha("Subtotal", reais(p.subtotal)) + linha("Frete", reais(p.frete));
    if (Number(p.desconto) > 0) totais += linha("Desconto Pix", "− " + reais(p.desconto), "desconto");
    totais += linha("Total", reais(p.total), "total");
    document.getElementById("totais-pedido").innerHTML = totais;

    document.getElementById("entrega-pedido").textContent = p.entrega;
    secao.hidden = false;
    estado.hidden = true;
  })
  .catch((e) => {
    estado.innerHTML = `${escapar(e.mensagem)} <a href="/">Voltar ao catálogo</a>`;
  });
