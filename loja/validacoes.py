
import re


def somente_numeros(texto):
    """Remove tudo que não for dígito. Ex: '123.456.789-09' -> '12345678909'."""
    return re.sub(r"\D", "", texto or "")


def cpf_valido(cpf):
    """Valida um CPF pelos dígitos verificadores.

    Algoritmo:
      1. multiplica os 9 primeiros dígitos por 10, 9, 8 ... 2 e soma
      2. resto = (soma * 10) % 11 ; se der 10 vira 0 -> 1º dígito verificador
      3. repete com os 10 primeiros dígitos multiplicando por 11 ... 2 -> 2º dígito
    """
    cpf = somente_numeros(cpf)

    if len(cpf) != 11:
        return False

    # CPFs com todos os dígitos iguais (111.111.111-11) passam na conta
    # mas são inválidos, então barro antes.
    if cpf == cpf[0] * 11:
        return False

    for tamanho in (9, 10):
        soma = sum(int(cpf[i]) * (tamanho + 1 - i) for i in range(tamanho))
        digito = (soma * 10) % 11
        if digito == 10:
            digito = 0
        if digito != int(cpf[tamanho]):
            return False

    return True


ESTADOS = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
]
