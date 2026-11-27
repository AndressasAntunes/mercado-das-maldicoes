
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie


@ensure_csrf_cookie
def catalogo(request):
    return render(request, "loja/catalogo.html")


@ensure_csrf_cookie
def produto(request, produto_id):
    return render(request, "loja/produto.html", {"produto_id": produto_id})


@ensure_csrf_cookie
def carrinho(request):
    return render(request, "loja/carrinho.html")


@ensure_csrf_cookie
def pedido(request, pedido_id):
    return render(request, "loja/pedido.html", {"pedido_id": pedido_id})
