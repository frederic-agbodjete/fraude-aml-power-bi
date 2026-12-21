"""Briques d'écriture TMDL (tables, colonnes, mesures)."""
import re
import uuid

NS = uuid.UUID("f7a0d1c2-5b34-4e8a-9d16-3c20230aa001")


def tag(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


def q(name):
    """Met un nom TMDL entre apostrophes si nécessaire."""
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        return name
    return "'" + name.replace("'", "''") + "'"


T1, T2, T3 = "\t", "\t\t", "\t\t\t"


class Table:
    def __init__(self, name, hidden=False, data_category=None):
        self.name, self.hidden, self.data_category = name, hidden, data_category
        self.cols, self.measures, self.partition = [], [], None

    def col(self, name, dtype, fmt=None, hidden=False, sort_by=None, summarize="none", expr=None, key=False,
            source=None, category=None):
        self.cols.append(dict(name=name, dtype=dtype, fmt=fmt, hidden=hidden, sort_by=sort_by, summarize=summarize,
                              expr=expr, key=key, source=source, category=category))
        return self

    def measure(self, name, expr, fmt=None, folder=None, hidden=False):
        self.measures.append(dict(name=name, expr=expr.strip("\n"), fmt=fmt, folder=folder, hidden=hidden))
        return self

    def tmdl(self):
        out = [f"table {q(self.name)}"]
        if self.hidden:
            out.append(f"{T1}isHidden")
        if self.data_category:
            out.append(f"{T1}dataCategory: {self.data_category}")
        out.append(f"{T1}lineageTag: {tag(self.name)}")
        out.append("")
        for m in self.measures:
            lines = m["expr"].split("\n")
            if len(lines) == 1:
                out.append(f"{T1}measure {q(m['name'])} = {lines[0]}")
            else:
                out.append(f"{T1}measure {q(m['name'])} =")
                out += [T3 + l for l in lines if l.strip()]
            if m["fmt"]:
                out.append(f"{T2}formatString: {m['fmt']}")
            if m["folder"]:
                out.append(f"{T2}displayFolder: {m['folder']}")
            if m["hidden"]:
                out.append(f"{T2}isHidden")
            out.append(f"{T2}lineageTag: {tag(self.name, 'm', m['name'])}")
            out.append("")
        for c in self.cols:
            if c["expr"]:
                out.append(f"{T1}column {q(c['name'])} = {c['expr']}")
            else:
                out.append(f"{T1}column {q(c['name'])}")
            out.append(f"{T2}dataType: {c['dtype']}")
            if c["key"]:
                out.append(f"{T2}isKey")
            if c["fmt"]:
                out.append(f"{T2}formatString: {c['fmt']}")
            if c["hidden"]:
                out.append(f"{T2}isHidden")
            if c["category"]:
                out.append(f"{T2}dataCategory: {c['category']}")
            out.append(f"{T2}lineageTag: {tag(self.name, 'c', c['name'])}")
            out.append(f"{T2}summarizeBy: {c['summarize']}")
            if not c["expr"]:
                out.append(f"{T2}sourceColumn: {c['source'] or c['name']}")
            if c["sort_by"]:
                out.append(f"{T2}sortByColumn: {q(c['sort_by'])}")
            out.append("")
            out.append(f"{T2}annotation SummarizationSetBy = User")
            out.append("")
        kind, src = self.partition
        out.append(f"{T1}partition {q(self.name)} = {kind}")
        out.append(f"{T2}mode: import")
        out.append(f"{T2}source =")
        out += [T3 + "\t" * 0 + l for l in src.strip("\n").split("\n")]
        out.append("")
        return "\n".join(out) + "\n"


M_TYPES = {"int64": "Int64.Type", "double": "type number", "string": "type text", "dateTime": "type date"}


def csv_table(name, fichier, colonnes, **kw):
    """colonnes : liste de (nom, type TMDL, options)"""
    t = Table(name, **kw)
    for c in colonnes:
        nom, dtype = c[0], c[1]
        opts = c[2] if len(c) > 2 else {}
        t.col(nom, dtype, **opts)
    types = ", ".join(f'{{"{c[0]}", {M_TYPES[c[1]]}}}' for c in colonnes)
    t.partition = ("m", f"""let
    Source = Csv.Document(File.Contents(DossierDonnees & "{fichier}"), [Delimiter=";", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Types = Table.TransformColumnTypes(Entetes, {{{types}}}, "en-US")
in
    Types""")
    return t
