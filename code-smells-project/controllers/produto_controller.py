import logging
import math

from flask import jsonify, request

from controllers.request_parsing import MENSAGEM_DADOS_INVALIDOS, exigir_objeto, exigir_textos, ler_json
from models import produto_model
from models.errors import DadosInvalidosError
from views.serializers import produto_to_dict

logger = logging.getLogger(__name__)

CAMPOS_NUMERICOS = (("preco", "Preço"), ("estoque", "Estoque"))
CAMPOS_OBRIGATORIOS = (("nome", "Nome"), *CAMPOS_NUMERICOS)


def listar_produtos():
    produtos = produto_model.listar()
    return jsonify({"dados": [produto_to_dict(produto) for produto in produtos], "sucesso": True}), 200


def buscar_produto(produto_id):
    produto = produto_model.buscar_por_id(produto_id)
    if produto is None:
        return jsonify({"erro": "Produto não encontrado", "sucesso": False}), 404
    return jsonify({"dados": produto_to_dict(produto), "sucesso": True}), 200


def buscar_produtos():
    produtos = produto_model.pesquisar(
        request.args.get("q", ""),
        request.args.get("categoria"),
        _ler_preco("preco_min"),
        _ler_preco("preco_max"),
    )
    return jsonify({
        "dados": [produto_to_dict(produto) for produto in produtos],
        "total": len(produtos),
        "sucesso": True,
    }), 200


def criar_produto():
    produto = _ler_produto(ler_json())
    _validar_nome_e_categoria(produto)
    _validar_tipos(produto)
    produto_id = produto_model.criar(**produto)
    logger.info("Produto criado com ID: %s", produto_id)
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(produto_id):
    dados = ler_json()
    if produto_model.buscar_por_id(produto_id) is None:
        return _produto_nao_encontrado()
    produto = _ler_produto(dados)
    _validar_tipos(produto)
    produto_model.atualizar(produto_id, **produto)
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(produto_id):
    if not produto_model.deletar(produto_id):
        return _produto_nao_encontrado()
    logger.info("Produto %s deletado", produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200


def _produto_nao_encontrado():
    return jsonify({"erro": "Produto não encontrado"}), 404


def _ler_preco(parametro):
    texto = request.args.get(parametro)
    if not texto:
        return None
    try:
        preco = float(texto)
    except ValueError:
        preco = math.nan
    if not math.isfinite(preco):
        raise DadosInvalidosError(f"{parametro} inválido")
    return preco


def _ler_produto(dados):
    if not dados:
        raise DadosInvalidosError(MENSAGEM_DADOS_INVALIDOS)
    # Listas e textos também respondem qual campo falta, como os objetos.
    presentes = dados if isinstance(dados, (dict, list, str)) else ()
    for campo, rotulo in CAMPOS_OBRIGATORIOS:
        if campo not in presentes:
            raise DadosInvalidosError(f"{rotulo} é obrigatório")
    exigir_objeto(dados)

    for campo, rotulo in CAMPOS_NUMERICOS:
        if not isinstance(dados[campo], (int, float)):
            raise DadosInvalidosError(f"{rotulo} inválido")
        if dados[campo] < 0:
            raise DadosInvalidosError(f"{rotulo} não pode ser negativo")

    return {
        "nome": dados["nome"],
        "descricao": dados.get("descricao", ""),
        "preco": dados["preco"],
        "estoque": dados["estoque"],
        "categoria": dados.get("categoria", produto_model.CATEGORIA_PADRAO),
    }


def _validar_nome_e_categoria(produto):
    """Regras aplicadas somente na criação."""
    nome = produto["nome"]
    if not isinstance(nome, (str, list, dict)):
        raise DadosInvalidosError("nome deve ser texto")
    if len(nome) < produto_model.NOME_TAMANHO_MINIMO:
        raise DadosInvalidosError("Nome muito curto")
    if len(nome) > produto_model.NOME_TAMANHO_MAXIMO:
        raise DadosInvalidosError("Nome muito longo")
    if produto["categoria"] not in produto_model.CATEGORIAS_VALIDAS:
        raise DadosInvalidosError(f"Categoria inválida. Válidas: {produto_model.CATEGORIAS_VALIDAS}")


def _validar_tipos(produto):
    exigir_textos(nome=produto["nome"], descricao=produto["descricao"], categoria=produto["categoria"])
    for campo, rotulo in CAMPOS_NUMERICOS:
        if produto[campo] != produto[campo] or produto[campo] == math.inf:
            raise DadosInvalidosError(f"{rotulo} inválido")
