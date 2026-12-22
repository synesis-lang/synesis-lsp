"""
server.py - Servidor LSP principal para Synesis usando pygls

Propósito:
    Servidor Language Server Protocol que fornece validação em tempo real
    para arquivos Synesis (.syn, .synp, .synt, .syno) em editores compatíveis.

Componentes principais:
    - SynesisLanguageServer: Servidor principal com pygls
    - validate_document: Função de validação usando lsp_adapter
    - Event handlers: did_open, did_change, did_close

Dependências críticas:
    - pygls: Framework LSP
    - synesis.lsp_adapter: Interface com compilador
    - synesis_lsp.converters: Conversão de tipos

Exemplo de uso:
    python -m synesis_lsp.server

Notas de implementação:
    - Comunica via STDIO (entrada/saída padrão)
    - Validação imediata em did_change (sem debounce)
    - Cache de contexto (template/bibliografia) por workspace
    - Tratamento robusto de exceções (nunca crasha)
    - Validação pode ser desabilitada via synesis.validation.enabled

Gerado conforme: Especificação Synesis v1.1 + ADR-002 LSP
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
import time
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _pkg_version
from pathlib import Path
from typing import Optional
from urllib.parse import unquote, urlparse

from lsprotocol.types import (
    TEXT_DOCUMENT_CODE_ACTION,
    TEXT_DOCUMENT_COMPLETION,
    TEXT_DOCUMENT_DEFINITION,
    TEXT_DOCUMENT_DID_CHANGE,
    TEXT_DOCUMENT_DID_CLOSE,
    TEXT_DOCUMENT_DID_OPEN,
    TEXT_DOCUMENT_DID_SAVE,
    TEXT_DOCUMENT_DOCUMENT_SYMBOL,
    TEXT_DOCUMENT_HOVER,
    TEXT_DOCUMENT_INLAY_HINT,
    TEXT_DOCUMENT_PREPARE_RENAME,
    TEXT_DOCUMENT_PREPARE_TYPE_HIERARCHY,
    TEXT_DOCUMENT_REFERENCES,
    TEXT_DOCUMENT_RENAME,
    TEXT_DOCUMENT_SEMANTIC_TOKENS_FULL,
    TEXT_DOCUMENT_SIGNATURE_HELP,
    TYPE_HIERARCHY_SUBTYPES,
    TYPE_HIERARCHY_SUPERTYPES,
    WORKSPACE_DID_CHANGE_CONFIGURATION,
    WORKSPACE_DID_CHANGE_WATCHED_FILES,
    CodeActionParams,
    CompletionOptions,
    CompletionParams,
    DefinitionParams,
    DidChangeConfigurationParams,
    DidChangeTextDocumentParams,
    DidChangeWatchedFilesParams,
    DidCloseTextDocumentParams,
    DidOpenTextDocumentParams,
    DidSaveTextDocumentParams,
    DocumentSymbolParams,
    HoverParams,
    InlayHintParams,
    PrepareRenameParams,
    ReferenceParams,
    RenameParams,
    SemanticTokens,
    SemanticTokensParams,
    SignatureHelpOptions,
    SignatureHelpParams,
    TypeHierarchyPrepareParams,
    TypeHierarchySubtypesParams,
    TypeHierarchySupertypesParams,
)
from pygls.server import LanguageServer

# Importa do compilador e converters locais
try:
    from synesis.lsp_adapter import (
        discover_context,
        find_workspace_root,
        invalidate_cache,
        validate_single_file,
    )
except ImportError as e:
    raise ImportError(
        "Package 'synesis' not found. Run: pip install synesis"
    ) from e

from synesis_lsp.abstract_viewer import get_abstract
from synesis_lsp.blocks import get_blocks
from synesis_lsp.cache import FileState, WorkspaceCache
from synesis_lsp.code_actions import compute_code_actions
from synesis_lsp.completion import compute_completions
from synesis_lsp.converters import build_diagnostics, enrich_error_message
from synesis_lsp.definition import compute_definition
from synesis_lsp.explorer_requests import get_codes, get_excerpts, get_references, get_relations
from synesis_lsp.graph import get_relation_graph
from synesis_lsp.hover import _get_word_at_position, compute_hover
from synesis_lsp.inlay_hints import compute_inlay_hints
from synesis_lsp.ontology_annotations import get_ontology_annotations
from synesis_lsp.ontology_topics import get_ontology_topics
from synesis_lsp.references import compute_references
from synesis_lsp.rename import compute_rename, prepare_rename
from synesis_lsp.semantic_tokens import build_legend, compute_semantic_tokens
from synesis_lsp.shared_includes import (
    build_shared_include_index,
    shared_targets_fingerprint,
)
from synesis_lsp.signature_help import compute_signature_help
from synesis_lsp.symbols import compute_document_symbols
from synesis_lsp.template_info import serialize_template

# Silence pygls internal chatter — only warnings and errors are relevant to the user.
logging.getLogger("pygls.feature_manager").setLevel(logging.WARNING)
logging.getLogger("pygls.server").setLevel(logging.WARNING)
logging.getLogger("pygls.protocol").setLevel(logging.WARNING)

_LOG_LEVEL_MAP = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
}

def _resolve_log_level(cli_level: Optional[str]) -> int:
    """Resolve log level: CLI arg → env var SYNESIS_LSP_LOG_LEVEL → INFO."""
    raw = cli_level or os.environ.get("SYNESIS_LSP_LOG_LEVEL", "INFO")
    return _LOG_LEVEL_MAP.get(raw.upper(), logging.INFO)

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)
_startup_logged = False


def _tty() -> bool:
    return hasattr(sys.stderr, "isatty") and sys.stderr.isatty()


def _splash() -> None:
    """Print the startup splash screen to stderr."""
    try:
        from synesis_lsp import __version__ as lsp_ver
    except Exception:
        lsp_ver = "unknown"

    try:
        from importlib.metadata import version as _v
        core_ver = _v("synesis")
    except Exception:
        try:
            import synesis as _syn
            core_ver = getattr(_syn, "__version__", "unknown")
        except Exception:
            core_ver = "unknown"

    try:
        import synesis as _syn
        core_file = getattr(_syn, "__file__", None)
        core_path = str(Path(core_file).resolve()) if core_file else "unknown"
    except Exception:
        core_path = "unknown"

    python_ver = f"Python {sys.version_info.major}.{sys.version_info.minor}"
    python_exe = str(Path(sys.executable).resolve())

    def _c(text: str, code: str) -> str:
        return f"\033[{code}m{text}\033[0m" if _tty() else text

    col = 17  # label column width

    lines = [
        "",
        _c("SYNESIS LANGUAGE SERVER", "1;32") + f" (v{lsp_ver})"
        + " | " + _c(f"Core (v{core_ver})", "2"),
        "Copyright (c) 2011-2026 Christian Maciel de Britto — https://github.com/synesis-lang",
        "Language server for knowledge engineering.",
        "",
        _c("Runtime Environment:", "33"),
        f"  {'Interpreter'.ljust(col)}  {python_ver}  ({python_exe})",
        f"  {'Core Module'.ljust(col)}  {core_path}",
        "",
        _c("Registered Capabilities:", "33"),
        f"  {'LSP Core'.ljust(col)}  Semantic Tokens, Hover, Completion, Definition, Rename, Inlay Hints",
        f"  {'Workspace'.ljust(col)}  Document Synchronization, File Watching",
        f"  {'Synesis Graph'.ljust(col)}  getRelationGraph, getCodes, getReferences, getOntologyTopics",
        f"  {'Synesis Engine'.ljust(col)}  loadProject, validateWorkspace, getProjectStats",
        "",
    ]

    out = "\n".join(lines) + "\n"
    sys.stderr.write(out)
    sys.stderr.flush()


class SynesisLanguageServer(LanguageServer):
    """
    Servidor LSP especializado para Synesis.

    Attributes:
        workspace_documents: Mapeamento de workspace_root -> set de URIs abertos
                            Usado para revalidar documentos após mudanças em .synp/.synt/.bib
        validation_enabled: Flag de controle para habilitar/desabilitar validação em tempo real

    Nota sobre Cache:
        - O cache de ValidationContext é gerenciado pelo módulo lsp_adapter
        - O cache do lsp_adapter valida automaticamente mtimes dos arquivos
        - Este servidor apenas rastreia documentos abertos e invalida o cache
          quando arquivos de contexto (.synp/.synt/.bib) são modificados
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.workspace_documents: dict[str, set[str]] = {}
        self.validation_enabled: bool = True  # Habilitado por padrão
        # synesisExplorer.diagnostics.checkCodes: E004 por código sem conceito na
        # ontologia. Desligado (padrão), o compilador publica só o resumo E090.
        self.check_codes: bool = False
        self.workspace_cache: WorkspaceCache = WorkspaceCache()
        # Raiz do projeto → URIs com diagnóstico na última compilação publicada
        self._project_diagnostic_uris: dict[str, set[str]] = {}
        # Debounce state (Fase 1 — padrão Pyright scheduleReanalysis)
        self._pending_validations: dict[str, asyncio.TimerHandle] = {}
        self._validation_debounce_s: float = 0.3  # 300ms
        # Dirty flags por arquivo (Fase 2 — padrão Pyright WriteableData)
        self._file_states: dict[str, FileState] = {}
        self._context_versions: dict[str, int] = {}  # workspace_key → versão
        # URI do documento com foco atual (Fase 5 — priorização)
        self._last_focused_uri: Optional[str] = None
        # Tasks de validação em andamento (Fase 6 — cancelamento)
        self._validation_tasks: dict[str, asyncio.Task] = {}


# Instância global do servidor
server = SynesisLanguageServer("synesis-lsp", "v0.14.5")


def _resolve_workspace_root(ls: SynesisLanguageServer, params) -> Optional[str]:
    """
    Resolve o workspace root a partir dos parâmetros ou documentos abertos.

    Estratégia:
        1. Se params é dict com 'workspaceRoot', usa diretamente
        2. Se params é lista com primeiro elemento dict com 'workspaceRoot', usa esse
        3. Senão, tenta extrair do primeiro documento aberto via _find_workspace_root
    """
    # Tenta extrair de params
    if isinstance(params, dict):
        if "workspaceRoot" in params:
            return params["workspaceRoot"]
        if "rootUri" in params:
            return params["rootUri"]
        if "rootPath" in params:
            return params["rootPath"]
    if isinstance(params, list) and len(params) > 0:
        first = params[0]
        if isinstance(first, dict):
            if "workspaceRoot" in first:
                return first["workspaceRoot"]
            if "rootUri" in first:
                return first["rootUri"]
            if "rootPath" in first:
                return first["rootPath"]

    # Fallback: usa primeiro documento aberto
    for workspace_key, doc_uris in ls.workspace_documents.items():
        if doc_uris:
            return workspace_key

    # Último recurso: tenta workspace folders do LSP
    if ls.workspace and hasattr(ls.workspace, "folders"):
        folders = ls.workspace.folders
        if folders:
            first_folder = next(iter(folders.values()), None)
            if first_folder:
                return first_folder.uri

    return None


def _normalize_workspace_path(workspace_root) -> Optional[Path]:
    """
    Normaliza workspace_root para Path, aceitando path ou file URI.

    Mantém o caminho sem resolve() para evitar dependência do filesystem.
    """
    if not workspace_root:
        return None

    if isinstance(workspace_root, Path):
        return workspace_root

    if not isinstance(workspace_root, str):
        return None

    if workspace_root.startswith("file://"):
        parsed = urlparse(workspace_root)
        path_str = unquote(parsed.path or "")

        # UNC paths: file://server/share/path -> //server/share/path
        if parsed.netloc:
            path_str = f"//{parsed.netloc}{path_str}"

        # Windows drive: /d:/path -> d:/path
        if len(path_str) >= 3 and path_str[0] == "/" and path_str[2] == ":":
            path_str = path_str[1:]

        return Path(path_str)

    return Path(workspace_root)


def _workspace_key(workspace_root) -> Optional[str]:
    """Normaliza workspace_root para chave consistente do cache."""
    path = _normalize_workspace_path(workspace_root)
    if not path:
        return None

    key = path.as_posix()
    if sys.platform.startswith("win"):
        key = key.lower()
    return key


def _extract_synp_path(params) -> Optional[str]:
    """Extrai synpPath dos params (dict ou lista)."""
    if isinstance(params, dict):
        return params.get("synpPath")
    if isinstance(params, list) and len(params) > 0:
        first = params[0]
        if isinstance(first, dict):
            return first.get("synpPath")
    return None


def _compute_workspace_fingerprint(root: Path) -> str:
    """
    Fingerprint rápido do workspace baseado em max(mtime) + contagem de arquivos.

    Substitui a implementação anterior (SHA1 + stat por arquivo) por uma versão
    que elimina a construção de string por arquivo e o custo do SHA1 incremental.
    Verifica apenas o mtime máximo entre os arquivos Synesis relevantes — suficiente
    para detectar qualquer mudança sem overhead de hash criptográfico.

    Inclui: .synp, .syn, .syno, .synt, .bib

    Inclui tambem os alvos de `INCLUDE SHARED ONTOLOGY`, que vivem FORA da raiz
    e portanto escapam do os.walk. Sem isso, editar a ontologia compartilhada
    nao mudaria o fingerprint e o loadProject devolveria cache obsoleto.
    """
    exts = {".synp", ".syn", ".syno", ".synt", ".bib"}
    max_mtime: float = 0.0
    file_count: int = 0

    root_path = root if root.is_dir() else root.parent

    for dirpath, dirnames, filenames in os.walk(root_path):
        dirnames.sort()
        for name in filenames:
            if Path(name).suffix.lower() not in exts:
                continue
            file_count += 1
            try:
                mtime = os.path.getmtime(os.path.join(dirpath, name))
                if mtime > max_mtime:
                    max_mtime = mtime
            except OSError:
                continue

    base = f"{file_count}:{max_mtime}"

    # Alvos externos de INCLUDE SHARED ONTOLOGY (fora do os.walk acima).
    # Projeto sem SHARED: sufixo vazio -> fingerprint byte-identico ao anterior.
    try:
        shared = shared_targets_fingerprint(build_shared_include_index(root))
    except Exception as exc:  # nunca derrubar o fingerprint por causa disto
        logger.debug("fingerprint: failed to index INCLUDE SHARED: %s", exc)
        shared = ""

    return f"{base}|{shared}" if shared else base


def _shared_includes_payload(root: Path) -> list:
    """Alvos de INCLUDE SHARED ONTOLOGY para a extensao instalar watchers.

    A ontologia compartilhada vive fora da pasta do projeto, entao o
    `onDidSaveTextDocument` do editor nunca ve suas edicoes (git pull, outra
    janela, arquivo de rede). A extensao precisa de um FileSystemWatcher por
    alvo — e do indice reverso, para saber quais projetos invalidar.

    Lista vazia quando nenhum projeto usa SHARED (todo projeto legado).
    """
    try:
        index = build_shared_include_index(root)
    except Exception as exc:
        logger.debug("sharedIncludes: failed to index: %s", exc)
        return []
    return [
        {"target": str(target), "projects": [str(p) for p in projects]}
        for target, projects in sorted(index.targets.items())
    ]


def _get_versions() -> dict:
    """Retorna versões do LSP e do compilador para incluir nas respostas."""
    try:
        lsp_ver = _pkg_version("synesis-lsp")
    except PackageNotFoundError:
        try:
            from synesis_lsp import __version__ as lsp_ver  # type: ignore
        except Exception:
            lsp_ver = "unknown"

    try:
        compiler_ver = _pkg_version("synesis")
    except PackageNotFoundError:
        try:
            import synesis as _syn
            compiler_ver = getattr(_syn, "__version__", "unknown")
        except Exception:
            compiler_ver = "unknown"

    return {"lsp_version": lsp_ver, "compiler_version": compiler_ver}


@server.command("synesis/loadProject")
def load_project(ls: SynesisLanguageServer, params) -> dict:
    """
    Compila projeto completo e armazena resultado em cache.

    Retorna estatísticas do projeto (não o JSON completo de ~21MB).
    O resultado fica em cache para servir custom requests subsequentes.
    """
    try:
        workspace_root = _resolve_workspace_root(ls, params)
        if not workspace_root:
            return {"success": False, "error": "Workspace not found"}

        workspace_path = _normalize_workspace_path(workspace_root)
        if not workspace_path:
            return {"success": False, "error": "Invalid workspace"}

        # Resolver .synp: synpPath explícito ou busca automática
        synp_files = []
        synp_path_str = _extract_synp_path(params)
        if synp_path_str:
            synp_path = Path(synp_path_str)
            if not synp_path.is_absolute():
                base_dir = workspace_path if workspace_path.is_dir() else workspace_path.parent
                synp_path = (base_dir / synp_path).resolve()
            if not synp_path.exists() or synp_path.suffix.lower() != ".synp":
                return {"success": False, "error": "synpPath invalid or not found"}
            synp_files = [synp_path]
        else:
            if workspace_path.suffix.lower() == ".synp":
                synp_files = [workspace_path]
            else:
                if workspace_path.is_file():
                    workspace_path = workspace_path.parent
                synp_files = sorted(workspace_path.glob("**/*.synp"))
            if not synp_files:
                return {"success": False, "error": "No .synp file found"}

        fingerprint_root = workspace_path if workspace_path.is_dir() else workspace_path.parent
        fingerprint = _compute_workspace_fingerprint(fingerprint_root)

        # Se fingerprint igual ao cache, reaproveitar
        ws_key = _workspace_key(workspace_path)
        cached = ls.workspace_cache.get(ws_key) if ws_key else None
        if cached and cached.fingerprint == fingerprint and cached.check_codes == ls.check_codes:
            stats = cached.result.stats

            # Bump context_version → dirty-flag força revalidação dos docs abertos.
            # Necessário porque o LSP pode ter validado arquivos com contexto vazio
            # (did_open antes de loadProject completar) e o cache de diagnósticos ficou stale.
            # Publicar diagnósticos do compilador para todos os arquivos do projeto
            _publish_compilation_diagnostics(
                ls, cached.result.validation_result, fingerprint_root
            )

            if ws_key:
                ls._context_versions[ws_key] = ls._context_versions.get(ws_key, 0) + 1
            if ws_key and ws_key in ls.workspace_documents:
                logger.debug(
                    "loadProject (cached): scheduling revalidation of %d documents",
                    len(ls.workspace_documents[ws_key]),
                )
                asyncio.ensure_future(
                    _revalidate_workspace_deferred(ls, ws_key, ls._last_focused_uri)
                )

            return {
                "success": True,
                "cached": True,
                "stats": {
                    "source_count": stats.source_count,
                    "item_count": stats.item_count,
                    "ontology_count": stats.ontology_count,
                    "code_count": stats.code_count,
                    "chain_count": stats.chain_count,
                    "triple_count": stats.triple_count,
                },
                "has_errors": cached.result.has_errors(),
                "has_warnings": cached.result.has_warnings(),
                "sharedIncludes": _shared_includes_payload(fingerprint_root),
                **_get_versions(),
            }

        logger.info(f"Compiling project: {synp_files[0]}")

        # Compilar via disco (~3.7s)
        from synesis.compiler import SynesisCompiler

        compiler = SynesisCompiler(synp_files[0], check_codes=ls.check_codes)
        result = compiler.compile()

        # Cachear resultado
        if not ws_key:
            return {"success": False, "error": "Invalid workspace"}
        ls.workspace_cache.put(
            ws_key, result, workspace_path, fingerprint=fingerprint,
            check_codes=compiler.check_codes, synp_path=synp_files[0],
        )

        # Publicar diagnósticos de compilação para TODOS os arquivos do projeto
        # (não apenas os abertos no editor). Erros cross-file (linkagem, ontologia,
        # duplicatas) só existem no resultado do compilador.
        _publish_compilation_diagnostics(ls, result.validation_result, fingerprint_root)

        # Invalidar _context_cache do lsp_adapter para forçar redescoberta de contexto
        # na próxima chamada a validate_single_file (garante template atualizado)
        invalidate_cache(workspace_path)

        # Bump context_version → dirty-flag força revalidação dos docs abertos
        if ws_key:
            ls._context_versions[ws_key] = ls._context_versions.get(ws_key, 0) + 1

        # Agendar revalidação deferida de todos os documentos abertos no workspace
        if ws_key and ws_key in ls.workspace_documents:
            logger.debug(
                "loadProject: scheduling revalidation of %d documents",
                len(ls.workspace_documents[ws_key]),
            )
            asyncio.ensure_future(
                _revalidate_workspace_deferred(ls, ws_key, ls._last_focused_uri)
            )

        # Retornar estatísticas (leve)
        return {
            "success": True,
            "stats": {
                "source_count": result.stats.source_count,
                "item_count": result.stats.item_count,
                "ontology_count": result.stats.ontology_count,
                "code_count": result.stats.code_count,
                "chain_count": result.stats.chain_count,
                "triple_count": result.stats.triple_count,
            },
            "has_errors": result.has_errors(),
            "has_warnings": result.has_warnings(),
            "sharedIncludes": _shared_includes_payload(fingerprint_root),
            **_get_versions(),
        }
    except ImportError:
        return {"success": False, "error": "synesis compiler not found"}
    except Exception as e:
        # Trata SynesisSyntaxError e outros erros
        # Usa error_handler para mensagem pedagógica enriquecida
        location = getattr(e, "location", None)
        enriched_msg = enrich_error_message(
            e,
            source=None,  # Não temos source aqui (compilação de projeto)
            filename=str(synp_files[0]) if "synp_files" in dir() else None,
        )
        error_dict = {"success": False, "error": enriched_msg}
        if location:
            error_dict["location"] = {
                "file": str(location.file),
                "line": location.line,
                "column": location.column,
            }
        logger.error(f"loadProject failed: {e}", exc_info=True)
        return error_dict


@server.command("synesis/getProjectStats")
def get_project_stats(ls: SynesisLanguageServer, params) -> dict:
    """
    Retorna estatísticas do projeto compilado a partir do cache.

    Requer que synesis/loadProject tenha sido chamado antes.
    """
    workspace_root = _resolve_workspace_root(ls, params)
    if not workspace_root:
        return {"success": False, "error": "Workspace not found"}

    workspace_key = _workspace_key(workspace_root)
    if not workspace_key:
        return {"success": False, "error": "Invalid workspace"}

    cached = ls.workspace_cache.get(workspace_key)
    if not cached:
        return {
            "success": False,
            "error": "Project not loaded. Call synesis/loadProject first.",
        }

    stats = cached.result.stats
    return {
        "success": True,
        "stats": {
            "source_count": stats.source_count,
            "item_count": stats.item_count,
            "ontology_count": stats.ontology_count,
            "code_count": stats.code_count,
            "chain_count": stats.chain_count,
            "triple_count": stats.triple_count,
        },
    }


@server.feature(
    TEXT_DOCUMENT_SEMANTIC_TOKENS_FULL,
    build_legend(),
)
def semantic_tokens_full(
    ls: SynesisLanguageServer, params: SemanticTokensParams
) -> SemanticTokens:
    """
    Retorna tokens semânticos para colorização baseada no AST.

    Extrai relações válidas do template compilado (via workspace_cache) para que
    relações custom do template sejam reconhecidas. Se o cache ainda não existir
    (LSP não terminou loadProject), usa as relações padrão como fallback.
    """
    uri = params.text_document.uri
    doc = ls.workspace.get_document(uri)
    relation_names = _extract_relation_names(ls, uri)
    return compute_semantic_tokens(doc.source, uri, relation_names)


def _extract_relation_names(ls: SynesisLanguageServer, uri: str) -> frozenset[str] | None:
    """Extrai nomes de relação de todos os FieldSpec do template em cache para o workspace do URI."""
    cached = _get_cached_for_uri(ls, uri)
    if not cached:
        return None
    template = getattr(cached.result, "template", None)
    if not template:
        return None
    field_specs = getattr(template, "field_specs", {}) or {}
    names: set[str] = set()
    for spec in field_specs.values():
        relations = getattr(spec, "relations", None)
        if isinstance(relations, dict):
            names.update(relations.keys())
    return frozenset(names) if names else None


@server.feature(TEXT_DOCUMENT_DOCUMENT_SYMBOL)
def document_symbol(
    ls: SynesisLanguageServer, params: DocumentSymbolParams
) -> list:
    """
    Retorna document symbols para outline/breadcrumb do editor.

    Usa compile_string (~3-69ms) para extrair blocos SOURCE, ITEM, ONTOLOGY.
    """
    uri = params.text_document.uri
    doc = ls.workspace.get_document(uri)
    return compute_document_symbols(doc.source, uri)


@server.feature(TEXT_DOCUMENT_HOVER)
def hover(ls: SynesisLanguageServer, params: HoverParams):
    """
    Retorna informação contextual ao passar o mouse.

    @bibref → bibliografia, campo: → template, código → ontologia.
    Depende do workspace_cache; retorna None se cache vazio.
    """
    uri = params.text_document.uri
    doc = ls.workspace.get_document(uri)

    cached_result = _get_cached_for_uri(ls, uri)

    return compute_hover(doc.source, params.position, cached_result)


@server.feature(TEXT_DOCUMENT_INLAY_HINT)
def inlay_hint(ls: SynesisLanguageServer, params: InlayHintParams):
    """
    Retorna inlay hints com (Autor, Ano) após cada @bibref.

    Depende do workspace_cache; retorna [] se cache vazio.
    """
    uri = params.text_document.uri
    doc = ls.workspace.get_document(uri)

    cached_result = _get_cached_for_uri(ls, uri)

    return compute_inlay_hints(doc.source, cached_result, params.range)


@server.feature(TEXT_DOCUMENT_DEFINITION)
def definition(ls: SynesisLanguageServer, params: DefinitionParams):
    """
    Go-to-definition: @bibref → SOURCE, código → ONTOLOGY.

    Depende do workspace_cache; retorna None se cache vazio.
    """
    uri = params.text_document.uri
    doc = ls.workspace.get_document(uri)

    cached_result = _get_cached_for_uri(ls, uri)

    return compute_definition(doc.source, params.position, cached_result)


@server.feature(TEXT_DOCUMENT_REFERENCES)
def references(ls: SynesisLanguageServer, params: ReferenceParams):
    """
    Find All References: encontra todas as referências a codes e bibrefs.

    Depende do workspace_cache; retorna None se cache vazio.
    """
    uri = params.text_document.uri
    doc = ls.workspace.get_document(uri)

    cached_result = _get_cached_for_uri(ls, uri)
    if not cached_result:
        return None

    # Extrair palavra na posição do cursor
    line_idx = params.position.line
    lines = doc.source.split("\n")
    if line_idx >= len(lines):
        return None

    line = lines[line_idx]
    char_idx = params.position.character

    # Extrair palavra (incluindo @ para bibrefs)
    word = _get_word_at_position(line, char_idx)
    if not word:
        return None

    # Extrair workspace_root
    workspace_root = None
    workspace_folders = getattr(ls, "workspace", None)
    if workspace_folders:
        folders = getattr(workspace_folders, "folders", None)
        if folders and len(folders) > 0:
            workspace_root = Path(folders[0].uri.replace("file:///", "").replace("file://", ""))

    # Incluir declaração se context.includeDeclaration for True
    include_declaration = params.context.include_declaration if params.context else True

    return compute_references(cached_result, word, workspace_root, include_declaration)


def _workspace_root(ls) -> Optional[Path]:
    folders = getattr(getattr(ls, "workspace", None), "folders", None)
    if folders:
        first = next(iter(folders.values())) if isinstance(folders, dict) else folders[0]
        return Path(first.uri.replace("file:///", "").replace("file://", ""))
    return None


@server.feature(TEXT_DOCUMENT_PREPARE_TYPE_HIERARCHY)
def prepare_type_hierarchy(ls: SynesisLanguageServer, params: TypeHierarchyPrepareParams):
    """Show Type Hierarchy num conceito: supertipos = pais, subtipos = filhos.

    Le a hierarquia adotada (papeis HIERARCHY do .syno) do projeto compilado.
    """
    uri = params.text_document.uri
    doc = ls.workspace.get_document(uri)
    cached_result = _get_cached_for_uri(ls, uri)
    lines = doc.source.split("\n")
    if not cached_result or params.position.line >= len(lines):
        return None
    word = _get_word_at_position(lines[params.position.line], params.position.character)
    if not word:
        return None
    from synesis_lsp.hierarchy import type_hierarchy_item

    return type_hierarchy_item(cached_result, word, _workspace_root(ls))


@server.feature(TYPE_HIERARCHY_SUPERTYPES)
def type_hierarchy_supertypes(ls: SynesisLanguageServer, params: TypeHierarchySupertypesParams):
    from synesis_lsp.hierarchy import supertypes

    cached_result = _get_cached_for_uri(ls, params.item.uri)
    return supertypes(cached_result, params.item, _workspace_root(ls))


@server.feature(TYPE_HIERARCHY_SUBTYPES)
def type_hierarchy_subtypes(ls: SynesisLanguageServer, params: TypeHierarchySubtypesParams):
    from synesis_lsp.hierarchy import subtypes

    cached_result = _get_cached_for_uri(ls, params.item.uri)
    return subtypes(cached_result, params.item, _workspace_root(ls))


@server.feature(TEXT_DOCUMENT_CODE_ACTION)
def code_action(ls: SynesisLanguageServer, params: CodeActionParams):
    """
    Code Actions: quick fixes para erros comuns (campos desconhecidos, etc.).

    Depende do workspace_cache; retorna None se cache vazio.
    """
    uri = params.text_document.uri
    cached_result = _get_cached_for_uri(ls, uri)

    return compute_code_actions(
        uri=uri,
        range_=params.range,
        diagnostics=params.context.diagnostics,
        cached_result=cached_result
    )


@server.feature(
    TEXT_DOCUMENT_COMPLETION,
    CompletionOptions(trigger_characters=["@", ":", ">"]),
)
def completion(ls: SynesisLanguageServer, params: CompletionParams):
    """
    Autocomplete: bibrefs após @, códigos da ontologia, campos do template.

    Depende do workspace_cache; retorna lista vazia se cache vazio.
    """
    uri = params.text_document.uri
    doc = ls.workspace.get_document(uri)

    cached_result = _get_cached_for_uri(ls, uri)

    trigger_char = None
    if params.context:
        trigger_char = getattr(params.context, "trigger_character", None)

    return compute_completions(doc.source, params.position, cached_result, trigger_char)


@server.feature(
    TEXT_DOCUMENT_SIGNATURE_HELP,
    SignatureHelpOptions(trigger_characters=[":"]),
)
def signature_help(ls: SynesisLanguageServer, params: SignatureHelpParams):
    """
    Mostra definição do campo durante preenchimento de valor.

    Trigger: após "campo:". Exibe tipo, escopo e descrição do FieldSpec.
    """
    uri = params.text_document.uri
    doc = ls.workspace.get_document(uri)

    cached_result = _get_cached_for_uri(ls, uri)

    return compute_signature_help(doc.source, params.position, cached_result)


@server.feature(TEXT_DOCUMENT_PREPARE_RENAME)
def prepare_rename_handler(ls: SynesisLanguageServer, params: PrepareRenameParams):
    """
    Verifica se o símbolo sob o cursor é renomeável.

    Retorna Range do símbolo se renomeável, None caso contrário.
    """
    uri = params.text_document.uri
    doc = ls.workspace.get_document(uri)

    cached_result = _get_cached_for_uri(ls, uri)

    return prepare_rename(doc.source, params.position, cached_result)


@server.feature(TEXT_DOCUMENT_RENAME)
def rename(ls: SynesisLanguageServer, params: RenameParams):
    """
    Renomeia bibref ou código em todo o workspace.

    Produz WorkspaceEdit com TextEdits para todos os arquivos afetados.
    """
    uri = params.text_document.uri
    doc = ls.workspace.get_document(uri)

    cached_result = _get_cached_for_uri(ls, uri)

    return compute_rename(doc.source, params.position, params.new_name, cached_result)


def _get_cached_for_workspace(ls: SynesisLanguageServer, params):
    """Helper: resolve workspace e retorna cached_result."""
    workspace_root = _resolve_workspace_root(ls, params)
    if not workspace_root:
        return None, "Workspace not found"
    workspace_key = _workspace_key(workspace_root)
    if not workspace_key:
        return None, "Invalid workspace"
    return ls.workspace_cache.get(workspace_key), None


def _get_cached_for_uri(ls: SynesisLanguageServer, uri: str):
    """
    Helper: resolve workspace a partir de URI do documento.

    Usa _find_workspace_root (lsp_adapter) e, se falhar, tenta folders do LSP.
    Retorna cached_result ou None.
    """
    workspace_root = find_workspace_root(uri)
    if not workspace_root and ls.workspace and hasattr(ls.workspace, "folders"):
        folders = ls.workspace.folders
        if folders:
            first_folder = next(iter(folders.values()), None)
            if first_folder:
                workspace_root = first_folder.uri

    workspace_key = _workspace_key(workspace_root)
    if not workspace_key:
        return None

    return ls.workspace_cache.get(workspace_key)



def _iter_sources_local(sources):
    """Itera sobre fontes, aceitando dict/list/tuple/set."""
    if isinstance(sources, dict):
        yield from sources.values()
        return
    if isinstance(sources, (list, tuple, set)):
        yield from sources
        return


@server.command("synesis/getReferences")
def cmd_get_references(ls: SynesisLanguageServer, params) -> dict:
    """Retorna lista de SOURCEs com contagem de items."""
    cached, error = _get_cached_for_workspace(ls, params)
    if error and not cached:
        return get_references(None)
    return get_references(cached)


@server.command("synesis/getCodes")
def cmd_get_codes(ls: SynesisLanguageServer, params) -> dict:
    """Retorna lista de códigos com frequência de uso."""
    cached, error = _get_cached_for_workspace(ls, params)
    if error and not cached:
        return get_codes(None)
    return get_codes(cached)


@server.command("synesis/getRelations")
def cmd_get_relations(ls: SynesisLanguageServer, params) -> dict:
    """Retorna lista de triples (relações entre conceitos)."""
    cached, error = _get_cached_for_workspace(ls, params)
    if error and not cached:
        return get_relations(None)
    return get_relations(cached)


@server.command("synesis/getExcerpts")
def cmd_get_excerpts(ls: SynesisLanguageServer, params) -> dict:
    """Retorna items de um bibref com seus campos de conteúdo (sem I/O de disco na extensão)."""
    cached, error = _get_cached_for_workspace(ls, params)
    if error and not cached:
        return get_excerpts(None, "")

    bibref = ""
    if isinstance(params, dict):
        bibref = params.get("bibref", "")
    elif isinstance(params, list) and len(params) > 0:
        first = params[0]
        if isinstance(first, dict):
            bibref = first.get("bibref", "")

    return get_excerpts(cached, bibref)


@server.command("synesis/getRelationGraph")
def cmd_get_relation_graph(ls: SynesisLanguageServer, params) -> dict:
    """Retorna código Mermaid.js do grafo de relações."""
    cached, error = _get_cached_for_workspace(ls, params)
    if error and not cached:
        return get_relation_graph(None)

    # Extrai bibref, item, item_line e file opcionais dos params
    bibref = None
    item = None
    item_line = None
    item_file = None
    file = None
    if isinstance(params, dict):
        bibref = params.get("bibref")
        item = params.get("item")
        item_line = params.get("itemLine")
        item_file = params.get("itemFile")
        file = params.get("file")
    elif isinstance(params, list) and len(params) > 0:
        first = params[0]
        if isinstance(first, dict):
            bibref = first.get("bibref")
            item = first.get("item")
            item_line = first.get("itemLine")
            item_file = first.get("itemFile")
            file = first.get("file")

    return get_relation_graph(
        cached, bibref=bibref, item=item,
        item_line=item_line, item_file=item_file, file=file
    )


@server.command("synesis/debug/diagnostics")
def debug_diagnostics(ls: SynesisLanguageServer, params) -> dict:
    """
    Debug command to check diagnostic system status.

    Returns dict with diagnostic system status and test results.
    """
    uri = None
    if isinstance(params, list) and len(params) > 0:
        first = params[0]
        if isinstance(first, dict):
            uri = first.get("uri")
    elif isinstance(params, dict):
        uri = params.get("uri")

    status = {
        "validation_enabled": ls.validation_enabled,
        "command_diagnostics_module": "imported",
    }

    if uri:
        # Test specific URI
        try:
            cached = _get_cached_for_uri(ls, uri)
            status["cached_available"] = cached is not None

            if cached:
                template = getattr(cached.result, "template", None)
                status["template_available"] = template is not None

                if template:
                    field_specs = getattr(template, "field_specs", {})
                    status["template_fields"] = list(field_specs.keys())

            context = discover_context(uri)
            status["context_discoverable"] = context is not None

        except Exception as e:
            status["error"] = str(e)

    return {"success": True, "status": status}


@server.command("synesis/debug/projectInfo")
def debug_project_info(ls: SynesisLanguageServer, params) -> dict:
    """
    Debug command to inspect cached project state and optional query timings.

    Params (optional):
        workspaceRoot: path or file URI
        runQueries: bool (default False)
        bibref: optional bibref for getRelationGraph filtering
    """
    workspace_root = _resolve_workspace_root(ls, params)
    if not workspace_root:
        return {"success": False, "error": "Workspace not found"}

    workspace_key = _workspace_key(workspace_root)
    if not workspace_key:
        return {"success": False, "error": "Invalid workspace"}

    cached = ls.workspace_cache.get(workspace_key)
    if not cached:
        return {
            "success": False,
            "error": "Project not loaded. Call synesis/loadProject first.",
        }

    result = getattr(cached, "result", None)
    if not result:
        return {"success": False, "error": "Invalid compilation result"}

    lp = getattr(result, "linked_project", None)
    if not lp:
        return {"success": False, "error": "LinkedProject not available"}

    stats = getattr(result, "stats", None)
    sources = getattr(lp, "sources", {}) or {}
    source_list = list(_iter_sources_local(sources))

    # Compute items count from sources (may differ from stats)
    items_from_sources = 0
    for src in source_list:
        items = getattr(src, "items", None) or []
        items_from_sources += len(items)

    code_usage = getattr(lp, "code_usage", {}) or {}
    code_usage_items = sum(len(v) for v in code_usage.values())

    ontology_index = getattr(lp, "ontology_index", {}) or {}
    all_triples = getattr(lp, "all_triples", None) or []

    template = getattr(result, "template", None)
    field_specs = getattr(template, "field_specs", {}) if template else {}
    # Pelo TIPO: qualquer campo CHAIN (antes, só o chamado `chain`).
    from synesis_lsp.explorer_requests import _is_chain_field, any_chain_has_relations

    has_chain_field = any(_is_chain_field(sp) for sp in (field_specs or {}).values())
    chain_has_relations = any_chain_has_relations(field_specs) if has_chain_field else None

    info = {
        "success": True,
        "workspaceRoot": str(getattr(cached, "workspace_root", "")),
        "stats": {
            "source_count": getattr(stats, "source_count", None),
            "item_count": getattr(stats, "item_count", None),
            "ontology_count": getattr(stats, "ontology_count", None),
            "code_count": getattr(stats, "code_count", None),
            "chain_count": getattr(stats, "chain_count", None),
            "triple_count": getattr(stats, "triple_count", None),
        },
        "linkedProject": {
            "sources": len(source_list),
            "itemsFromSources": items_from_sources,
            "codeUsage": {
                "codeCount": len(code_usage),
                "usageItems": code_usage_items,
            },
            "ontologyIndex": len(ontology_index),
            "allTriples": len(all_triples),
        },
        "template": {
            "loaded": template is not None,
            "fieldSpecCount": len(field_specs),
            "chainHasRelations": chain_has_relations,
        },
    }

    # Optional query timings
    run_queries = False
    bibref = None
    if isinstance(params, dict):
        run_queries = bool(params.get("runQueries", False))
        bibref = params.get("bibref")
    elif isinstance(params, list) and len(params) > 0 and isinstance(params[0], dict):
        run_queries = bool(params[0].get("runQueries", False))
        bibref = params[0].get("bibref")

    if run_queries:
        timings = {}

        def _timed(name, func):
            start = time.perf_counter()
            try:
                result_val = func()
                ok = bool(getattr(result_val, "get", lambda k, d=None: None)("success", True))
                size = None
                if isinstance(result_val, dict):
                    for key in ("codes", "relations", "topics", "annotations"):
                        if key in result_val and isinstance(result_val[key], list):
                            size = len(result_val[key])
                            break
                duration_ms = (time.perf_counter() - start) * 1000.0
                timings[name] = {
                    "success": ok,
                    "durationMs": round(duration_ms, 2),
                    "size": size,
                }
            except Exception as e:
                duration_ms = (time.perf_counter() - start) * 1000.0
                timings[name] = {
                    "success": False,
                    "durationMs": round(duration_ms, 2),
                    "error": str(e),
                }

        _timed("getReferences", lambda: get_references(cached))
        _timed("getCodes", lambda: get_codes(cached))
        _timed("getRelations", lambda: get_relations(cached))
        _timed("getRelationGraph", lambda: get_relation_graph(cached, bibref=bibref))
        _timed("getOntologyTopics", lambda: get_ontology_topics(cached, workspace_root=getattr(cached, "workspace_root", None)))
        _timed("getOntologyAnnotations", lambda: get_ontology_annotations(cached, workspace_root=getattr(cached, "workspace_root", None)))

        info["timings"] = timings

    return info


@server.command("synesis/getOntologyTopics")
def cmd_get_ontology_topics(ls: SynesisLanguageServer, params) -> dict:
    """Retorna hierarquia de tópicos da ontologia."""
    cached, error = _get_cached_for_workspace(ls, params)
    if error and not cached:
        return get_ontology_topics(None)

    # Extrair workspace_root dos params
    workspace_root = None
    if isinstance(params, dict):
        workspace_root_str = params.get("workspaceRoot")
        if workspace_root_str:
            workspace_root = Path(workspace_root_str)
    elif isinstance(params, list) and len(params) > 0:
        first = params[0]
        if isinstance(first, dict):
            workspace_root_str = first.get("workspaceRoot")
            if workspace_root_str:
                workspace_root = Path(workspace_root_str)

    return get_ontology_topics(cached, workspace_root=workspace_root)


@server.command("synesis/getSubtreeEvidence")
def cmd_get_subtree_evidence(ls: SynesisLanguageServer, params) -> dict:
    """ITEMs de um conceito e de todos os seus descendentes (uniao, sem repetir).

    params: {"workspaceRoot": str, "concept": str} (ou lista com esse dict).
    """
    first = params[0] if isinstance(params, list) and params else params
    first = first if isinstance(first, dict) else {}
    concept = first.get("concept") or ""
    root = first.get("workspaceRoot")
    cached, error = _get_cached_for_workspace(ls, params)
    if not cached or not concept:
        return {"success": False, "error": error or "missing concept", "items": []}
    from synesis_lsp.hierarchy import subtree_evidence

    items = subtree_evidence(cached, concept, Path(root) if root else None)
    return {"success": True, "concept": concept, "items": items}


@server.command("synesis/getOntologyAnnotations")
def cmd_get_ontology_annotations(ls: SynesisLanguageServer, params) -> dict:
    """Retorna anotações de ontologia com occurrences."""
    cached, error = _get_cached_for_workspace(ls, params)
    if error and not cached:
        return get_ontology_annotations(None)

    # Extrair workspace_root e activeFile dos params
    workspace_root = None
    active_file = None

    if isinstance(params, dict):
        workspace_root_str = params.get("workspaceRoot")
        if workspace_root_str:
            workspace_root = Path(workspace_root_str)
        active_file = params.get("activeFile")
    elif isinstance(params, list) and len(params) > 0:
        first = params[0]
        if isinstance(first, dict):
            workspace_root_str = first.get("workspaceRoot")
            if workspace_root_str:
                workspace_root = Path(workspace_root_str)
            active_file = first.get("activeFile")

    return get_ontology_annotations(
        cached,
        workspace_root=workspace_root,
        active_file=active_file
    )


@server.command("synesis/getAbstract")
def cmd_get_abstract(ls: SynesisLanguageServer, params) -> dict:
    """Retorna campo ABSTRACT de arquivo .syn."""
    # Extrair file path dos params
    file_path = None
    workspace_root = None

    if isinstance(params, dict):
        file_path = params.get("file")
        workspace_root_str = params.get("workspaceRoot")
        if workspace_root_str:
            workspace_root = Path(workspace_root_str)
    elif isinstance(params, list) and len(params) > 0:
        first = params[0]
        if isinstance(first, dict):
            file_path = first.get("file")
            workspace_root_str = first.get("workspaceRoot")
            if workspace_root_str:
                workspace_root = Path(workspace_root_str)

    if not file_path:
        return {"success": False, "error": "Parameter 'file' not provided"}

    # Tentar obter cached_result (opcional)
    cached = None
    if workspace_root:
        ws_key = _workspace_key(workspace_root)
        cached = ls.workspace_cache.get(ws_key) if ws_key else None

    return get_abstract(file_path, cached_result=cached, workspace_root=workspace_root)


@server.command("synesis/getBlocks")
def cmd_get_blocks(ls: SynesisLanguageServer, params) -> dict:
    """Retorna blocos SOURCE/ITEM de um .syn com bibref e range estruturados."""
    file_path = None
    workspace_root = None

    if isinstance(params, dict):
        file_path = params.get("file")
        workspace_root_str = params.get("workspaceRoot")
        if workspace_root_str:
            workspace_root = Path(workspace_root_str)
    elif isinstance(params, list) and len(params) > 0:
        first = params[0]
        if isinstance(first, dict):
            file_path = first.get("file")
            workspace_root_str = first.get("workspaceRoot")
            if workspace_root_str:
                workspace_root = Path(workspace_root_str)

    if not file_path:
        return {"success": False, "error": "Parameter 'file' not provided"}

    return get_blocks(file_path, workspace_root=workspace_root)


@server.command("synesis/getTemplate")
def cmd_get_template(ls: SynesisLanguageServer, params) -> dict:
    """Retorna field-specs e requirements do template compilado."""
    workspace_root = _resolve_workspace_root(ls, params)
    if not workspace_root:
        return {"success": False, "error": "Workspace not found"}

    workspace_key = _workspace_key(workspace_root)
    if not workspace_key:
        return {"success": False, "error": "Invalid workspace"}

    cached = ls.workspace_cache.get(workspace_key)
    if not cached:
        return {
            "success": False,
            "error": "Project not loaded. Call synesis/loadProject first.",
        }

    template = getattr(getattr(cached, "result", None), "template", None)
    if template is None:
        return {"success": False, "error": "Template not available in the compiled project"}

    try:
        return {"success": True, "template": serialize_template(template)}
    except Exception as exc:
        logger.exception("Error serializing template: %s", exc)
        return {"success": False, "error": f"Internal error: {exc}"}


@server.command("synesis/validateWorkspace")
async def cmd_validate_workspace(ls: SynesisLanguageServer, params) -> dict:
    """
    Valida todos os arquivos Synesis no workspace usando o compilador completo.

    Executa SynesisCompiler.compile() em background thread via run_in_executor
    para não bloquear o event loop do LSP. Detecta erros cross-file (linkagem,
    ontologia, duplicatas) que a validação per-file não encontra.

    Returns dict com resultados de validação por arquivo.
    """
    try:
        workspace_root = _resolve_workspace_root(ls, params)
        if not workspace_root:
            return {"success": False, "error": "Workspace not found"}

        workspace_path = _normalize_workspace_path(workspace_root)
        if not workspace_path:
            return {"success": False, "error": "Invalid workspace"}

        # Tentar usar resultado em cache primeiro
        ws_key = _workspace_key(workspace_path)
        cached = ls.workspace_cache.get(ws_key) if ws_key else None
        if cached and cached.check_codes == ls.check_codes:
            result = cached.result
        else:
            # Localizar .synp
            if workspace_path.suffix.lower() == ".synp":
                synp_files = [workspace_path]
            else:
                search_dir = workspace_path if workspace_path.is_dir() else workspace_path.parent
                synp_files = sorted(search_dir.glob("**/*.synp"))

            if not synp_files:
                return {"success": False, "error": "No .synp file found"}

            # Compilar em background thread (não bloqueia event loop)
            from synesis.compiler import SynesisCompiler

            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None, lambda: SynesisCompiler(synp_files[0], check_codes=ls.check_codes).compile()
            )

        # Publicar diagnósticos para todos os arquivos
        ws_root = workspace_path if workspace_path.is_dir() else workspace_path.parent
        _publish_compilation_diagnostics(ls, result.validation_result, ws_root)

        # Contar totais
        from synesis_lsp.converters import group_diagnostics_by_file

        file_diagnostics = group_diagnostics_by_file(result.validation_result, ws_root)
        total_files = len(file_diagnostics)
        files_with_errors = sum(1 for diags in file_diagnostics.values() if diags)
        total_diagnostics = sum(len(diags) for diags in file_diagnostics.values())

        return {
            "success": True,
            "totalFiles": total_files,
            "filesWithErrors": files_with_errors,
            "totalDiagnostics": total_diagnostics,
        }

    except ImportError:
        return {"success": False, "error": "synesis compiler not found"}
    except Exception as e:
        logger.error(f"validateWorkspace failed: {e}", exc_info=True)
        return {"success": False, "error": str(e)}


def validate_document(ls: SynesisLanguageServer, uri: str) -> None:
    """
    Valida um documento Synesis e publica diagnósticos.

    Args:
        ls: Instância do servidor
        uri: URI do documento a validar

    Fluxo:
        1. Verifica se validação está habilitada (synesis.validation.enabled)
        2. Obtém conteúdo do documento
        3. Valida usando validate_single_file (que tem cache interno com mtime)
        4. Converte ValidationResult → List[Diagnostic]
        5. Publica diagnósticos via ls.publish_diagnostics()
        6. Registra documento no workspace para futura revalidação

    Nota sobre Cache:
        - O cache de contexto é gerenciado internamente pelo lsp_adapter
        - O cache valida automaticamente mtimes dos arquivos .synp/.synt/.bib
        - O servidor apenas rastreia quais documentos estão abertos por workspace
        - Quando .synp/.synt/.bib mudam, o servidor invalida o cache do lsp_adapter
          e revalida todos os documentos abertos

    Tratamento de Erros:
        - Captura todas as exceções para evitar crash do servidor
        - Loga erros mas mantém servidor responsivo
        - Em caso de erro fatal, publica diagnostic genérico
    """
    # Verifica se validação está habilitada
    if not ls.validation_enabled:
        logger.debug(f"Validation disabled, skipping: {uri}")
        # Limpa diagnósticos existentes quando validação está desabilitada
        ls.publish_diagnostics(uri, [])
        return

    try:
        # Obtém documento do workspace
        doc = ls.workspace.get_document(uri)
        source = doc.source

        # DIRTY FLAG CHECK (Fase 2 — padrão Pyright WriteableData)
        content_hash = hash(source)
        workspace_root = find_workspace_root(uri)
        workspace_key = _workspace_key(workspace_root) if workspace_root else ""
        ctx_version = ls._context_versions.get(workspace_key, 0)

        state = ls._file_states.setdefault(uri, FileState())
        state.content_hash = content_hash

        if (
            state.validated_content_hash == content_hash
            and state.context_version == ctx_version
            and state.last_diagnostics is not None
        ):
            logger.debug(f"Cache hit — republishing diagnostics for {uri}")
            ls.publish_diagnostics(uri, state.last_diagnostics)
            return

        # VALIDAR COM DESCOBERTA AUTOMÁTICA DE CONTEXTO
        # O lsp_adapter gerencia cache internamente com validação por mtime
        result = validate_single_file(source, uri, context=None, check_codes=ls.check_codes)

        # CONVERTER PARA DIAGNÓSTICOS LSP
        diagnostics = build_diagnostics(result)

        # MESCLAR ERROS CROSS-FILE
        # validate_single_file olha um arquivo isolado: erros que dependem da
        # relação entre blocos (ITEM sem SOURCE, conceito de ontologia
        # duplicado) só existem no linker, que roda na compilação do projeto.
        # Publicar apenas o per-file apagava esses diagnósticos da tela.
        diagnostics = _merge_project_diagnostics(ls, uri, diagnostics)

        # PUBLICAR DIAGNÓSTICOS
        try:
            logger.debug(f"Publishing {len(diagnostics)} diagnostics for {uri}")
            ls.publish_diagnostics(uri, diagnostics)
            logger.info(f"Published diagnostics for {uri}")
        except Exception as e:
            logger.error(f"Failed to publish diagnostics for {uri}: {e}", exc_info=True)

        # ATUALIZAR FILESTATE (Fase 2 — marcar como validado)
        state.validated_content_hash = content_hash
        state.context_version = ctx_version
        state.last_diagnostics = diagnostics

        # REGISTRAR DOCUMENTO NO WORKSPACE (para revalidação futura)
        if workspace_root and workspace_key:
            if workspace_key not in ls.workspace_documents:
                ls.workspace_documents[workspace_key] = set()
            ls.workspace_documents[workspace_key].add(uri)

        logger.info(
            f"Validation complete: {uri} - "
            f"{len(result.errors)} errors, "
            f"{len(result.warnings)} warnings"
        )

    except Exception as e:
        # Log do erro mas não crash
        logger.error(f"Error validating {uri}: {e}", exc_info=True)

        # Enriquece mensagem com error_handler se possível
        enriched_msg = enrich_error_message(e, source=source, filename=uri)

        # Publica diagnostic de erro interno
        from lsprotocol.types import Diagnostic, DiagnosticSeverity, Position, Range

        error_diagnostic = Diagnostic(
            range=Range(
                start=Position(line=0, character=0),
                end=Position(line=0, character=1),
            ),
            severity=DiagnosticSeverity.Error,
            source="synesis-lsp",
            message=enriched_msg,
        )
        ls.publish_diagnostics(uri, [error_diagnostic])


@server.feature(TEXT_DOCUMENT_DID_OPEN)
def did_open(ls: SynesisLanguageServer, params: DidOpenTextDocumentParams) -> None:
    """
    Handler para abertura de documento.

    Valida imediatamente quando usuário abre arquivo Synesis.
    """
    uri = params.text_document.uri
    logger.info(f"Documento aberto: {uri}")
    ls._last_focused_uri = uri  # Fase 5: rastrear foco
    validate_document(ls, uri)


async def _validate_document_async(ls: SynesisLanguageServer, uri: str) -> None:
    """
    Versão async de validate_document com checkpoints de cancelamento.

    Implementa o padrão Pyright cancellationUtils: verifica cancelamento entre
    etapas do pipeline. validate_single_file() é síncrono (compilador externo),
    mas o cancelamento ocorre ANTES (evita compilação obsoleta) e DEPOIS
    (evita publicar diagnósticos de conteúdo já substituído).

    Fase 6 — padrão Pyright service.ts _backgroundAnalysisCancellationSource.
    """
    try:
        # Checkpoint 1: antes de compilar — yield para processar eventos pendentes
        await asyncio.sleep(0)
        validate_document(ls, uri)
    except asyncio.CancelledError:
        logger.debug(f"Validation cancelled for {uri}")
        raise
    except Exception as e:
        logger.error(f"Error in async validation of {uri}: {e}", exc_info=True)
    finally:
        # Remover do dict de tasks ao concluir (cancelado ou não)
        ls._validation_tasks.pop(uri, None)


def _schedule_validation(ls: SynesisLanguageServer, uri: str) -> None:
    """
    Agenda validação async com cancelamento da task anterior para o mesmo URI.

    Padrão Pyright scheduleReanalysis: cancela análise em andamento antes de
    iniciar nova. Combinado com o debounce da Fase 1, garante que apenas a
    validação do conteúdo mais recente é executada até o fim.
    """
    old_task = ls._validation_tasks.pop(uri, None)
    if old_task and not old_task.done():
        old_task.cancel()

    task = asyncio.ensure_future(_validate_document_async(ls, uri))
    ls._validation_tasks[uri] = task


def _run_deferred_validation(ls: SynesisLanguageServer, uri: str) -> None:
    """Callback do timer de debounce: remove o handle e agenda validação com cancelamento."""
    ls._pending_validations.pop(uri, None)
    _schedule_validation(ls, uri)


@server.feature(TEXT_DOCUMENT_DID_CHANGE)
def did_change(ls: SynesisLanguageServer, params: DidChangeTextDocumentParams) -> None:
    """
    Handler para mudanças no documento com debounce de 300ms.

    Implementa o padrão Pyright scheduleReanalysis: cancela o timer pendente
    para este URI e agenda nova validação após 300ms de inatividade. Quando o
    usuário digita 10 caracteres rapidamente, apenas 1 validação é disparada
    (após a última tecla), eliminando ~80% do CPU desperdiçado.

    did_open e did_save mantêm validação imediata (ação explícita do usuário).
    """
    uri = params.text_document.uri
    logger.debug(f"Documento modificado: {uri}")
    ls._last_focused_uri = uri  # Fase 5: rastrear foco

    # Cancelar timer pendente para este URI (padrão Pyright scheduleReanalysis)
    pending = ls._pending_validations.pop(uri, None)
    if pending is not None:
        pending.cancel()

    # Agendar nova validação após debounce
    loop = ls.loop
    handle = loop.call_later(
        ls._validation_debounce_s,
        _run_deferred_validation,
        ls,
        uri,
    )
    ls._pending_validations[uri] = handle


@server.feature(TEXT_DOCUMENT_DID_CLOSE)
def did_close(ls: SynesisLanguageServer, params: DidCloseTextDocumentParams) -> None:
    """
    Handler para fechamento de documento.

    Limpa diagnósticos e remove documento do rastreamento.
    """
    uri = params.text_document.uri
    logger.info(f"Documento fechado: {uri}")

    # Cancelar timer de debounce pendente (Fase 1) e task em andamento (Fase 6)
    pending = ls._pending_validations.pop(uri, None)
    if pending is not None:
        pending.cancel()
    task = ls._validation_tasks.pop(uri, None)
    if task and not task.done():
        task.cancel()

    # Limpar FileState para evitar memory leak (Fase 2)
    ls._file_states.pop(uri, None)

    # Limpa diagnósticos
    ls.publish_diagnostics(uri, [])

    # Remove do rastreamento de workspace
    workspace_root = find_workspace_root(uri)
    if workspace_root:
        workspace_key = _workspace_key(workspace_root)
        if workspace_key and workspace_key in ls.workspace_documents:
            ls.workspace_documents[workspace_key].discard(uri)


@server.feature(WORKSPACE_DID_CHANGE_CONFIGURATION)
def did_change_configuration(
    ls: SynesisLanguageServer, params: DidChangeConfigurationParams
) -> None:
    """
    Handler para mudanças na configuração do workspace.

    Atualiza configurações do servidor (como synesis.validation.enabled)
    e revalida documentos abertos se necessário.

    Nota: A configuração vem diretamente no params.settings quando o cliente
    sincroniza via configurationSection: 'synesis' no LanguageClientOptions.
    """
    try:
        # A configuração vem em params.settings quando sincronizada
        settings = params.settings

        # Lê validation.enabled (padrão: True)
        old_validation_enabled = ls.validation_enabled

        # settings pode ser um dict com seção 'synesis' ou já ser a seção
        if isinstance(settings, dict):
            # Pode vir como {'synesis': {...}} ou diretamente {...}
            synesis_config = settings.get("synesis", settings)

            if isinstance(synesis_config, dict):
                validation_config = synesis_config.get("validation", {})
                if isinstance(validation_config, dict):
                    ls.validation_enabled = validation_config.get("enabled", True)
                else:
                    ls.validation_enabled = True
            else:
                ls.validation_enabled = True
        else:
            ls.validation_enabled = True

        logger.info(f"Configuration updated: validation.enabled = {ls.validation_enabled}")

        # synesisExplorer.diagnostics.checkCodes (a extensão sincroniza só essa seção)
        check_codes = _setting(settings, "synesisExplorer", "diagnostics", "checkCodes")
        if isinstance(check_codes, bool) and check_codes != ls.check_codes:
            ls.check_codes = check_codes
            logger.info(f"Configuration updated: diagnostics.checkCodes = {check_codes}")
            asyncio.ensure_future(_recompile_after_check_codes_change(ls))

        # Se validação foi reativada, revalida todos os documentos
        if not old_validation_enabled and ls.validation_enabled:
            logger.info("Validation re-enabled, revalidating open documents")
            for workspace_key, doc_uris in ls.workspace_documents.items():
                for doc_uri in list(doc_uris):
                    try:
                        validate_document(ls, doc_uri)
                    except Exception as e:
                        logger.error(f"Error revalidating {doc_uri}: {e}", exc_info=True)

        # Se validação foi desativada, limpa diagnósticos
        elif old_validation_enabled and not ls.validation_enabled:
            logger.info("Validation disabled, clearing diagnostics")
            for workspace_key, doc_uris in ls.workspace_documents.items():
                for doc_uri in list(doc_uris):
                    ls.publish_diagnostics(doc_uri, [])

    except Exception as e:
        logger.error(f"Error processing configuration change: {e}", exc_info=True)


def _setting(settings, *path: str):
    """Valor aninhado de didChangeConfiguration (`settings[a][b][c]`), ou None."""
    node = settings
    for key in path:
        if not isinstance(node, dict):
            return None
        node = node.get(key)
    return node


async def _recompile_after_check_codes_change(ls: SynesisLanguageServer) -> None:
    """Recompila os projetos em cache com o novo checkCodes e republica tudo.

    O resultado em cache foi compilado com a opção anterior: lista E004 que
    deveria sumir, ou só o resumo E090 quando a lista foi pedida.
    """
    from synesis.compiler import SynesisCompiler

    loop = asyncio.get_event_loop()
    for ws_key, cached in ls.workspace_cache.items():
        if cached.synp_path is None:
            ls.workspace_cache.invalidate(ws_key)
            continue
        compiler = SynesisCompiler(cached.synp_path, check_codes=ls.check_codes)
        check_codes = compiler.check_codes
        try:
            result = await loop.run_in_executor(None, compiler.compile)
        except Exception as e:
            logger.error(f"Recompilation after checkCodes failed: {e}", exc_info=True)
            ls.workspace_cache.invalidate(ws_key)
            continue
        ls.workspace_cache.put(
            ws_key, result, cached.workspace_root, fingerprint=cached.fingerprint,
            check_codes=check_codes, synp_path=cached.synp_path,
        )
        root = cached.workspace_root if cached.workspace_root.is_dir() else cached.workspace_root.parent
        _publish_compilation_diagnostics(ls, result.validation_result, root)
        ls._context_versions[ws_key] = ls._context_versions.get(ws_key, 0) + 1
        if ws_key in ls.workspace_documents:
            await _revalidate_workspace_deferred(ls, ws_key, ls._last_focused_uri)


#: Erros que só o linker detecta — dependem da relação entre blocos do projeto,
#: e portanto nunca aparecem em `validate_single_file` (que vê um arquivo por
#: vez). Allowlist deliberadamente estreita: mesclar tudo do projeto traria
#: diagnósticos obsoletos, já que o projeto compilado é mais antigo que o buffer
#: sendo editado. Aqui, o pior caso é um erro cross-file persistir até o save.
_CROSS_FILE_CODES = frozenset({
    "SYNESIS_E002",  # OrphanItem — ITEM sem SOURCE correspondente
    "SYNESIS_E003",  # SourceWithoutItems — SOURCE sem nenhum ITEM (warning)
    "SYNESIS_E068",  # DuplicateOntologyConcept — conceito declarado 2x
    "SYNESIS_E005",  # OntologyWithoutTemplateFields
    "SYNESIS_E090",  # UndefinedCodesSummary — resumo no .synp (checkCodes desligado)
})

#: DuplicateItemLabel — mesmo rótulo (`ITEM @ref AS rotulo`) em dois ITEMs da fonte.
#: Fora de `_CROSS_FILE_CODES` porque tem duas origens: repetido no mesmo arquivo, o
#: per-file já o aponta no buffer, e o do projeto, mais antigo, ficaria na tela depois
#: de corrigido. Só o repetido entre arquivos depende da compilação do projeto.
_DUPLICATE_ITEM_LABEL = "SYNESIS_E180"


def _is_cross_file(error) -> bool:
    """True se só a compilação do projeto detecta este erro do compilador."""
    code = getattr(error, "CODE", None)
    if code == _DUPLICATE_ITEM_LABEL:
        return bool(error.first_location.file != error.location.file)
    return code in _CROSS_FILE_CODES


def _diagnostic_key(diagnostic) -> tuple:
    """Identidade de um diagnóstico, para deduplicação.

    Linha + coluna + mensagem: um mesmo erro detectado pelos dois caminhos
    (per-file e projeto) tem os três iguais. Sem isso, `UnregisteredSource`
    apareceria duplicado na tela — medido.
    """
    start = diagnostic.range.start
    return (start.line, start.character, diagnostic.message)


def _merge_project_diagnostics(
    ls: SynesisLanguageServer, uri: str, diagnostics: list
) -> list:
    """
    Acrescenta aos diagnósticos per-file os erros cross-file deste arquivo.

    Só os erros aceitos por `_is_cross_file` são mesclados, e a severidade de
    origem é preservada — `SourceWithoutItems` é warning no compilador, e
    promovê-lo a erro seria mais severo do que o próprio compilador considera.

    Falha em silêncio: um problema aqui não pode impedir a publicação dos
    diagnósticos per-file, que são o caminho principal.

    Limitação conhecida: o projeto compilado é mais antigo que o buffer em
    edição. Corrigir um erro cross-file sem salvar mantém o diagnóstico na tela
    até o `did_save` disparar a recompilação (`_revalidate_workspace_deferred`).
    É o preço de exibi-los; a allowlist estreita mantém a janela pequena.
    """
    try:
        cached = _get_cached_for_uri(ls, uri)
        validation_result = getattr(getattr(cached, "result", None), "validation_result", None)
        if validation_result is None:
            return diagnostics

        from synesis.ast.results import ValidationResult

        from synesis_lsp.converters import group_diagnostics_by_file

        cross_file = ValidationResult()
        for errors in (validation_result.errors, validation_result.warnings, validation_result.info):
            for error in filter(_is_cross_file, errors):
                cross_file.add(error)

        workspace_root = getattr(cached, "workspace_root", None)
        by_file = group_diagnostics_by_file(cross_file, workspace_root)

        project_diagnostics = by_file.get(uri)
        if not project_diagnostics:
            return diagnostics

        seen = {_diagnostic_key(d) for d in diagnostics}
        merged = list(diagnostics)
        for diagnostic in project_diagnostics:
            key = _diagnostic_key(diagnostic)
            if key in seen:
                continue
            seen.add(key)
            merged.append(diagnostic)

        if len(merged) != len(diagnostics):
            logger.debug(
                "Merged %d cross-file diagnostics into %s",
                len(merged) - len(diagnostics),
                uri,
            )
        return merged

    except Exception as e:
        logger.warning("Failed to merge project diagnostics for %s: %s", uri, e)
        return diagnostics


def _publish_compilation_diagnostics(
    ls: SynesisLanguageServer, validation_result, workspace_root: Optional[Path] = None
) -> None:
    """
    Publica diagnósticos de compilação completa para todos os arquivos do projeto.

    Agrupa ValidationErrors do CompilationResult por arquivo e publica via
    publish_diagnostics. Isso torna visíveis erros cross-file (linkagem,
    ontologia, duplicatas) que a validação per-file não detecta.

    Diagnósticos publicados aqui são sobrescritos quando o usuário abre o
    arquivo (did_open → validate_document publica diagnósticos frescos).
    """
    try:
        from synesis_lsp.converters import group_diagnostics_by_file

        file_diagnostics = group_diagnostics_by_file(validation_result, workspace_root)
        published = 0
        for uri, diagnostics in file_diagnostics.items():
            ls.publish_diagnostics(uri, diagnostics)
            published += 1

        # Arquivo que tinha diagnóstico na compilação anterior e agora não tem:
        # sem publicar a lista vazia, o aviso antigo ficava na tela (ex.: os E004
        # todos depois de desligar checkCodes). Documento aberto fica de fora —
        # validate_document republica o dele na revalidação que se segue.
        root_key = str(workspace_root) if workspace_root else ""
        previous = ls._project_diagnostic_uris.get(root_key, set())
        current = set(file_diagnostics)
        open_uris = set().union(*ls.workspace_documents.values()) if ls.workspace_documents else set()
        for uri in previous - current - open_uris:
            ls.publish_diagnostics(uri, [])
        ls._project_diagnostic_uris[root_key] = current

        total_diags = sum(len(d) for d in file_diagnostics.values())
        logger.info(
            "Compilation diagnostics published: %d diagnostics in %d files",
            total_diags,
            published,
        )
    except Exception as e:
        logger.error(f"Error publishing compilation diagnostics: {e}", exc_info=True)


async def _revalidate_workspace_deferred(
    ls: SynesisLanguageServer, workspace_key: str, focused_uri: Optional[str]
) -> None:
    """
    Revalida documentos do workspace priorizando o documento focado.

    Implementa o padrão Pyright program.ts analyze(): valida o arquivo ativo
    imediatamente (síncrono no início da coroutine), depois cede controle ao
    event loop entre cada documento restante para manter o servidor responsivo.

    Fase 5 — padrão Pyright: priorizar openFiles com budget curto.
    """
    docs = list(ls.workspace_documents.get(workspace_key, set()))

    # 1. Documento focado primeiro — feedback imediato para o usuário
    if focused_uri and focused_uri in docs:
        try:
            validate_document(ls, focused_uri)
        except Exception as e:
            logger.error(f"Error revalidating (focused) {focused_uri}: {e}", exc_info=True)
        docs.remove(focused_uri)

    # 2. Demais documentos com yield entre cada um — servidor permanece responsivo
    for doc_uri in docs:
        await asyncio.sleep(0)  # cede ao event loop para processar LSP requests
        try:
            validate_document(ls, doc_uri)
        except Exception as e:
            logger.error(f"Error revalidating {doc_uri}: {e}", exc_info=True)


@server.feature(TEXT_DOCUMENT_DID_SAVE)
def did_save(ls: SynesisLanguageServer, params: DidSaveTextDocumentParams) -> None:
    """
    Handler para salvamento de documento.

    Comportamento especial para arquivos .synp e .synt:
        - Invalida cache do workspace
        - Revalida todos os documentos abertos no workspace

    Para outros arquivos (.syn, .syno, .bib):
        - Apenas revalida o arquivo salvo (já feito pelo didChange)
    """
    uri = params.text_document.uri
    logger.info(f"Documento salvo: {uri}")

    # Detecta tipo de arquivo
    file_path = Path(uri.replace("file://", ""))
    file_extension = file_path.suffix

    # Arquivos que afetam contexto do workspace (.synp, .synt)
    if file_extension in [".synp", ".synt"]:
        logger.info(f"Context file modified: {uri}")

        # 1. ENCONTRAR WORKSPACE ROOT
        workspace_root = find_workspace_root(uri)
        if not workspace_root:
            logger.warning(f"Workspace root not found for {uri}")
            return

        workspace_key = _workspace_key(workspace_root)
        if not workspace_key:
            logger.warning(f"Invalid workspace for {uri}")
            return

        # 2. INVALIDAR CACHES
        invalidate_cache(workspace_root)
        ls.workspace_cache.invalidate(workspace_key)
        logger.info(f"Caches invalidated for: {workspace_key}")

        # Bump context_version → força revalidação de todos os docs do workspace (Fase 2)
        ls._context_versions[workspace_key] = ls._context_versions.get(workspace_key, 0) + 1

        # 3. REVALIDAR — focado imediatamente, demais com yield (Fase 5)
        if workspace_key in ls.workspace_documents:
            n = len(ls.workspace_documents[workspace_key])
            logger.info(f"Scheduling deferred revalidation of {n} documents in the workspace")
            asyncio.ensure_future(
                _revalidate_workspace_deferred(ls, workspace_key, ls._last_focused_uri)
            )

    # Arquivos .bib também afetam validação (bibrefs)
    elif file_extension == ".bib":
        logger.info(f"Bibliografia modificada: {uri}")

        workspace_root = find_workspace_root(uri)
        if workspace_root:
            workspace_key = _workspace_key(workspace_root)
            if not workspace_key:
                logger.warning(f"Invalid workspace for {uri}")
                return

            # Invalidar caches
            invalidate_cache(workspace_root)
            ls.workspace_cache.invalidate(workspace_key)
            logger.info(f"Caches invalidated for: {workspace_key}")

            # Bump context_version (Fase 2)
            ls._context_versions[workspace_key] = ls._context_versions.get(workspace_key, 0) + 1

            # Revalidar documentos — focado imediatamente, demais com yield (Fase 5)
            if workspace_key in ls.workspace_documents:
                n = len(ls.workspace_documents[workspace_key])
                logger.info(f"Scheduling deferred revalidation of {n} documents (.bib)")
                asyncio.ensure_future(
                    _revalidate_workspace_deferred(ls, workspace_key, ls._last_focused_uri)
                )

    # Arquivos .syn e .syno afetam o projeto compilado (workspace_cache)
    elif file_extension in [".syn", ".syno"]:
        workspace_root = find_workspace_root(uri)
        if workspace_root:
            workspace_key = _workspace_key(workspace_root)
            if workspace_key:
                ls.workspace_cache.invalidate(workspace_key)


@server.feature(WORKSPACE_DID_CHANGE_WATCHED_FILES)
def did_change_watched_files(
    ls: SynesisLanguageServer, params: DidChangeWatchedFilesParams
) -> None:
    """
    Handler para mudanças em arquivos monitorados (.synp, .synt, .bib).

    Este handler é acionado quando arquivos monitorados são:
        - Criados (FileChangeType.Created)
        - Modificados (FileChangeType.Changed)
        - Deletados (FileChangeType.Deleted)

    Comportamento:
        - Invalida cache do workspace afetado
        - Revalida documentos abertos no workspace
    """
    for change in params.changes:
        uri = change.uri
        change_type = change.type

        logger.info(
            f"Watched file changed: {uri} (type: {change_type.name})"
        )

        # Detecta extensão do arquivo
        file_path = Path(uri.replace("file://", ""))
        file_extension = file_path.suffix

        # Apenas processar arquivos Synesis
        if file_extension not in [".synp", ".synt", ".bib", ".syn", ".syno"]:
            continue

        # Encontrar workspace root
        workspace_root = find_workspace_root(uri)
        if not workspace_root:
            continue

        workspace_key = _workspace_key(workspace_root)
        if not workspace_key:
            continue

        # Invalidar caches
        invalidate_cache(workspace_root)
        ls.workspace_cache.invalidate(workspace_key)
        logger.info(f"Caches invalidated for workspace: {workspace_key}")

        # Bump context_version (Fase 2)
        ls._context_versions[workspace_key] = ls._context_versions.get(workspace_key, 0) + 1

        # Revalidar documentos — focado imediatamente, demais com yield (Fase 5)
        if workspace_key in ls.workspace_documents:
            n = len(ls.workspace_documents[workspace_key])
            logger.info(
                f"Scheduling deferred revalidation of {n} documents "
                f"due to a change in {file_path.name}"
            )
            asyncio.ensure_future(
                _revalidate_workspace_deferred(ls, workspace_key, ls._last_focused_uri)
            )


def main() -> None:
    """Entry point — starts the LSP server in STDIO mode."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Synesis Language Server (STDIO mode)",
        add_help=False,
    )
    parser.add_argument(
        "--log-level",
        metavar="LEVEL",
        default=None,
        help="Log level: DEBUG, INFO, WARNING, ERROR (default: INFO). "
             "Overridden by SYNESIS_LSP_LOG_LEVEL env var if this flag is absent.",
    )
    args, _ = parser.parse_known_args()

    level = _resolve_log_level(args.log_level)
    logging.getLogger().setLevel(level)
    logger.setLevel(level)

    global _startup_logged
    if not _startup_logged:
        _startup_logged = True
        _splash()
    logger.info("IO server started. Waiting for client requests...")
    server.start_io()


if __name__ == "__main__":
    main()
