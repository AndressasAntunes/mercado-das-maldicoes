from django.contrib import admin

from .models import ItemPedido, Pedido, Produto


@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ["id", "nome", "grau", "preco"]
    search_fields = ["nome", "descricao"]
    list_filter = ["grau"]


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 0
    readonly_fields = ["produto", "quantidade", "preco_unitario", "subtotal"]


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ["id", "nome_cliente", "cpf", "forma_pagamento", "total", "criado_em"]
    search_fields = ["nome_cliente", "cpf", "email"]
    inlines = [ItemPedidoInline]
