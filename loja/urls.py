from django.urls import path

from . import api, views

urlpatterns = [
    # páginas
    path("", views.catalogo, name="catalogo"),
    path("produto/<int:produto_id>/", views.produto, name="produto"),
    path("carrinho/", views.carrinho, name="carrinho"),
    path("pedido/<int:pedido_id>/", views.pedido, name="pedido"),

    # API
    path("api/produtos/", api.produtos, name="api-produtos"),
    path("api/produtos/busca/", api.buscar_produtos, name="api-busca"),
    path("api/produtos/<int:produto_id>/", api.detalhe_produto, name="api-produto"),
    path("api/carrinho/", api.ver_carrinho, name="api-carrinho"),
    path("api/carrinho/itens/", api.adicionar_item, name="api-carrinho-adicionar"),
    path("api/carrinho/itens/<int:produto_id>/", api.alterar_item, name="api-carrinho-item"),
    path("api/pedidos/", api.criar_pedido, name="api-pedidos"),
    path("api/pedidos/<int:pedido_id>/", api.detalhe_pedido, name="api-pedido"),
]
