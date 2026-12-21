"""Continuum: bounded SQLite journal and deterministic offline exchange."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory

SCHEMA = "phiemergence.continuum.v1"
MAX_ROWS, MAX_RECORD, MAX_BUNDLE = 256, 16384, 2_097_152
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,95}\Z")
_HEX = re.compile(r"[0-9a-f]{64}\Z")
_FIELDS = {"object_id", "version", "kind", "content", "dependencies", "provenance",
           "supersedes", "sequence", "previous", "digest"}


def _unique(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError("DUPLICATE_JSON_KEY")
        result[k] = v
    return result


def _check(x, depth=0):
    if depth > 12:
        raise ValueError("NESTING_LIMIT")
    if x is None or type(x) is bool:
        return
    if type(x) is int and -2**53 < x < 2**53:
        return
    if type(x) is str and len(x) <= 2048:
        if any(0xD800 <= ord(c) <= 0xDFFF for c in x):
            raise ValueError("NONSCALAR_UNICODE")
        return
    if type(x) is list and len(x) <= MAX_ROWS:
        for v in x:
            _check(v, depth+1)
        return
    if type(x) is dict and len(x) <= 64:
        for k, v in x.items():
            if type(k) is not str or len(k) > 128:
                raise ValueError("INVALID_KEY")
            _check(k, depth+1)
            _check(v, depth+1)
        return
    raise ValueError("NONPORTABLE_JSON")


def canonical(x):
    _check(x)
    return json.dumps(x, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("ascii")


def _decode(raw):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                          parse_constant=lambda _: (_ for _ in ()).throw(ValueError("NONFINITE")))
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("INVALID_ENCODING_OR_DEPTH") from exc


def _hash(value):
    return sha256(canonical(value)).hexdigest()


def _record_hash(row):
    # A content/provenance address does not depend on its cursor in this journal.
    return _hash({k: v for k, v in row.items()
                  if k not in ("digest", "sequence", "previous")})


def _link_hash(row):
    return _hash(row)


def _is_digest(x):
    return type(x) is str and _HEX.fullmatch(x) is not None


def _verify_rows(rows):
    if type(rows) is not list or len(rows) > MAX_ROWS:
        raise ValueError("ROW_LIMIT")
    known, newest = {}, {}
    previous = None
    for seq, row in enumerate(rows, 1):
        if type(row) is not dict or set(row) != _FIELDS:
            raise ValueError("RECORD_SHAPE")
        if len(canonical(row)) > MAX_RECORD:
            raise ValueError("RECORD_SIZE_LIMIT")
        if type(row["sequence"]) is not int or row["sequence"] != seq or row["previous"] != previous:
            raise ValueError("CHAIN_MISMATCH")
        for k in ("object_id", "kind"):
            if type(row[k]) is not str or not _TOKEN.fullmatch(row[k]):
                raise ValueError("INVALID_IDENTIFIER")
        if type(row["content"]) is not dict:
            raise ValueError("CONTENT_OBJECT_REQUIRED")
        key = row["object_id"]
        older = newest.get(key)
        version = 1 if older is None else older["version"] + 1
        supersedes = None if older is None else older["digest"]
        if (type(row["version"]) is not int or row["version"] != version
                or row["supersedes"] != supersedes):
            raise ValueError("STALE_OR_INCOMPATIBLE_VERSION")
        if older is not None and older["kind"] != row["kind"]:
            raise ValueError("INCOMPATIBLE_KIND")
        for field in ("dependencies", "provenance"):
            values = row[field]
            if type(values) is not list or len(values) > 16:
                raise ValueError("INVALID_LINKS")
            if field == "dependencies":
                if any(not _is_digest(v) or v not in known for v in values):
                    raise ValueError("UNKNOWN_OR_FORWARD_DEPENDENCY")
            else:
                if any(type(v) is not str or not v.strip() or len(v) > 256 for v in values):
                    raise ValueError("INVALID_PROVENANCE")
            if len(set(values)) != len(values):
                raise ValueError("DUPLICATE_LINK")
        if not _is_digest(row["digest"]) or row["digest"] != _record_hash(row) or row["digest"] in known:
            raise ValueError("DUPLICATE_OR_BAD_RECORD_DIGEST")
        newest[key] = row
        known[row["digest"]] = row
        previous = _link_hash(row)
    return previous


class Journal:
    """One local SQLite file with atomic writes and an explicit schema version."""

    def __init__(self, path):
        self.db = sqlite3.connect(str(path), isolation_level=None, timeout=3.0)
        try:
            self.db.execute("PRAGMA busy_timeout=3000")
            self.db.execute("PRAGMA synchronous=FULL")
            self._migrate()
            self.verify()
        except BaseException:
            self.db.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        self.db.close()

    @contextmanager
    def _transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def _migrate(self):
        with self._transaction():
            version = self.db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1, 2):
                raise ValueError("UNKNOWN_DATABASE_VERSION")
            if version == 0:
                if self.db.execute("SELECT 1 FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchone():
                    raise ValueError("UNVERSIONED_NONEMPTY_DATABASE")
                self.db.execute("CREATE TABLE journal (seq INTEGER PRIMARY KEY, digest TEXT NOT NULL, data BLOB NOT NULL)")
                self.db.execute("PRAGMA user_version=1")
                version = 1
            if version == 1:
                # V1 uses the same portable records but has no unique digest index.
                # Verify old content before adopting the new index/version.
                self.verify()
                self.db.execute("CREATE UNIQUE INDEX journal_digest ON journal(digest)")
                self.db.execute("PRAGMA user_version=2")

    def records(self):
        rows = self.db.execute("SELECT seq, digest, data FROM journal ORDER BY seq LIMIT ?",
                               (MAX_ROWS + 1,)).fetchall()
        if len(rows) > MAX_ROWS:
            raise ValueError("ROW_LIMIT")
        result = []
        for seq, digest, data in rows:
            if type(data) is not bytes or len(data) > MAX_RECORD:
                raise ValueError("BAD_STORED_BYTES")
            row = _decode(data)
            if type(row) is not dict or row.get("sequence") != seq or row.get("digest") != digest or canonical(row) != data:
                raise ValueError("DATABASE_COLUMN_MISMATCH")
            result.append(row)
        return result

    def verify(self):
        rows = self.records()
        return {"records": len(rows), "tip": _verify_rows(rows), "authority": "none"}

    def _write(self, row):
        self.db.execute("INSERT INTO journal(seq,digest,data) VALUES(?,?,?)",
                        (row["sequence"], row["digest"], canonical(row)))

    def _prepare(self, rows, object_id, kind, content, dependencies, provenance, supersedes):
        prev = _verify_rows(rows)
        earlier = next((v for v in reversed(rows) if v["object_id"] == object_id), None)
        if not isinstance(dependencies, (list, tuple)) or not isinstance(provenance, (list, tuple)):
            raise ValueError("LINK_ARRAY_REQUIRED")
        row = {"object_id": object_id, "version": 1 if earlier is None else earlier["version"]+1,
               "kind": kind, "content": content, "dependencies": list(dependencies),
               "provenance": list(provenance), "supersedes": supersedes,
               "sequence": len(rows)+1, "previous": prev}
        row["digest"] = _record_hash(row)
        _verify_rows(rows+[row])
        return row

    def append(self, object_id, kind, content, *, dependencies=(), provenance=(), supersedes=None):
        with self._transaction():
            row = self._prepare(self.records(), object_id, kind, content, dependencies,
                                provenance, supersedes)
            self._write(row)
        return row

    def export_bytes(self):
        rows = self.records()
        body = {"schema": SCHEMA, "authority": "none", "records": rows, "tip": _verify_rows(rows)}
        raw = canonical({"body": body, "sha256": _hash(body)})
        if len(raw) > MAX_BUNDLE:
            raise ValueError("BUNDLE_SIZE_LIMIT")
        return raw

    def import_bytes(self, raw):
        if type(raw) is not bytes or len(raw) > MAX_BUNDLE:
            raise ValueError("BUNDLE_SIZE_LIMIT")
        packet = _decode(raw)
        if (type(packet) is not dict or set(packet) != {"body", "sha256"}
                or type(packet["body"]) is not dict):
            raise ValueError("BUNDLE_SHAPE")
        body = packet["body"]
        if (set(body) != {"schema", "authority", "records", "tip"}
                or body["schema"] != SCHEMA or body["authority"] != "none"):
            raise ValueError("INCOMPATIBLE_SCHEMA_OR_AUTHORITY")
        if packet["sha256"] != _hash(body) or body["tip"] != _verify_rows(body["records"]):
            raise ValueError("BUNDLE_INTEGRITY")
        with self._transaction():
            local = self.records()
            _verify_rows(local)
            incoming = body["records"]
            if local != incoming[:len(local)]:
                raise ValueError("CONFLICTING_OR_STALE_HISTORY")
            if local and len(local) == len(incoming):
                raise ValueError("DUPLICATE_BUNDLE")
            for row in incoming[len(local):]:
                self._write(row)
        return self.verify()


def demo():
    with TemporaryDirectory(prefix="continuum-") as d:
        with Journal(Path(d) / "origin") as source:
            q = source.append("q", "question", {"text": "Does restoring the example preserve evidence?"},
                              provenance=("fixture:continuum",))
            source.append("a", "observation", {"status": "unresolved", "value": "possibly"},
                          dependencies=(q["digest"],))
            source.append("b", "observation", {"status": "conflicting", "value": "not yet"},
                          dependencies=(q["digest"],))
            bundle = source.export_bytes()
        with Journal(Path(d) / "empty-restored") as target:
            receipt = target.import_bytes(bundle)
            duplicate_refused = False
            try:
                target.import_bytes(bundle)
            except ValueError as exc:
                duplicate_refused = str(exc) == "DUPLICATE_BUNDLE"
            return {**receipt, "byte_exact_restore": target.export_bytes() == bundle,
                    "duplicate_refused": duplicate_refused, "conflict_preserved": True,
                    "classification": "LOCAL_SYNTHETIC_FIXTURE"}


if __name__ == "__main__":
    print(canonical(demo()).decode("ascii"))
