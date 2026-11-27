
import json
import shutil
import tempfile
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from .models import Pedido, Produto
from .validacoes import cpf_valido

# as imagens dos testes vão pra uma pasta temporária (não sujam a media/ de verdade)
MEDIA_TESTE = tempfile.mkdtemp()


def imagem_falsa(nome="teste.jpg"):
    arquivo = BytesIO()
    Image.new("RGB", (10, 10), "purple").save(arquivo, "JPEG")
    return SimpleUploadedFile(nome, arquivo.getvalue(), content_type="image/jpeg")


DADOS_PEDIDO = {
    "nome": "Yuji Itadori",
    "cpf": "529.982.247-25",
    "email": "yuji@jujutsu.jp",
    "telefone": "(49) 99999-1234",
    "cep": "89580-000",
    "rua": "Rua das Maldições",
    "numero": "10",
    "bairro": "Centro",
    "cidade": "Fraiburgo",
    "estado": "SC",
    "forma_pagamento": "pix",
}


class CpfTest(TestCase):
    def test_cpfs_validos(self):
        self.assertTrue(cpf_valido("529.982.247-25"))
        self.assertTrue(cpf_valido("52998224725"))

    def test_cpfs_invalidos(self):
        self.assertFalse(cpf_valido("529.982.247-24"))  # dígito errado
        self.assertFalse(cpf_valido("111.111.111-11"))  # todos iguais
        self.assertFalse(cpf_valido("123"))
        self.assertFalse(cpf_valido(""))


@override_settings(MEDIA_ROOT=MEDIA_TESTE)
class ApiTest(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TESTE, ignore_errors=True)

    def setUp(self):
        self.lanca = Produto.objects.create(
            nome="Lança Invertida do Céu", descricao="Anula técnicas", preco="100.00", grau="especial",
            imagem1=imagem_falsa(), imagem2=imagem_falsa(), imagem3=imagem_falsa(),
        )
        self.katana = Produto.objects.create(
            nome="Katana", descricao="Corta almas", preco="50.50", grau="1",
            imagem1=imagem_falsa(), imagem2=imagem_falsa(), imagem3=imagem_falsa(),
        )

    def post(self, url, dados):
        return self.client.post(url, json.dumps(dados), content_type="application/json")

    # ---------- produtos

    def test_lista_produtos(self):
        r = self.client.get("/api/produtos/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["quantidade"], 2)
        self.assertIn("/media/produtos/", r.json()["produtos"][0]["imagem"])

    def test_busca_ignora_acento_e_maiuscula(self):
        r = self.client.get("/api/produtos/busca/", {"q": "LANCA"})
        self.assertEqual([p["nome"] for p in r.json()["produtos"]], ["Lança Invertida do Céu"])

    def test_busca_sem_termo(self):
        self.assertEqual(self.client.get("/api/produtos/busca/").status_code, 400)

    def test_detalhe_tem_tres_imagens(self):
        r = self.client.get(f"/api/produtos/{self.lanca.id}/")
        self.assertEqual(len(r.json()["imagens"]), 3)
        self.assertEqual(r.json()["preco_pix"], "95.00")

    def test_detalhe_inexistente(self):
        self.assertEqual(self.client.get("/api/produtos/999/").status_code, 404)

    def test_cadastro_exige_chave(self):
        r = self.client.post("/api/produtos/", {"nome": "X"})
        self.assertEqual(r.status_code, 403)

    def test_cadastro_produto(self):
        r = self.client.post(
            "/api/produtos/",
            {"nome": "Nunchaku", "descricao": "Uiva", "preco": "45.90", "grau": "3",
             "imagem1": imagem_falsa(), "imagem2": imagem_falsa(), "imagem3": imagem_falsa()},
            headers={"X-Chave-Cadastro": "expansao-de-dominio"},
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Produto.objects.count(), 3)

    # ---------- carrinho

    def test_adicionar_soma_e_calcula_total(self):
        self.post("/api/carrinho/itens/", {"produto_id": self.lanca.id, "quantidade": 2})
        r = self.post("/api/carrinho/itens/", {"produto_id": self.katana.id, "quantidade": 1})
        c = r.json()["carrinho"]
        self.assertEqual(c["subtotal"], "250.50")
        self.assertEqual(c["frete"], "25.00")
        self.assertEqual(c["total"], "275.50")

    def test_desconto_pix(self):
        self.post("/api/carrinho/itens/", {"produto_id": self.lanca.id, "quantidade": 1})
        c = self.client.get("/api/carrinho/", {"pagamento": "pix"}).json()
        self.assertEqual(c["desconto"], "5.00")
        self.assertEqual(c["total"], "120.00")

    def test_quantidade_invalida(self):
        for qtd in [0, -1, "2", 1.5, True, 11]:
            r = self.post("/api/carrinho/itens/", {"produto_id": self.lanca.id, "quantidade": qtd})
            self.assertEqual(r.status_code, 400, qtd)

    def test_alterar_e_remover(self):
        self.post("/api/carrinho/itens/", {"produto_id": self.lanca.id, "quantidade": 1})
        r = self.client.put(f"/api/carrinho/itens/{self.lanca.id}/", json.dumps({"quantidade": 4}),
                            content_type="application/json")
        self.assertEqual(r.json()["carrinho"]["quantidade_itens"], 4)
        r = self.client.delete(f"/api/carrinho/itens/{self.lanca.id}/")
        self.assertEqual(r.json()["carrinho"]["itens"], [])

    # ---------- pedido

    def test_pedido_com_carrinho_vazio(self):
        r = self.post("/api/pedidos/", DADOS_PEDIDO)
        self.assertEqual(r.status_code, 400)

    def test_pedido_cpf_invalido(self):
        self.post("/api/carrinho/itens/", {"produto_id": self.lanca.id})
        r = self.post("/api/pedidos/", {**DADOS_PEDIDO, "cpf": "111.111.111-11"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("cpf", r.json()["erros"])
        self.assertEqual(Pedido.objects.count(), 0)

    def test_pedido_cartao_exige_dados(self):
        self.post("/api/carrinho/itens/", {"produto_id": self.lanca.id})
        r = self.post("/api/pedidos/", {**DADOS_PEDIDO, "forma_pagamento": "cartao"})
        self.assertIn("cartao_numero", r.json()["erros"])
        self.assertIn("cartao_validade", r.json()["erros"])

    def test_pedido_valido_pix(self):
        self.post("/api/carrinho/itens/", {"produto_id": self.lanca.id, "quantidade": 2})
        r = self.post("/api/pedidos/", DADOS_PEDIDO)
        self.assertEqual(r.status_code, 201)

        pedido = Pedido.objects.get()
        self.assertEqual(pedido.cpf, "52998224725")  # salvo só com números
        self.assertEqual(str(pedido.total), "215.00")  # 200 + 25 frete - 10 desconto
        self.assertEqual(pedido.itens.count(), 1)
        # carrinho esvazia depois do pedido
        self.assertEqual(self.client.get("/api/carrinho/").json()["quantidade_itens"], 0)

    def test_preco_vem_do_banco(self):
        """Mesmo que alguém mande um preço no JSON, ele é ignorado."""
        self.post("/api/carrinho/itens/", {"produto_id": self.katana.id, "quantidade": 1, "preco": "0.01"})
        self.assertEqual(self.client.get("/api/carrinho/").json()["subtotal"], "50.50")

    def test_pedido_de_outra_pessoa(self):
        self.post("/api/carrinho/itens/", {"produto_id": self.lanca.id})
        pedido_id = self.post("/api/pedidos/", DADOS_PEDIDO).json()["pedido"]["id"]
        self.assertEqual(self.client.get(f"/api/pedidos/{pedido_id}/").status_code, 200)
        self.client.logout()  # sessão nova = outra pessoa
        self.assertEqual(self.client.get(f"/api/pedidos/{pedido_id}/").status_code, 404)
