
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings

from .models import Produto

CHAVE_SESSAO = "carrinho"
DUAS_CASAS = Decimal("0.01")


def _ler(request):
    return request.session.get(CHAVE_SESSAO, {})


def _salvar(request, carrinho):
    request.session[CHAVE_SESSAO] = carrinho
    request.session.modified = True


def quantidade_no_carrinho(request, produto_id):
    return _ler(request).get(str(produto_id), 0)


def definir_quantidade(request, produto_id, quantidade):
    """Coloca a quantidade exata do produto no carrinho (0 remove)."""
    carrinho = _ler(request)
    if quantidade <= 0:
        carrinho.pop(str(produto_id), None)
    else:
        carrinho[str(produto_id)] = quantidade
    _salvar(request, carrinho)


def remover(request, produto_id):
    definir_quantidade(request, produto_id, 0)


def esvaziar(request):
    _salvar(request, {})


def calcular_desconto(subtotal, forma_pagamento):
    if forma_pagamento == "pix":
        return (subtotal * Decimal(settings.DESCONTO_PIX)).quantize(DUAS_CASAS, rounding=ROUND_HALF_UP)
    return Decimal("0.00")


def resumo(request, forma_pagamento=None):
    """Monta o carrinho completo com os produtos do banco e os totais.

    Os preços SEMPRE vêm do banco, nunca do front-end.
    """
    carrinho = _ler(request)
    produtos = Produto.objects.filter(id__in=carrinho.keys())

    itens = []
    subtotal = Decimal("0.00")
    for produto in produtos:
        quantidade = carrinho[str(produto.id)]
        subtotal_item = produto.preco * quantidade
        subtotal += subtotal_item
        itens.append({
            "produto": produto,
            "quantidade": quantidade,
            "subtotal": subtotal_item,
        })

    # se algum produto foi apagado do banco, limpo ele do carrinho
    ids_validos = {str(p.id) for p in produtos}
    if ids_validos != set(carrinho.keys()):
        _salvar(request, {k: v for k, v in carrinho.items() if k in ids_validos})

    frete = Decimal(settings.FRETE_FIXO) if itens else Decimal("0.00")
    desconto = calcular_desconto(subtotal, forma_pagamento)
    total = subtotal + frete - desconto

    return {
        "itens": itens,
        "quantidade_itens": sum(i["quantidade"] for i in itens),
        "subtotal": subtotal,
        "frete": frete,
        "desconto": desconto,
        "total": total,
    }
