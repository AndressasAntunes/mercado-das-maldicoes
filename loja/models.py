import unicodedata

from django.db import models


def normalizar(texto):
    """Deixa o texto minúsculo e sem acento: 'Lança Invertida' -> 'lanca invertida'.

    Uso isso na busca, porque o SQLite não ignora acentos sozinho.
    """
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.lower().strip()


class Produto(models.Model):
    """Uma ferramenta amaldiçoada à venda na loja."""

    GRAUS = [
        ("especial", "Grau Especial"),
        ("1", "1º Grau"),
        ("2", "2º Grau"),
        ("3", "3º Grau"),
        ("4", "4º Grau"),
    ]

    nome = models.CharField(max_length=150)
    descricao = models.TextField()
    preco = models.DecimalField(max_digits=10, decimal_places=2)
    grau = models.CharField(max_length=10, choices=GRAUS, default="3")

    # O enunciado pede 3 imagens. Optei por 3 campos separados (img1/img2/img3)
    # porque fica mais simples no admin e no JSON. O arquivo vai pra media/produtos/
    # e o banco guarda só o caminho.
    imagem1 = models.ImageField(upload_to="produtos/")
    imagem2 = models.ImageField(upload_to="produtos/")
    imagem3 = models.ImageField(upload_to="produtos/")

    # Campo interno só pra busca: nome + descrição normalizados (sem acento).
    # É preenchido automaticamente no save(), ninguém precisa mexer nele.
    termos_busca = models.TextField(blank=True, editable=False)

    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.nome

    def save(self, *args, **kwargs):
        self.termos_busca = normalizar(f"{self.nome} {self.descricao}")
        super().save(*args, **kwargs)

    def lista_imagens(self):
        """Retorna só as imagens que existem (ignora campos vazios)."""
        return [img for img in [self.imagem1, self.imagem2, self.imagem3] if img]


class Pedido(models.Model):
    """Pedido gerado na finalização da compra."""

    FORMAS_PAGAMENTO = [
        ("pix", "Pix"),
        ("boleto", "Boleto"),
        ("cartao", "Cartão de crédito"),
    ]

    # dados do cliente
    nome_cliente = models.CharField(max_length=150)
    cpf = models.CharField(max_length=11)  # salvo só com números
    email = models.EmailField()
    telefone = models.CharField(max_length=11)

    # dados da entrega
    cep = models.CharField(max_length=8)
    rua = models.CharField(max_length=150)
    numero = models.CharField(max_length=10)
    complemento = models.CharField(max_length=100, blank=True)
    bairro = models.CharField(max_length=100)
    cidade = models.CharField(max_length=100)
    estado = models.CharField(max_length=2)

    # dados do pagamento
    # Por segurança NÃO salvo o número completo do cartão nem o CVV,
    # só os 4 últimos dígitos pra identificar.
    forma_pagamento = models.CharField(max_length=10, choices=FORMAS_PAGAMENTO)
    parcelas = models.PositiveSmallIntegerField(default=1)
    cartao_final = models.CharField(max_length=4, blank=True)
    cartao_titular = models.CharField(max_length=150, blank=True)

    # valores (sempre calculados no back-end, nunca confio no que vem do front)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    frete = models.DecimalField(max_digits=10, decimal_places=2)
    desconto = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self):
        return f"Pedido #{self.id} - {self.nome_cliente}"


class ItemPedido(models.Model):
    """Cada produto dentro de um pedido.

    Guardo o preço unitário no momento da compra, porque se o preço do produto
    mudar depois o pedido antigo não pode mudar junto.
    """

    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="itens")
    produto = models.ForeignKey(Produto, on_delete=models.PROTECT)
    quantidade = models.PositiveIntegerField()
    preco_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantidade}x {self.produto.nome}"
