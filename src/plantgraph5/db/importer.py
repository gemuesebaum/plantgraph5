from __future__ import annotations

import sqlite3
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Iterable

import pandas as pd
from sqlalchemy import text
import requests
from pronto import Ontology

from plantgraph5.constants import PATH_DATA_FOLDER, OWNCLOUD_DAV_BASE, GO_URL, PATH_GO_FILE
from plantgraph5.db.manager import DBManager, DB_REGISTRY


@dataclass(frozen=True)
class SourceSpec:
    """ Specification for a single data source to be imported. Contains all info needed to download, extract, and stage it.
    """
    source: str                 # logical source name, e.g. "brenda". Used for staging as raw_{source}__{table}.
    zip_filename: str          # remote zip name
    inner_db_filename: str     # db file name inside the zip
    canonical_db_filename: str # local canonical name you want, e.g. "brenda.db" instead of "brenda_biokb.db". This is what DB_REGISTRY should point to.

    @property
    def url(self) -> str:
        """ Generates the download URL for this source's zip file based on the base URL and the zip filename.
        """
        return f"{OWNCLOUD_DAV_BASE}{self.zip_filename}"

    @property
    def zip_path(self) -> Path:
        """ Local path where the zip file should be downloaded to.
         Note: the zip file is kept in the db folder, 
         but the extracted .db is renamed to the canonical name (e.g. "brenda.db") for use by importer and other manager code.
        """
        return PATH_DATA_FOLDER / self.zip_filename

    @property
    def canonical_db_path(self) -> Path:
        """ Local path where the extracted .db file should be placed under its canonical name (e.g. "brenda.db").
        This is the path that DB_REGISTRY should point to for this source.
        """
        return PATH_DATA_FOLDER / self.canonical_db_filename


class DBImporter:
    """
    Deterministic raw staging:
    - Download + extract + rename to canonical *.db names
    - Stage all SQLite tables to MySQL as raw_{source}__{table}
    """

    SOURCES: tuple[SourceSpec, ...] = (
        SourceSpec("brenda",  "brenda_biokb.db.zip",  "brenda_biokb.db",  "brenda.db"),
        SourceSpec("chebi",   "chebi_biokb.db.zip",   "chebi_biokb.db",   "chebi.db"),
        SourceSpec("cmaup",   "cmaup_biokb.db.zip",   "cmaup_biokb.db",   "cmaup.db"),
        SourceSpec("taxtree", "taxtree_biokb.db.zip", "taxtree_biokb.db", "taxtree.db"),
        SourceSpec("wcvp",    "wcvp_biokb.db.zip",    "wcvp_biokb.db",    "wcvp.db"),
        # Ethnobot zip contains prog_lab2.db; you want it as ethnobot.db
        SourceSpec("ethnobot","prog_lab2.db.zip",     "prog_lab2.db",     "ethnobot.db"),
    )

    def __init__(self, db_manager: Optional[DBManager] = None):
        self.db_manager = db_manager or DBManager()

    def _download(self, url: str, dest: Path, force: bool) -> None:
        """ Downloads the file from the given URL to the destination path if it doesn't already exist or if force=True.
        """
        dest.parent.mkdir(parents=True, exist_ok=True)
        if force or not dest.exists():
            print(f"Downloading {url} -> {dest}")
            urllib.request.urlretrieve(url=url, filename=dest)

    def _extract_inner_db_to_temp(self, zip_path: Path, inner_db_filename: str, tmp_path: Path, force: bool) -> None:
        """ Extracts the inner .db file from the given zip and saves it to a temporary path."""
        tmp_path.parent.mkdir(parents=True, exist_ok=True)
        if tmp_path.exists() and not force:
            return

        with zipfile.ZipFile(zip_path) as zf:
            members = zf.namelist()
            hit = next((m for m in members if Path(m).name == inner_db_filename), None)
            if hit is None:
                raise FileNotFoundError(
                    f"{inner_db_filename} not found in {zip_path}. First members: {members[:20]}"
                )
            with zf.open(hit) as src, open(tmp_path, "wb") as dst:
                dst.write(src.read())

    def download_extract_rename_all(self, force: bool = False) -> Dict[str, Path]:
        """
        Ensures DB_REGISTRY paths exist on disk under canonical names.
        Returns mapping source -> canonical db path.
        """
        PATH_DATA_FOLDER.mkdir(parents=True, exist_ok=True)
        out: Dict[str, Path] = {}

        for s in self.SOURCES:
            self._download(s.url, s.zip_path, force=force)

            tmp_db = PATH_DATA_FOLDER / f".__tmp__{s.inner_db_filename}"
            self._extract_inner_db_to_temp(s.zip_path, s.inner_db_filename, tmp_db, force=True)

            # Atomic replace (safe rename pattern)
            tmp_db.replace(s.canonical_db_path)  # Path.replace == os.replace [web:130]

            out[s.source] = s.canonical_db_path
            print(f"Ready: {s.source} -> {s.canonical_db_path}")

        # sanity: align with DB_REGISTRY keys
        for name, path in DB_REGISTRY.items():
            if not path.exists():
                print(f"WARNING: DB_REGISTRY expects missing file: {name} -> {path}")

        return out

    def _sqlite_table_names(self, sqlite_path: Path) -> list[str]:
        """ Returns the list of non-system table names in the given SQLite database file.
         Note: this is used to know which tables to stage to MySQL. It assumes all tables in the .db should be staged.
         If there are any non-table objects (e.g. views) or if some tables should be excluded, this method would need to be adapted.
         """
        with sqlite3.connect(sqlite_path) as con:
            cur = con.cursor()
            cur.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
            return sorted([r[0] for r in cur.fetchall()])

    def _copy_sqlite_table(self, sqlite_path: Path, sqlite_table: str, mysql_table: str, chunksize: int) -> None:
        """ Copies the given table from the SQLite file to MySQL in chunks. Uses pandas for chunked reading and SQLAlchemy for writing.
         Note: the MySQL table is created if it doesn't exist, and rows are appended if it does exist. 
         The MySQL table name is expected to be in the format raw_{source}__{table}.
         If you want a different staging pattern (e.g. different naming, or some transformation), you would need to adapt this method.
        """
        engine = self.db_manager.get_engine()
        with sqlite3.connect(sqlite_path) as con:
            query = f'SELECT * FROM "{sqlite_table}"'
            for chunk in pd.read_sql_query(query, con, chunksize=chunksize):
                chunk.to_sql(
                    mysql_table,
                    engine,
                    if_exists="append",
                    index=False,
                    method="multi",
                )

    def stage_all_sources_raw(
        self,
        *,
        force_download: bool = False,
        raw_prefix: str = "raw",
        drop_existing: bool = True,
        chunksize: int = 50_000,
        disable_fk_checks: bool = True,
    ) -> Dict[str, int]:
        """
        Main method to stage all sources to MySQL. Downloads, extracts, and stages each source in turn.
        Returns a mapping from source name to number of tables staged for that source.
        """
        self.db_manager.ping()
        extracted = self.download_extract_rename_all(force=force_download)

        engine = self.db_manager.get_engine()

        if disable_fk_checks:
            with engine.begin() as conn:
                conn.execute(text("SET SESSION FOREIGN_KEY_CHECKS=0"))

        counts: Dict[str, int] = {}
        try:
            for source, db_path in extracted.items():
                tables = self._sqlite_table_names(db_path)
                n = 0
                for t in tables:
                    mysql_table = f"{raw_prefix}_{source}__{t}"
                    if drop_existing:
                        with engine.begin() as conn:
                            conn.execute(text(f"DROP TABLE IF EXISTS `{mysql_table}`"))

                    self._copy_sqlite_table(db_path, t, mysql_table, chunksize=chunksize)
                    n += 1

                counts[source] = n
                print(f"Staged {source}: {n} tables")
            return counts
        finally:
            if disable_fk_checks:
                with engine.begin() as conn:
                    conn.execute(text("SET SESSION FOREIGN_KEY_CHECKS=1"))

    def _download_go_obo(self, *, go_url: str, path_go_file: Path, force: bool = False) -> Path:
            path_go_file.parent.mkdir(parents=True, exist_ok=True)
            if path_go_file.exists() and not force:
                return path_go_file

            try:
                urllib.request.urlretrieve(url=go_url, filename=path_go_file)
            except Exception:
                resp = requests.get(go_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
                resp.raise_for_status()
                path_go_file.write_bytes(resp.content)

            return path_go_file

    def import_go_terms_sqlite(
        self, 
        *, 
        go_url: str = c.GO_URL, 
        path_go_file: Path = c.PATH_GO_FILE,
        sqlite_path: Path = c.PATH_GO_DB,
        force_download: bool = False,
        force_rebuild: bool = False,
    ) -> Path:
            """Download GO OBO and import GO terms + is_a edges into a local SQLite DB."""
            path_go_file = Path(path_go_file)
            sqlite_path = Path(sqlite_path)

            self._download_go_obo(go_url=go_url, path_go_file=path_go_file, force=force_download)

            sqlite_path.parent.mkdir(parents=True, exist_ok=True)
            if sqlite_path.exists() and force_rebuild:
                sqlite_path.unlink()

            onto = Ontology(str(path_go_file))

            with sqlite3.connect(sqlite_path) as con:
                cur = con.cursor()
                cur.execute("PRAGMA journal_mode=WAL;")
                cur.execute("PRAGMA synchronous=NORMAL;")

                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS go_term (
                        id TEXT PRIMARY KEY,
                        name TEXT,
                        definition TEXT,
                        namespace TEXT,
                        is_obsolete INTEGER NOT NULL
                    )
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS go_is_a (
                        child_id TEXT NOT NULL,
                        parent_id TEXT NOT NULL,
                        PRIMARY KEY (child_id, parent_id)
                    )
                    """
                )

                if force_rebuild:
                    cur.execute("DELETE FROM go_is_a")
                    cur.execute("DELETE FROM go_term")

                term_rows: list[tuple[str, str, str, str, int]] = []
                isa_rows: list[tuple[str, str]] = []

                for term in onto.terms():
                    term_id: str = term.id
                    name: str = term.name or ""
                    definition: str = str(term.definition or "")
                    namespace: str = str(term.namespace or "")
                    is_obsolete: int = 1 if bool(getattr(term, "obsolete", False)) else 0
                    term_rows.append((term_id, name, definition, namespace, is_obsolete))

                    for parent in term.superclasses(distance=1, with_self=False):
                        isa_rows.append((term_id, parent.id))

                cur.executemany(
                    """
                    INSERT OR REPLACE INTO go_term (id, name, definition, namespace, is_obsolete)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    term_rows,
                )
                cur.executemany(
                    """
                    INSERT OR IGNORE INTO go_is_a (child_id, parent_id)
                    VALUES (?, ?)
                    """,
                    isa_rows,
                )

                cur.execute("CREATE INDEX IF NOT EXISTS idx_go_is_a_child ON go_is_a(child_id)")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_go_is_a_parent ON go_is_a(parent_id)")
                con.commit()

            return sqlite_path