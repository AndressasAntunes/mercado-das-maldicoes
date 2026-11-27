# Documentação da API · Mercado das Maldições

Base: `http://127.0.0.1:8000`

Todas as respostas são em **JSON**. Valores em dinheiro vêm como **string com 2 casas** (`"59.90"`), porque JSON não tem tipo decimal e `float` pode arredondar errado.

### Padrão de erro

```json
{
  "mensagem": "Alguns dados estão inválidos. Confira os campos destacados.",
  "erros": { "cpf": "CPF inválido.", "cep": "CEP deve ter 8 dígitos." }
}
```

| Status | Quando |
|---|---|
| 200 | OK |
| 201 | Algo foi criado (item no carrinho, produto, pedido) |
| 400 | Dado inválido (vem `mensagem` e, se for de campo, `erros`) |
| 403 | Sem token CSRF ou sem chave de cadastro |
| 404 | Produto/pedido não encontrado |
| 405 | Método HTTP não permitido nessa rota |

### CSRF e sessão

O carrinho fica na sessão do Django. Pra testar fora do navegador (Postman/Insomnia):
1. Faça um `GET /` pra receber os cookies `csrftoken` e `sessionid`.
2. Nos POST/PUT/DELETE de carrinho e pedido, mande o cabeçalho `X-CSRFToken: <valor do cookie csrftoken>`.

O cadastro de produto **não** usa CSRF, e sim a chave `X-Chave-Cadastro`.

---

## Produtos

### `GET /api/produtos/`
Lista todos os produtos. No catálogo vai só a primeira imagem.

```json
{
  "quantidade": 12,
  "produtos": [
    {
      "id": 1,
      "nome": "Lança Invertida do Céu",
      "preco": "18999.90",
      "grau": "especial",
      "grau_nome": "Grau Especial",
      "imagem": "http://127.0.0.1:8000/media/produtos/lanca-invertida-1.jpg"
    }
  ]
}
```

### `GET /api/produtos/busca/?q=<texto>`
Pesquisa no nome e na descrição. Não diferencia maiúsculas nem acentos, e cada palavra digitada precisa aparecer.

- `?q=lanca` encontra "Lança Invertida do Céu" e "Corrente das Mil Milhas" (a descrição cita a lança)
- `?q=` vazio: **400** `"Informe o que deseja buscar no parâmetro q."`

```json
{ "busca": "katana", "quantidade": 1, "produtos": [ { "id": 5, "nome": "Katana Alma Fendida", "...": "..." } ] }
```

### `GET /api/produtos/<id>/`
Detalhes completos: as 3 imagens, a descrição e os valores já calculados.

```json
{
  "id": 5,
  "nome": "Katana Alma Fendida",
  "preco": "12990.00",
  "grau": "especial",
  "grau_nome": "Grau Especial",
  "imagem": "http://127.0.0.1:8000/media/produtos/katana-alma-fendida-1.jpg",
  "descricao": "Katana que corta diretamente a alma do alvo...",
  "preco_pix": "12340.50",
  "parcela_maxima": { "vezes": 6, "valor": "2165.00" },
  "imagens": [
    "http://127.0.0.1:8000/media/produtos/katana-alma-fendida-1.jpg",
    "http://127.0.0.1:8000/media/produtos/katana-alma-fendida-2.jpg",
    "http://127.0.0.1:8000/media/produtos/katana-alma-fendida-3.jpg"
  ],
  "no_carrinho": 0
}
```
Produto inexistente: **404** `"Produto não encontrado."`

### `POST /api/produtos/` (cadastro)
O enunciado não pede página de cadastro, mas pede o endpoint.

- Corpo: `multipart/form-data` (por causa das imagens)
- Cabeçalho obrigatório: `X-Chave-Cadastro: expansao-de-dominio`

| Campo | Tipo | Regra |
|---|---|---|
| nome | texto | obrigatório, até 150 caracteres |
| descricao | texto | obrigatório |
| preco | decimal | maior que zero |
| grau | texto | `especial`, `1`, `2`, `3` ou `4` |
| imagem1, imagem2, imagem3 | arquivo | obrigatórias, precisam ser imagens válidas |

```bash
curl -X POST http://127.0.0.1:8000/api/produtos/ \
  -H "X-Chave-Cadastro: expansao-de-dominio" \
  -F "nome=Martelo Ritual" -F "descricao=Martelo cerimonial" -F "preco=299.90" -F "grau=3" \
  -F "imagem1=@foto1.jpg" -F "imagem2=@foto2.jpg" -F "imagem3=@foto3.jpg"
```
Resposta **201**: `{ "mensagem": "Produto cadastrado!", "produto": { ...detalhes... } }`
Sem chave: **403**. Campos inválidos: **400** com `erros`.

---

## Carrinho

### `GET /api/carrinho/`
Parâmetro opcional `?pagamento=pix` para já devolver o total com 5% de desconto.

```json
{
  "itens": [
    {
      "produto": { "id": 5, "nome": "Katana Alma Fendida", "preco": "12990.00", "...": "..." },
      "quantidade": 2,
      "subtotal": "25980.00"
    }
  ],
  "quantidade_itens": 2,
  "subtotal": "25980.00",
  "frete": "25.00",
  "desconto": "1299.00",
  "total": "24706.00",
  "parcelamento": [
    { "vezes": 1, "valor": "26005.00" },
    { "vezes": 2, "valor": "13002.50" }
  ]
}
```
- `frete` é R$ 25,00 fixo (R$ 0,00 com o carrinho vazio)
- `parcelamento` é calculado sobre subtotal + frete (cartão não tem desconto)

### `POST /api/carrinho/itens/`
```json
{ "produto_id": 5, "quantidade": 2 }
```
- `quantidade` é opcional (padrão 1), precisa ser **inteiro** de 1 a 10
- Se o produto já está no carrinho, **soma** a quantidade (o total por produto não passa de 10)

**201**: `{ "mensagem": "2 unidades adicionadas ao carrinho: Katana Alma Fendida", "carrinho": { ... } }`

Erros:
| Caso | Status | Mensagem |
|---|---|---|
| `produto_id` inexistente ou inválido | 404 | Produto não encontrado. |
| `quantidade: "abc"` ou `1.5` | 400 | A quantidade precisa ser um número inteiro. |
| `quantidade: 0` | 400 | A quantidade mínima é 1. |
| passaria de 10 | 400 | Você já tem 8 no carrinho. Máximo de 10 por item. |

### `PUT /api/carrinho/itens/<produto_id>/`
Define a quantidade exata: `{ "quantidade": 3 }`
**200**: `{ "mensagem": "Quantidade atualizada.", "carrinho": { ... } }`
Produto fora do carrinho: **404**.

### `DELETE /api/carrinho/itens/<produto_id>/`
**200**: `{ "mensagem": "Item removido do carrinho.", "carrinho": { ... } }`

### `DELETE /api/carrinho/`
Esvazia tudo. **200**: `{ "mensagem": "Carrinho esvaziado.", "carrinho": { ... } }`

---

## Pedidos

### `POST /api/pedidos/`
Valida os dados, recalcula tudo pelo banco, grava `Pedido` e `ItemPedido` e esvazia o carrinho.

```json
{
  "nome": "Yuji Itadori",
  "cpf": "529.982.247-25",
  "email": "yuji@jujutsu.jp",
  "telefone": "(49) 99999-1234",
  "cep": "89580-000",
  "rua": "Rua das Maldições",
  "numero": "10",
  "complemento": "",
  "bairro": "Centro",
  "cidade": "Fraiburgo",
  "estado": "SC",
  "forma_pagamento": "cartao",
  "parcelas": 3,
  "cartao_numero": "4111 1111 1111 1111",
  "cartao_titular": "YUJI ITADORI",
  "cartao_validade": "12/30",
  "cartao_cvv": "123"
}
```
- Máscaras são aceitas (`529.982.247-25` ou `52998224725`)
- Os campos `cartao_*` e `parcelas` só são obrigatórios quando `forma_pagamento` é `cartao`
- As regras de cada campo estão no README (seção *Validações*)

**201**
```json
{
  "mensagem": "Pedido realizado com sucesso!",
  "pedido": {
    "id": 1,
    "cliente": "Yuji Itadori",
    "email": "yuji@jujutsu.jp",
    "entrega": "Rua das Maldições, 10 - Centro, Fraiburgo/SC",
    "forma_pagamento": "Cartão de crédito",
    "parcelas": 3,
    "valor_parcela": "13791.60",
    "itens": [
      { "nome": "Lança Invertida do Céu", "quantidade": 2, "preco_unitario": "18999.90", "subtotal": "37999.80" },
      { "nome": "Adaga de Selamento Ritual", "quantidade": 1, "preco_unitario": "3350.00", "subtotal": "3350.00" }
    ],
    "subtotal": "41349.80",
    "frete": "25.00",
    "desconto": "0.00",
    "total": "41374.80",
    "criado_em": "2026-11-10T11:00:20.074169-03:00"
  }
}
```

**400** (exemplo com dados errados)
```json
{
  "mensagem": "Alguns dados estão inválidos. Confira os campos destacados.",
  "erros": {
    "nome": "Informe nome e sobrenome.",
    "cpf": "CPF inválido.",
    "telefone": "Telefone deve ter DDD + número (10 ou 11 dígitos).",
    "cep": "CEP deve ter 8 dígitos.",
    "estado": "Estado (UF) inválido.",
    "cartao_validade": "Validade inválida ou vencida (use MM/AA).",
    "cartao_cvv": "CVV deve ter 3 ou 4 dígitos."
  }
}
```
Carrinho vazio: **400** `"Seu carrinho está vazio."`

### `GET /api/pedidos/<id>/`
Devolve o mesmo objeto `pedido` acima. Só funciona na sessão que fez o pedido; para outras pessoas responde **404**.
