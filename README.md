# 呪 Mercado das Maldições

Site de vendas de **ferramentas amaldiçoadas**, inspirado em *Jujutsu Kaisen*.
Projeto #1 da disciplina de Web II (Tecnologia em Análise e Desenvolvimento de Sistemas).

| Item | Escolha |
|---|---|
| Nome da loja | Mercado das Maldições |
| Segmento | Comércio de ferramentas amaldiçoadas |
| Front-end | HTML + CSS + JavaScript puro (fetch) |
| Back-end | Python + Django 5 (API JSON, sem Django REST Framework) |
| Banco de dados | SQLite (relacional) |

---

## Como rodar

Pré-requisito: Python 3.10 ou mais novo.

```bash
# 1. criar e ativar o ambiente virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# 2. instalar as dependências (Django e Pillow)
pip install -r requirements.txt

# 3. criar as tabelas no banco
python manage.py migrate

# 4. popular o banco com os 12 produtos (gera as imagens em media/produtos/)
python manage.py popular_banco

# 5. (opcional) criar um usuário pro painel /admin
python manage.py createsuperuser

# 6. subir o servidor
python manage.py runserver
```

Acesse **http://127.0.0.1:8000**

Para rodar os testes automáticos: `python manage.py test`
Para recriar os produtos do zero: `python manage.py popular_banco --limpar`

---

## Páginas

| URL | Página | O que faz |
|---|---|---|
| `/` | Catálogo | Lista todos os produtos (imagem, preço, grau). Com `?q=` mostra o resultado da busca |
| `/produto/<id>/` | Detalhes | Galeria com as 3 imagens, descrição, preço, parcelamento e botão de adicionar (com quantidade) |
| `/carrinho/` | Carrinho + Finalização | Itens, alterar quantidade, remover, totais e o formulário de cliente, entrega e pagamento |
| `/pedido/<id>/` | Confirmação | Resumo do pedido gerado |
| `/admin/` | Painel do Django | Ver produtos e pedidos |

A finalização ficou como uma **seção da página do carrinho** (o enunciado permite as duas opções).

---

## API (resumo)

Documentação completa, com exemplos de requisição e resposta: **[docs/API.md](docs/API.md)**

| Método | Endpoint | Descrição |
|---|---|---|
| GET | `/api/produtos/` | Lista todos os produtos |
| POST | `/api/produtos/` | Cadastra um produto (multipart + chave no cabeçalho) |
| GET | `/api/produtos/busca/?q=texto` | Pesquisa por nome ou descrição |
| GET | `/api/produtos/<id>/` | Detalhes de um produto |
| GET | `/api/carrinho/` | Carrinho com subtotal, frete, desconto e total (`?pagamento=pix` aplica desconto) |
| DELETE | `/api/carrinho/` | Esvazia o carrinho |
| POST | `/api/carrinho/itens/` | Adiciona produto (`produto_id`, `quantidade`) |
| PUT | `/api/carrinho/itens/<id>/` | Altera a quantidade |
| DELETE | `/api/carrinho/itens/<id>/` | Remove o produto |
| POST | `/api/pedidos/` | Valida os dados e gera o pedido |
| GET | `/api/pedidos/<id>/` | Consulta um pedido (só da própria sessão) |

---

## Estrutura do projeto

```
mercado-das-maldicoes/
├── config/                  # configurações do Django (settings, urls)
├── loja/                    # app principal
│   ├── models.py            # Produto, Pedido, ItemPedido
│   ├── api.py               # endpoints JSON
│   ├── views.py             # entrega as páginas HTML
│   ├── forms.py             # validação do cadastro de produto e da finalização
│   ├── validacoes.py        # validação de CPF e funções auxiliares
│   ├── carrinho.py          # carrinho guardado na sessão + cálculos
│   ├── urls.py              # rotas das páginas e da API
│   ├── tests.py             # 19 testes automáticos
│   ├── management/commands/
│   │   ├── popular_banco.py # comando que cadastra os produtos
│   │   └── _desenhos.py     # gera as 3 imagens de cada produto com Pillow
│   ├── templates/loja/      # HTML (base, catálogo, produto, carrinho, pedido)
│   └── static/loja/         # CSS e JS
├── media/produtos/          # imagens dos produtos (armazenadas localmente)
├── docs/API.md              # documentação da API
└── requirements.txt
```

---

## Banco de dados

```
Produto                    Pedido                         ItemPedido
-------------------        ---------------------------    --------------------------
id                         id                             id
nome                       nome_cliente, cpf, email,      pedido_id  -> Pedido
descricao                  telefone                       produto_id -> Produto
preco                      cep, rua, numero, complemento, quantidade
grau                       bairro, cidade, estado         preco_unitario
imagem1  (caminho)         forma_pagamento, parcelas,     subtotal
imagem2  (caminho)         cartao_final, cartao_titular
imagem3  (caminho)         subtotal, frete, desconto,
termos_busca (interno)     total, criado_em
criado_em
```

- **Imagens:** ficam salvas em `media/produtos/`; o banco guarda só o caminho (ex: `produtos/katana-alma-fendida-1.jpg`). Optei pelos campos `imagem1/imagem2/imagem3`.
- **ItemPedido guarda o preço da época da compra:** se o preço do produto mudar depois, o pedido antigo continua com o valor certo.
- **Cartão:** por segurança, só são salvos os 4 últimos dígitos e o nome do titular. Número completo e CVV nunca vão pro banco.
- **termos_busca:** campo interno com nome + descrição sem acento e em minúsculo. O SQLite não ignora acentos, então sem isso buscar "lanca" não acharia "Lança".

---

## Regras de negócio, validações e cálculos (todos no back-end)

**Carrinho**
- Fica na **sessão do Django** (cookie `sessionid`), então não se perde ao recarregar a página.
- Os preços sempre vêm do banco. Se o front mandar um preço, ele é ignorado.
- A quantidade precisa ser um inteiro de 1 a 10 por produto (contando o que já está no carrinho).

**Valores**
- Frete fixo de **R$ 25,00** (o enunciado permite frete fixo).
- **Pix:** 5% de desconto sobre o subtotal.
- **Cartão:** até 6x sem juros (as opções de parcela são calculadas pela API).
- Os valores ficam em `config/settings.py` (`FRETE_FIXO`, `DESCONTO_PIX`, `PARCELAS_MAXIMAS`).

**Finalização (validações)**
| Campo | Regra |
|---|---|
| Nome | obrigatório, nome e sobrenome |
| CPF | dígitos verificadores (aceita com ou sem máscara; recusa `111.111.111-11` etc.) |
| E-mail | formato válido |
| Telefone | DDD + número (10 ou 11 dígitos) |
| CEP | 8 dígitos |
| Endereço | rua, número, bairro e cidade obrigatórios; UF precisa existir |
| Pagamento | `pix`, `boleto` ou `cartao` |
| Cartão | número com 13 a 19 dígitos, titular, validade MM/AA não vencida, CVV com 3 ou 4 dígitos, parcelas de 1 a 6 |

Como o enunciado diz que não precisa validar o cartão de verdade, a API confere só formato e tipo (sem algoritmo de Luhn ou bandeira).

O pedido é salvo dentro de uma `transaction.atomic()`: ou grava o pedido com todos os itens, ou não grava nada.

**Mensagens:** toda resposta da API tem um campo `mensagem`, e os erros de validação vêm em `erros` (`{campo: mensagem}`). O front mostra avisos ("adicionado", "inválido"…) e destaca em vermelho o campo com problema.

---

## Segurança

- **CSRF:** as páginas entregam o cookie `csrftoken` e o JS manda ele no cabeçalho `X-CSRFToken` em todo POST/PUT/DELETE.
- **Cadastro de produto:** o enunciado não pede página de cadastro, só o endpoint. Como ele é usado por Postman/Insomnia/curl, não usa CSRF e é protegido por uma chave no cabeçalho `X-Chave-Cadastro` (em produção a chave iria numa variável de ambiente).
- **Pedido:** só a sessão que fez o pedido consegue consultá-lo.
- **XSS:** textos vindos da API passam por `escapar()` antes de virar HTML.

---

## Responsividade

CSS escrito em *mobile first*, com dois pontos de quebra:
- **< 600px:** catálogo em 2 colunas, campos do formulário empilhados, busca embaixo do logo
- **≥ 600px:** catálogo com colunas automáticas, formulário em 2 colunas
- **≥ 860px:** busca no meio do topo, detalhes em 2 colunas, resumo do carrinho fixo na lateral

---

## Sobre as imagens

As imagens dos produtos são ilustrações geradas pelo próprio projeto (`_desenhos.py`, com Pillow), e não baixadas da internet, pra evitar problema de direitos autorais. Cada produto tem 3 imagens: vista geral, detalhe ampliado e ficha com nome e grau.

Projeto acadêmico. Loja fictícia, sem fins comerciais.
