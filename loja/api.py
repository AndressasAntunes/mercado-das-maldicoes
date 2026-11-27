"""Endpoints da API (todos respondem JSON).

Resumo das rotas (detalhes em docs/API.md):

    GET    /api/produtos/                  lista todos os produtos
    POST   /api/produtos/                  cadastra produto (multipart + chave)
    GET    /api/produtos/busca/?q=texto    pesquisa produtos
    GET    /api/produtos/<id>/             detalhes de um produto

    GET    /api/carrinho/                  mostra o carrinho com os totais
    DELETE /api/carrinho/                  esvazia o carrinho
    POST   /api/carrinho/itens/            adiciona produto
    PUT    /api/carrinho/itens/<id>/       altera a quantidade
    DELETE /api/carrinho/itens/<id>/       remove produto

    POST   /api/pedidos/                   finaliza a compra e gera o pedido
    GET    /api/pedidos/<id>/              consulta um pedido feito nesta sessão
"""

import json
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import transaction
from django.http import JsonResponse as _JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from . import carrinho
from .forms import FinalizarPedidoForm, ProdutoForm
from .models import ItemPedido, Pedido, Produto, normalizar


# ------------------------------------------------------------------ helpers

def JsonResponse(dados, status=200):
    """Igual ao JsonResponse do Django, mas mantém os acentos legíveis no JSON
    ("Lança" em vez de "Lan\\u00e7a"), o que facilita testar no Postman."""
    return _JsonResponse(dados, status=status, json_dumps_params={"ensure_ascii": False})


def dinheiro(valor):
    """Decimal -> string com 2 casas ('59.90'). JSON não tem tipo decimal."""
    return str(Decimal(valor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def parcelamento(total):
    """Lista de opções de parcelas sem juros: [{"vezes": 1, "valor": "100.00"}, ...]."""
    if total <= 0:
        return []
    return [{"vezes": n, "valor": dinheiro(total / n)} for n in range(1, settings.PARCELAS_MAXIMAS + 1)]


def erro(mensagem, status=400, erros=None):
    corpo = {"mensagem": mensagem}
    if erros:
        corpo["erros"] = erros
    return JsonResponse(corpo, status=status)


def ler_json(request):
    """Lê o corpo da requisição como JSON. Retorna None se vier inválido."""
    try:
        dados = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return dados if isinstance(dados, dict) else None


def erros_do_form(form):
    """Transforma os erros do Form em {campo: "mensagem"} (só a 1ª de cada)."""
    return {campo: lista[0] for campo, lista in form.errors.items()}


def produto_json(request, produto, completo=False):
    """Converte o produto pra dicionário. No catálogo vai só a 1ª imagem."""
    dados = {
        "id": produto.id,
        "nome": produto.nome,
        "preco": dinheiro(produto.preco),
        "grau": produto.grau,
        "grau_nome": produto.get_grau_display(),
        "imagem": request.build_absolute_uri(produto.imagem1.url),
    }
    if completo:
        dados["descricao"] = produto.descricao
        dados["preco_pix"] = dinheiro(produto.preco - carrinho.calcular_desconto(produto.preco, "pix"))
        dados["parcela_maxima"] = parcelamento(produto.preco)[-1]
        dados["imagens"] = [request.build_absolute_uri(img.url) for img in produto.lista_imagens()]
    return dados


def carrinho_json(request, forma_pagamento=None):
    resumo = carrinho.resumo(request, forma_pagamento)
    return {
        "itens": [
            {
                "produto": produto_json(request, item["produto"]),
                "quantidade": item["quantidade"],
                "subtotal": dinheiro(item["subtotal"]),
            }
            for item in resumo["itens"]
        ],
        "quantidade_itens": resumo["quantidade_itens"],
        "subtotal": dinheiro(resumo["subtotal"]),
        "frete": dinheiro(resumo["frete"]),
        "desconto": dinheiro(resumo["desconto"]),
        "total": dinheiro(resumo["total"]),
        # parcelamento é só no cartão, que não tem desconto
        "parcelamento": parcelamento(resumo["subtotal"] + resumo["frete"]),
    }


def validar_quantidade(valor):
    """Retorna (quantidade, mensagem_de_erro)."""
    # bool é subclasse de int no Python, então barro explicitamente
    if isinstance(valor, bool) or not isinstance(valor, int):
        return None, "A quantidade precisa ser um número inteiro."
    if valor < 1:
        return None, "A quantidade mínima é 1."
    if valor > settings.QUANTIDADE_MAXIMA_POR_ITEM:
        return None, f"Máximo de {settings.QUANTIDADE_MAXIMA_POR_ITEM} unidades por item."
    return valor, None


def buscar_produto(produto_id):
    """Busca o produto pelo id; se o id vier errado ("abc", None...) retorna None."""
    try:
        return Produto.objects.filter(id=int(produto_id)).first()
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ produtos

# csrf_exempt só aqui porque o cadastro é feito por ferramenta (Postman/Insomnia/curl)
# e é protegido pela chave no cabeçalho X-Chave-Cadastro.
@csrf_exempt
@require_http_methods(["GET", "POST"])
def produtos(request):
    if request.method == "GET":
        lista = [produto_json(request, p) for p in Produto.objects.all()]
        return JsonResponse({"quantidade": len(lista), "produtos": lista})

    # POST -> cadastro
    if request.headers.get("X-Chave-Cadastro") != settings.CHAVE_CADASTRO:
        return erro("Chave de cadastro inválida ou ausente.", status=403)

    form = ProdutoForm(request.POST, request.FILES)
    if not form.is_valid():
        return erro("Produto inválido. Confira os campos.", erros=erros_do_form(form))

    produto = form.save()
    return JsonResponse(
        {"mensagem": "Produto cadastrado!", "produto": produto_json(request, produto, completo=True)},
        status=201,
    )


@require_http_methods(["GET"])
def buscar_produtos(request):
    termo = request.GET.get("q", "").strip()
    if not termo:
        return erro("Informe o que deseja buscar no parâmetro q.")
    if len(termo) > 100:
        return erro("Busca muito longa.")

    # cada palavra digitada precisa aparecer (nome ou descrição), sem ligar pra acento
    resultado = Produto.objects.all()
    for palavra in normalizar(termo).split():
        resultado = resultado.filter(termos_busca__contains=palavra)

    lista = [produto_json(request, p) for p in resultado]
    return JsonResponse({"busca": termo, "quantidade": len(lista), "produtos": lista})


@require_http_methods(["GET"])
def detalhe_produto(request, produto_id):
    produto = buscar_produto(produto_id)
    if not produto:
        return erro("Produto não encontrado.", status=404)
    dados = produto_json(request, produto, completo=True)
    dados["no_carrinho"] = carrinho.quantidade_no_carrinho(request, produto.id)
    return JsonResponse(dados)


# ------------------------------------------------------------------ carrinho

@require_http_methods(["GET", "DELETE"])
def ver_carrinho(request):
    if request.method == "DELETE":
        carrinho.esvaziar(request)
        return JsonResponse({"mensagem": "Carrinho esvaziado.", "carrinho": carrinho_json(request)})

    # ?pagamento=pix mostra o total já com o desconto do Pix
    forma = request.GET.get("pagamento")
    return JsonResponse(carrinho_json(request, forma))


@require_http_methods(["POST"])
def adicionar_item(request):
    dados = ler_json(request)
    if dados is None:
        return erro("JSON inválido.")

    produto = buscar_produto(dados.get("produto_id"))
    if not produto:
        return erro("Produto não encontrado.", status=404)

    quantidade, msg = validar_quantidade(dados.get("quantidade", 1))
    if msg:
        return erro(msg, erros={"quantidade": msg})

    # se já tinha o produto no carrinho, soma
    nova_quantidade = carrinho.quantidade_no_carrinho(request, produto.id) + quantidade
    if nova_quantidade > settings.QUANTIDADE_MAXIMA_POR_ITEM:
        msg = f"Você já tem {nova_quantidade - quantidade} no carrinho. Máximo de {settings.QUANTIDADE_MAXIMA_POR_ITEM} por item."
        return erro(msg, erros={"quantidade": msg})

    carrinho.definir_quantidade(request, produto.id, nova_quantidade)
    texto = "unidade adicionada" if quantidade == 1 else "unidades adicionadas"
    return JsonResponse(
        {"mensagem": f"{quantidade} {texto} ao carrinho: {produto.nome}", "carrinho": carrinho_json(request)},
        status=201,
    )


@require_http_methods(["PUT", "DELETE"])
def alterar_item(request, produto_id):
    if not carrinho.quantidade_no_carrinho(request, produto_id):
        return erro("Esse produto não está no carrinho.", status=404)

    if request.method == "DELETE":
        carrinho.remover(request, produto_id)
        return JsonResponse({"mensagem": "Item removido do carrinho.", "carrinho": carrinho_json(request)})

    dados = ler_json(request)
    if dados is None:
        return erro("JSON inválido.")

    quantidade, msg = validar_quantidade(dados.get("quantidade"))
    if msg:
        return erro(msg, erros={"quantidade": msg})

    carrinho.definir_quantidade(request, produto_id, quantidade)
    return JsonResponse({"mensagem": "Quantidade atualizada.", "carrinho": carrinho_json(request)})


# ------------------------------------------------------------------ pedidos

@require_http_methods(["POST"])
def criar_pedido(request):
    dados = ler_json(request)
    if dados is None:
        return erro("JSON inválido.")

    resumo = carrinho.resumo(request)
    if not resumo["itens"]:
        return erro("Seu carrinho está vazio.")

    form = FinalizarPedidoForm(dados)
    if not form.is_valid():
        return erro("Alguns dados estão inválidos. Confira os campos destacados.", erros=erros_do_form(form))

    d = form.cleaned_data
    forma = d["forma_pagamento"]
    resumo = carrinho.resumo(request, forma)  # recalcula com o desconto da forma escolhida

    # transaction.atomic: ou salva o pedido inteiro com os itens, ou não salva nada
    with transaction.atomic():
        pedido = Pedido.objects.create(
            nome_cliente=d["nome"],
            cpf=d["cpf"],
            email=d["email"],
            telefone=d["telefone"],
            cep=d["cep"],
            rua=d["rua"],
            numero=d["numero"],
            complemento=d.get("complemento", ""),
            bairro=d["bairro"],
            cidade=d["cidade"],
            estado=d["estado"],
            forma_pagamento=forma,
            parcelas=d["parcelas"],
            cartao_final=d["cartao_numero"][-4:] if forma == "cartao" else "",
            cartao_titular=d.get("cartao_titular", "") if forma == "cartao" else "",
            subtotal=resumo["subtotal"],
            frete=resumo["frete"],
            desconto=resumo["desconto"],
            total=resumo["total"],
        )
        for item in resumo["itens"]:
            ItemPedido.objects.create(
                pedido=pedido,
                produto=item["produto"],
                quantidade=item["quantidade"],
                preco_unitario=item["produto"].preco,
                subtotal=item["subtotal"],
            )

    carrinho.esvaziar(request)

    # guardo os pedidos feitos nessa sessão pra só o próprio cliente conseguir consultar
    meus = request.session.get("meus_pedidos", [])
    meus.append(pedido.id)
    request.session["meus_pedidos"] = meus

    return JsonResponse({"mensagem": "Pedido realizado com sucesso!", "pedido": pedido_json(pedido)}, status=201)


@require_http_methods(["GET"])
def detalhe_pedido(request, pedido_id):
    if pedido_id not in request.session.get("meus_pedidos", []):
        return erro("Pedido não encontrado.", status=404)
    pedido = Pedido.objects.prefetch_related("itens__produto").get(id=pedido_id)
    return JsonResponse(pedido_json(pedido))


def pedido_json(pedido):
    valor_parcela = pedido.total / pedido.parcelas
    return {
        "id": pedido.id,
        "cliente": pedido.nome_cliente,
        "email": pedido.email,
        "entrega": f"{pedido.rua}, {pedido.numero} - {pedido.bairro}, {pedido.cidade}/{pedido.estado}",
        "forma_pagamento": pedido.get_forma_pagamento_display(),
        "parcelas": pedido.parcelas,
        "valor_parcela": dinheiro(valor_parcela),
        "itens": [
            {
                "nome": item.produto.nome,
                "quantidade": item.quantidade,
                "preco_unitario": dinheiro(item.preco_unitario),
                "subtotal": dinheiro(item.subtotal),
            }
            for item in pedido.itens.all()
        ],
        "subtotal": dinheiro(pedido.subtotal),
        "frete": dinheiro(pedido.frete),
        "desconto": dinheiro(pedido.desconto),
        "total": dinheiro(pedido.total),
        "criado_em": timezone.localtime(pedido.criado_em).isoformat(),
    }
