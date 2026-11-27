"""Popula o banco com as ferramentas amaldiçoadas da loja.

Uso:
    python manage.py popular_banco           # adiciona os produtos (se ainda não existirem)
    python manage.py popular_banco --limpar  # apaga tudo e recria do zero
"""

from django.conf import settings
from django.core.management.base import BaseCommand

from loja.models import ItemPedido, Pedido, Produto

from ._desenhos import gerar_imagens

ROXO = (150, 90, 255)
AZUL = (80, 160, 255)
VERMELHO = (235, 60, 80)
VERDE = (70, 220, 150)
DOURADO = (240, 190, 80)

# (slug, forma do desenho, cor da energia, nome, grau, preço, descrição)
PRODUTOS = [
    ("lanca-invertida", "lanca", ROXO, "Lança Invertida do Céu", "especial", "18999.90",
     "Lança de ponta bifurcada capaz de anular qualquer técnica amaldiçoada no momento do contato. "
     "Acompanha corrente de transporte. Item raríssimo: o feiticeiro que a usa não precisa de energia "
     "amaldiçoada própria.\n\nComprimento: 1,80 m · Peso: 3,2 kg · Material: aço amaldiçoado."),
    ("nuvem-errante", "bastao_tres", VERMELHO, "Nuvem Errante", "especial", "15499.00",
     "Bastão de três seções unidas por correntes. Não possui técnica embutida, então o dano depende "
     "inteiramente da força física de quem empunha. Ideal para usuários com Restrição Celestial.\n\n"
     "Comprimento aberto: 2,10 m · Peso: 4,8 kg."),
    ("corrente-mil-milhas", "corrente", AZUL, "Corrente das Mil Milhas", "1", "8790.00",
     "Corrente que se estende indefinidamente enquanto a outra ponta não estiver visível. "
     "Ótima combinação com a Lança Invertida para ataques à distância.\n\n"
     "Comprimento inicial: 5 m · Elos de aço forjado em cerimônia."),
    ("espada-osso-dragao", "espadao", VERDE, "Espada Osso de Dragão", "1", "6499.90",
     "Lâmina larga e serrilhada. Acumula o impacto de cada golpe e libera tudo de uma vez quando "
     "o usuário acerta o alvo. Exige pulso firme.\n\nComprimento: 1,40 m · Peso: 6,1 kg."),
    ("katana-alma-fendida", "katana", AZUL, "Katana Alma Fendida", "especial", "12990.00",
     "Katana que corta diretamente a alma do alvo, ignorando a resistência do corpo físico. "
     "Empunhadura revestida com tecido ritual.\n\nLâmina: 72 cm · Peso: 1,3 kg."),
    ("kunai-selo-sangue", "kunai", VERMELHO, "Par de Kunais Selo de Sangue", "3", "389.90",
     "Dupla de kunais com cabos enrolados em fita ritual vermelha. Leves, discretos e perfeitos "
     "para feiticeiros iniciantes que precisam de um plano B.\n\nVem com 2 unidades · 28 cm cada."),
    ("chicote-espinhos", "chicote", ROXO, "Chicote de Espinhos Lamentosos", "2", "1290.00",
     "Chicote longo com espinhos de metal. Cada estalo emite um lamento que desconcentra maldições "
     "de grau baixo.\n\nAlcance: 3,5 m · Cabo emborrachado com faixa de selamento."),
    ("nunchaku-uivante", "nunchaku", DOURADO, "Nunchaku Uivante", "3", "459.00",
     "Nunchaku de madeira escura que uiva quando gira em alta velocidade. Bom para treinar "
     "controle de energia amaldiçoada nas mãos.\n\nBastões de 30 cm · Corrente de 12 cm."),
    ("machado-lamina-negra", "machado", VERMELHO, "Machado Lâmina Negra", "2", "2190.00",
     "Machado de lâmina dupla que fica mais pesado a cada maldição exorcizada. Recomendado para "
     "usuários com bastante força física.\n\nComprimento: 95 cm · Peso inicial: 2,7 kg."),
    ("adaga-selamento", "adaga", DOURADO, "Adaga de Selamento Ritual", "1", "3350.00",
     "Adaga cerimonial com papel de selamento preso ao cabo. Usada para prender maldições "
     "temporariamente até a chegada de um feiticeiro de grau superior.\n\nLâmina: 25 cm."),
    ("bastao-treino", "bo", VERDE, "Bastão de Treino do Colégio", "4", "149.90",
     "Bastão simples usado nos treinos do primeiro ano. Absorve um pouco de energia amaldiçoada, "
     "o que ajuda a perceber o próprio fluxo. Ótimo custo-benefício.\n\nComprimento: 1,60 m."),
    ("oculos-visao-amaldicoada", "oculos", VERDE, "Óculos de Visão Amaldiçoada", "3", "799.00",
     "Óculos que permitem enxergar maldições mesmo para quem quase não tem energia amaldiçoada. "
     "Armação resistente a impacto.\n\nLentes tratadas · Tamanho único."),
]

GRAUS = dict(Produto.GRAUS)


class Command(BaseCommand):
    help = "Cadastra os produtos da loja e gera as imagens em media/produtos/"

    def add_arguments(self, parser):
        parser.add_argument("--limpar", action="store_true", help="Apaga produtos e pedidos antes")

    def handle(self, *args, **opcoes):
        if opcoes["limpar"]:
            ItemPedido.objects.all().delete()
            Pedido.objects.all().delete()
            Produto.objects.all().delete()
            self.stdout.write("Banco limpo.")

        pasta = settings.MEDIA_ROOT / "produtos"
        criados = 0
        for slug, forma, cor, nome, grau, preco, descricao in PRODUTOS:
            if Produto.objects.filter(nome=nome).exists():
                self.stdout.write(f"  já existe: {nome}")
                continue

            img1, img2, img3 = gerar_imagens(forma, cor, nome, GRAUS[grau], pasta, slug)
            # o banco guarda só o caminho relativo da imagem (ex: produtos/x-1.jpg)
            Produto.objects.create(
                nome=nome, descricao=descricao, preco=preco, grau=grau,
                imagem1=img1, imagem2=img2, imagem3=img3,
            )
            criados += 1
            self.stdout.write(f"  criado: {nome}")

        self.stdout.write(self.style.SUCCESS(f"{criados} produto(s) cadastrado(s)."))
