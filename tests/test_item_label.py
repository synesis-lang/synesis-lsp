"""
test_item_label.py - `ITEM @ref AS rotulo` (SEP-0004) no editor

Cor do cabeçalho, rótulo repetido entre arquivos (E180) e o rótulo sob o cursor.

O lexer entrega o cabeçalho do mesmo jeito em qualquer compilador, então a cor é
testada em todos. O E180 só existe no compilador que aceita `AS`: com um anterior,
os testes usam um erro com a mesma forma, e o teste de ponta a ponta é pulado.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import ClassVar

import pytest
import synesis
from lsprotocol.types import Position
from synesis.ast import results
from synesis.ast.nodes import SourceLocation
from synesis.lsp_adapter import validate_single_file

import synesis_lsp.server as server
from synesis_lsp.converters import build_diagnostics
from synesis_lsp.definition import compute_definition
from synesis_lsp.hover import _get_word_at_position
from synesis_lsp.rename import compute_rename, prepare_rename

from .test_diagnostics_parity import BASE_SYN, BIB, TEMPLATE, _Cached, codes
from .test_semantic_tokens import tokens_de

# --------------------------------------------------------------------- cor

KW_ITEM, REF = ("keyword", "ITEM"), ("variable", "@smith-2024")


def cores(source: str, linha: int = 1) -> list[tuple[str, str]]:
    return [(tipo, texto) for n, tipo, _, texto in tokens_de(source) if n == linha]


@pytest.mark.parametrize("cabecalho, esperado", [
    ("ITEM @smith-2024 AS q7k2", [KW_ITEM, REF, ("keyword", "AS"), ("variable", "q7k2")]),
    ("item @smith-2024 as Q7-k_2",
     [("keyword", "item"), REF, ("keyword", "as"), ("variable", "Q7-k_2")]),
    ("ITEM\t@smith-2024\tAS\tq7k2  ", [KW_ITEM, REF, ("keyword", "AS"), ("variable", "q7k2")]),
    ("ITEM @smith-2024 AS item # AS x", [KW_ITEM, REF, ("keyword", "AS"), ("variable", "item")]),
    ("ITEM @smith-2024 AS", [KW_ITEM, REF, ("keyword", "AS")]),
    ("ITEM @smith-2024 ASq7k2", [KW_ITEM, REF]),
    ("ITEM @smith-2024 # AS q7k2", [KW_ITEM, REF]),
    ("ITEM @smith-2024", [KW_ITEM, REF]),
])
def test_cor_do_cabecalho(cabecalho, esperado):
    assert cores(f"{cabecalho}\n    quote: a\nEND ITEM\n") == esperado


def test_as_no_texto_de_um_campo_nao_muda_de_cor():
    """Inclusive na linha de continuação que parece um cabeçalho de ITEM."""
    src = (
        "ITEM @s1 AS q7k2\n"
        "    quote: AS x\n"
        "      As pessoas\n"
        "      ITEM @s1 AS q7k2\n"
        "    memo: AS q7k2\n"
        "END ITEM\n"
    )
    assert cores(src, 2) == [("property", "quote"), ("string", "AS x")]
    assert cores(src, 3) == [("string", "As pessoas")]
    assert cores(src, 4) == [("keyword", "ITEM"), ("variable", "@s1")]  # como sem AS
    assert cores(src, 5) == [("property", "memo"), ("string", "AS q7k2")]


# ------------------------------------------------------- E180 entre arquivos

@dataclass(frozen=True)
class _RotuloRepetido(results.ValidationError):
    """Mesma forma do `DuplicateItemLabel` do compilador que aceita `AS`."""

    first_location: SourceLocation
    CODE: ClassVar[str] = "SYNESIS_E180"

    def to_diagnostic(self) -> str:
        return "rotulo repetido"


@dataclass(frozen=True)
class _ErroDoPerFile(_RotuloRepetido):
    """Erro que o per-file também vê: o do projeto nunca é mesclado."""

    CODE: ClassVar[str] = "SYNESIS_E020"


def _mesclar(monkeypatch, raiz: Path, primeiro: str, per_file: list) -> list:
    """Diagnósticos de b.syn quando o projeto aponta b.syn:5, repetido de `primeiro`."""
    projeto = results.ValidationResult()
    for erro in (_RotuloRepetido, _ErroDoPerFile):
        projeto.add(erro(
            location=SourceLocation(Path("b.syn"), 5, 1),
            first_location=SourceLocation(Path(primeiro), 1, 1),
        ))
    cached = _Cached(SimpleNamespace(validation_result=projeto), raiz)
    monkeypatch.setattr(server, "_get_cached_for_uri", lambda ls, uri: cached)
    return server._merge_project_diagnostics(None, (raiz / "b.syn").as_uri(), per_file)


def test_rotulo_repetido_em_outro_arquivo_aparece(monkeypatch, tmp_path):
    diags = _mesclar(monkeypatch, tmp_path.resolve(), "a.syn", [])
    assert [(d.code, d.range.start.line) for d in diags] == [("SYNESIS_E180", 4)]


def test_rotulo_repetido_no_mesmo_arquivo_fica_com_o_per_file(monkeypatch, tmp_path):
    """O per-file valida o buffer. O erro do projeto é mais antigo: mesclado, ficaria
    na tela depois de corrigido."""
    assert _mesclar(monkeypatch, tmp_path.resolve(), "b.syn", []) == []


@pytest.mark.skipif(
    not hasattr(results, "DuplicateItemLabel"), reason="compilador sem `ITEM @ref AS rotulo`"
)
def test_e180_com_o_compilador_aparece_e_some(monkeypatch, tmp_path):
    raiz = tmp_path.resolve()
    (raiz / "t.synt").write_text(TEMPLATE, encoding="utf-8")
    (raiz / "t.bib").write_text(BIB, encoding="utf-8")
    (raiz / "t.synp").write_text(
        'PROJECT t\n    TEMPLATE "t.synt"\n    INCLUDE BIBLIOGRAPHY "t.bib"\n'
        '    INCLUDE ANNOTATIONS "a.syn"\n    INCLUDE ANNOTATIONS "b.syn"\nEND PROJECT\n',
        encoding="utf-8",
    )
    aberto = 'ITEM @silva2020 AS Q7K2\n    citation: "b"\nEND ITEM\n'
    (raiz / "b.syn").write_text(aberto, encoding="utf-8")
    uri = (raiz / "b.syn").as_uri()

    def diagnosticos(rotulo_no_outro: str) -> list:
        outro = BASE_SYN.replace("ITEM @silva2020", f"ITEM @silva2020 AS {rotulo_no_outro}", 1)
        (raiz / "a.syn").write_text(outro, encoding="utf-8")
        cached = _Cached(synesis.SynesisCompiler(raiz / "t.synp").compile(), raiz)
        monkeypatch.setattr(server, "_get_cached_for_uri", lambda ls, u: cached)
        per_file = build_diagnostics(validate_single_file(aberto, uri))
        assert per_file == []
        return server._merge_project_diagnostics(None, uri, per_file)

    repetido = diagnosticos("q7k2")
    assert codes(repetido) == ["SYNESIS_E180"]
    assert "a.syn" in repetido[0].message
    assert diagnosticos("outro") == []


# ------------------------------------------------------- rótulo sob o cursor

def test_rotulo_com_nome_de_conceito_nao_e_o_conceito(tmp_path):
    """Renomear o rótulo `medo` renomeava o conceito `medo` no projeto inteiro."""
    linha = "ITEM @s1 AS medo # medo"
    conceito = SimpleNamespace(location=SourceLocation(Path("o.syno"), 1, 1))
    lp = SimpleNamespace(ontology_index={"medo": conceito, "as": conceito}, sources={})
    cached = _Cached(SimpleNamespace(linked_project=lp, template=None), tmp_path)
    for texto in ("AS", "medo"):
        posicao = Position(line=0, character=linha.index(texto) + 1)
        assert prepare_rename(linha, posicao, cached) is None
        assert compute_rename(linha, posicao, "raiva", cached) is None
        assert compute_definition(linha, posicao, cached) is None

    # O bibref ao lado do rótulo e o resto da linha seguem como antes
    assert _get_word_at_position(linha, linha.index("@s1")) == "@s1"
    assert _get_word_at_position(linha, linha.rindex("medo")) == "medo"
    assert _get_word_at_position("    quote: medo", 12) == "medo"
