
from datetime import date

from django import forms
from django.conf import settings

from .models import Produto
from .validacoes import ESTADOS, cpf_valido, somente_numeros


class ProdutoForm(forms.ModelForm):
    """Cadastro de produto (endpoint POST /api/produtos/)."""

    class Meta:
        model = Produto
        fields = ["nome", "descricao", "preco", "grau", "imagem1", "imagem2", "imagem3"]

    def clean_preco(self):
        preco = self.cleaned_data["preco"]
        if preco <= 0:
            raise forms.ValidationError("O preço precisa ser maior que zero.")
        return preco


class FinalizarPedidoForm(forms.Form):
    """Dados da finalização: cliente, entrega e pagamento."""

    # --- cliente ---
    nome = forms.CharField(max_length=150, min_length=3)
    cpf = forms.CharField(max_length=14)
    email = forms.EmailField()
    telefone = forms.CharField(max_length=15)

    # --- entrega ---
    cep = forms.CharField(max_length=9)
    rua = forms.CharField(max_length=150)
    numero = forms.CharField(max_length=10)
    complemento = forms.CharField(max_length=100, required=False)
    bairro = forms.CharField(max_length=100)
    cidade = forms.CharField(max_length=100)
    estado = forms.CharField(max_length=2)

    # --- pagamento ---
    forma_pagamento = forms.ChoiceField(choices=[("pix", "Pix"), ("boleto", "Boleto"), ("cartao", "Cartão")])
    parcelas = forms.IntegerField(required=False, min_value=1)
    cartao_numero = forms.CharField(required=False, max_length=23)
    cartao_titular = forms.CharField(required=False, max_length=150)
    cartao_validade = forms.CharField(required=False, max_length=5)
    cartao_cvv = forms.CharField(required=False, max_length=4)

    # ---------- validações campo a campo ----------

    def clean_nome(self):
        nome = self.cleaned_data["nome"].strip()
        if len(nome.split()) < 2:
            raise forms.ValidationError("Informe nome e sobrenome.")
        return nome

    def clean_cpf(self):
        cpf = somente_numeros(self.cleaned_data["cpf"])
        if not cpf_valido(cpf):
            raise forms.ValidationError("CPF inválido.")
        return cpf

    def clean_telefone(self):
        telefone = somente_numeros(self.cleaned_data["telefone"])
        # 10 dígitos = fixo com DDD, 11 = celular com DDD
        if len(telefone) not in (10, 11):
            raise forms.ValidationError("Telefone deve ter DDD + número (10 ou 11 dígitos).")
        return telefone

    def clean_cep(self):
        cep = somente_numeros(self.cleaned_data["cep"])
        if len(cep) != 8:
            raise forms.ValidationError("CEP deve ter 8 dígitos.")
        return cep

    def clean_estado(self):
        estado = self.cleaned_data["estado"].upper()
        if estado not in ESTADOS:
            raise forms.ValidationError("Estado (UF) inválido.")
        return estado

    # ---------- validação que depende de mais de um campo ----------

    def clean(self):
        dados = super().clean()
        if dados.get("forma_pagamento") != "cartao":
            dados["parcelas"] = 1
            return dados

        # Se for cartão, os dados do cartão viram obrigatórios.
        # O enunciado diz que não precisa validar o cartão de verdade (Luhn, bandeira),
        # então só confiro o formato/tipo dos campos.
        numero = somente_numeros(dados.get("cartao_numero"))
        if not 13 <= len(numero) <= 19:
            self.add_error("cartao_numero", "Número do cartão deve ter entre 13 e 19 dígitos.")
        dados["cartao_numero"] = numero

        if len((dados.get("cartao_titular") or "").strip()) < 3:
            self.add_error("cartao_titular", "Informe o nome impresso no cartão.")

        validade = dados.get("cartao_validade") or ""
        if not self._validade_ok(validade):
            self.add_error("cartao_validade", "Validade inválida ou vencida (use MM/AA).")

        cvv = somente_numeros(dados.get("cartao_cvv"))
        if len(cvv) not in (3, 4):
            self.add_error("cartao_cvv", "CVV deve ter 3 ou 4 dígitos.")

        parcelas = dados.get("parcelas") or 1
        if parcelas > settings.PARCELAS_MAXIMAS:
            self.add_error("parcelas", f"Máximo de {settings.PARCELAS_MAXIMAS} parcelas.")
        dados["parcelas"] = parcelas

        return dados

    @staticmethod
    def _validade_ok(validade):
        """Confere formato MM/AA e se o cartão não está vencido."""
        partes = validade.split("/")
        if len(partes) != 2 or not all(p.isdigit() and len(p) == 2 for p in partes):
            return False
        mes, ano = int(partes[0]), 2000 + int(partes[1])
        if not 1 <= mes <= 12:
            return False
        hoje = date.today()
        # o cartão vale até o último dia do mês da validade
        return (ano, mes) >= (hoje.year, hoje.month)
