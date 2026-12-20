"""Symbol-level chunking of Python sources with tree-sitter-python."""

from __future__ import annotations

import re

from .chunker import (
    LARGE_CHUNK_CHARS,
    PART_CHARS,
    Chunk,
    FileResult,
    _embed_text,
    _line_windows,
    _node_text,
)

PARSER = None

IMPORT_TYPES = {"import_statement", "import_from_statement", "future_import_statement"}
_SKIP_SMALL = {"comment"}
CONSTANTS = {"True", "False", "None"}
_CLASS_NAME_RE = re.compile(r"^[A-Z][A-Za-z0-9_]*$")


def _parser():
    global PARSER
    if PARSER is None:
        import tree_sitter_python as tsp
        from tree_sitter import Language, Parser

        lang = Language(tsp.language())
        try:
            PARSER = Parser(lang)
        except TypeError:
            PARSER = Parser()
            PARSER.language = lang
    return PARSER


def _string_content(node) -> str:
    text = _node_text(node)
    if text.startswith(('"""', "'''")):
        return text[3:-3].strip()
    if text.startswith(('"', "'")):
        return text[1:-1].strip()
    return text


# implements: REQ-CHUNKING-9
def _docstring_of(block) -> str:
    for child in block.named_children:
        if child.type == "comment":
            continue
        if child.type == "expression_statement":
            inner = child.named_children[0] if child.named_children else None
            if inner is not None and inner.type == "string":
                return _string_content(inner)
        return ""
    return ""


def _file_symbol(path: str) -> str:
    return path[: -len(".py")].replace("/", "::") if path.lower().endswith(".py") else path.replace("/", "::")


# implements: REQ-CHUNKING-8, D-PHUSE-26
def chunk_python_source(path: str, source: bytes) -> FileResult:
    """Parse one Python source file into symbol chunks plus relationship edges."""
    fc = _PyFileChunker(path, source)
    try:
        tree = _parser().parse(source)
    except Exception as exc:  # noqa: BLE001 - parser init failures degrade to line windows
        return FileResult(path=path, chunks=_line_windows(path, source), edges=[], error=str(exc))
    if tree.root_node.has_error:
        fc.fallback_windows = _line_windows(path, source)
    fc._walk_module(tree.root_node)
    return fc.finish()


class _PyFileChunker:
    def __init__(self, path: str, source: bytes):
        self.path = path
        self.src = source
        self.file_symbol = _file_symbol(path)
        self.chunks: list[Chunk] = []
        self.edges: list[tuple[str, str, str]] = []
        self.small: list[tuple[int, int, Chunk]] = []
        self.fallback_windows: list[Chunk] | None = None

    # implements: REQ-CHUNKING-10
    def _walk_module(self, root):
        for child in root.named_children:
            t = child.type
            if t == "decorated_definition":
                self._handle_decorated(child, [self.file_symbol])
            elif t in ("function_definition", "class_definition"):
                self._handle_definition(child, [self.file_symbol], ())
            elif t in _SKIP_SMALL:
                continue
            else:
                self._append_small(Chunk(
                    path=self.path, line_start=child.start_point[0] + 1,
                    line_end=child.end_point[0] + 1, kind="preamble", symbol="",
                    context=[], signature="", doc_comment="", text=_node_text(child),
                ))

    # implements: REQ-CHUNKING-11
    def _handle_decorated(self, node, ctx: list[str]):
        decorators = [c for c in node.named_children if c.type == "decorator"]
        for child in node.named_children:
            if child.type in ("function_definition", "class_definition"):
                self._handle_definition(child, ctx, decorators)

    def _handle_definition(self, node, ctx: list[str], decorators):
        if node.type == "class_definition":
            self._handle_class(node, ctx, decorators)
        else:
            self._handle_function(node, ctx, decorators)

    def _handle_class(self, node, ctx: list[str], decorators):
        name_node = node.child_by_field_name("name")
        if name_node is None:
            return
        name = _node_text(name_node)
        qual = ctx + [name]
        symbol = "::".join(qual)
        body = node.child_by_field_name("body")
        header = _node_text(node).splitlines()[0]
        doc = ""
        if body is not None:
            doc = _docstring_of(body)
        dec_text = "\n".join(_node_text(d) for d in decorators)
        sig = f"{dec_text}\n{header}" if dec_text else header
        line_start = node.start_point[0] + 1
        line_end = body.start_point[0] + 1 if body is not None else node.end_point[0] + 1
        text = self.src[node.start_byte : (body.start_byte if body is not None else node.end_byte)]
        text = text.decode("utf-8", errors="replace").rstrip() + "\n"
        self._append_chunk(Chunk(
            path=self.path, line_start=line_start, line_end=line_end, kind="class",
            symbol=symbol, context=list(ctx), signature=sig, doc_comment=doc, text=text,
        ))
        for base in self._superclass_names(node):
            self.edges.append((symbol, base, "inherits"))
        if body is not None:
            for member in body.named_children:
                mt = member.type
                if mt == "decorated_definition":
                    self._handle_decorated(member, qual)
                elif mt in ("function_definition", "class_definition"):
                    self._handle_definition(member, qual, ())
                elif mt in _SKIP_SMALL:
                    continue
                else:
                    self._append_small(Chunk(
                        path=self.path, line_start=member.start_point[0] + 1,
                        line_end=member.end_point[0] + 1, kind="preamble", symbol="",
                        context=[], signature="", doc_comment="", text=_node_text(member),
                    ))

    def _handle_function(self, node, ctx: list[str], decorators):
        name_node = node.child_by_field_name("name")
        if name_node is None:
            return
        qual = ctx + [_node_text(name_node)]
        symbol = "::".join(qual)
        body = node.child_by_field_name("body")
        header = _node_text(node).splitlines()[0]
        dec_text = "\n".join(_node_text(d) for d in decorators)
        sig = f"{dec_text}\n{header}" if dec_text else header
        doc = _docstring_of(body) if body is not None else ""
        text = _node_text(node)
        line_start = node.start_point[0] + 1
        line_end = node.end_point[0] + 1
        if body is not None and len(text) > LARGE_CHUNK_CHARS:
            self._emit_function_parts(node, body, symbol, qual, sig, doc, line_start)
        else:
            self._append_chunk(Chunk(
                path=self.path, line_start=line_start, line_end=line_end,
                kind="method" if len(ctx) > 1 else "function",
                symbol=symbol, context=list(ctx), signature=sig, doc_comment=doc, text=text,
            ))
        if body is not None:
            self._scan_edges(body, symbol)

    # implements: REQ-CHUNKING-4, D-PHUSE-5
    def _emit_function_parts(self, node, body, symbol, qual, sig, doc, line_start):
        parts: list[list[str]] = []
        cur: list[str] = []
        cur_len = 0
        for stmt in body.named_children:
            stext = _node_text(stmt)
            if cur and cur_len + len(stext) > PART_CHARS:
                parts.append(cur)
                cur = []
                cur_len = 0
            cur.append(stext)
            cur_len += len(stext)
        if cur:
            parts.append(cur)
        line = line_start
        for i, part in enumerate(parts, 1):
            text = f"{sig}\n" + "\n".join(part)
            n_lines = sum(p.count("\n") + 1 for p in part)
            self._append_chunk(Chunk(
                path=self.path, line_start=line, line_end=line + n_lines - 1,
                kind="function-part", symbol=f"{symbol}#{i}/{len(parts)}",
                context=list(qual), signature=sig, doc_comment=doc if i == 1 else "", text=text,
            ))
            line += n_lines

    def _superclass_names(self, node) -> list[str]:
        supers = node.child_by_field_name("superclasses")
        if supers is None:
            return []
        names = []
        stack = [supers]
        while stack:
            n = stack.pop()
            if n.type in ("identifier", "attribute"):
                names.append(_node_text(n))
            stack.extend(n.named_children)
        return names

    # implements: REQ-CHUNKING-12, REQ-RELATIONSHIPS-1
    def _scan_edges(self, body, symbol: str):
        stack = [body]
        while stack:
            n = stack.pop()
            if n.type == "call":
                fn = n.child_by_field_name("function")
                if fn is not None:
                    if fn.type == "identifier":
                        self.edges.append((symbol, _node_text(fn), "calls"))
                    elif fn.type == "attribute":
                        attr = fn.child_by_field_name("attribute")
                        if attr is not None:
                            self.edges.append((symbol, _node_text(attr), "calls"))
            elif n.type == "identifier":
                name = _node_text(n)
                if _CLASS_NAME_RE.match(name) and name not in CONSTANTS:
                    self.edges.append((symbol, name, "uses"))
            stack.extend(n.named_children)

    def _append_chunk(self, chunk: Chunk):
        chunk.embed_text = _embed_text(chunk)
        self.chunks.append(chunk)

    def _append_small(self, chunk: Chunk):
        chunk.embed_text = _embed_text(chunk)
        self.small.append((chunk.line_start, chunk.line_end, chunk))

    def finish(self) -> FileResult:
        chunks = list(self.chunks)
        if self.fallback_windows is not None:
            chunks = self.fallback_windows + chunks
        if self.small:
            small_sorted = sorted(self.small, key=lambda x: x[0])
            preamble = Chunk(
                path=self.path,
                line_start=small_sorted[0][0],
                line_end=small_sorted[-1][1],
                kind="preamble",
                symbol=f"{self.path}#preamble",
                context=[],
                signature="",
                doc_comment="",
                text="\n".join(s.text for _, _, s in small_sorted),
            )
            preamble.embed_text = _embed_text(preamble)
            chunks.append(preamble)
        seen = set()
        deduped_edges = []
        for edge in self.edges:
            if edge not in seen and edge[0] != edge[1]:
                seen.add(edge)
                deduped_edges.append(edge)
        return FileResult(path=self.path, chunks=chunks, edges=deduped_edges)
