from __future__ import annotations

import sqlite3
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

import pandas as pd
import requests
from pronto import Ontology
from sqlalchemy import text

from plantgraph5.constants import (
    GO_URL,
    OWNCLOUD_DAV_BASE,
    PATH_DATA_FOLDER,
    PATH_GO_DB,
    PATH_GO_FILE,
)
from plantgraph5.db.manager import DBManager, DB_REGISTRY


@dataclass(frozen=True)
class SourceSpec:
    """Specification for a single data source to be imported.

    Contains all info needed to download, extract, and stage it.
    """

    source: str
    zip_filename: str
    inner_db_filename: str
    canonical_db_filename: str

    @property
    def url(self) -> str:
        """Generates the download URL for this source's zip file."""
        return f"{OWNCLOUD_DAV_BASE}{self.zip_filename}"

    @property
    def zip_path(self) -> Path:
        """Local path where the zip file shall be downloaded to."""
        return PATH_DATA_FOLDER / self.zip_filename

    @property
    def canonical_db_path(self) -> Path:
        """Local path where the extracted .db file shall be placed under its canonical name (removing the extra suffix)"""
        return PATH_DATA_FOLDER / self.canonical_db_filename


class DBImporter:
    """Deterministic raw staging for BioKB-style SQLite source zips.

    - Downloads, extracts, renames to canonical *.db names (without extra suffixes)
    - Stages all SQLite tables to MySQL as raw_{source}__{table}
    - Additional helper: build a local GO SQLite DB from go.obo (is_a only, as other relationships are unnecessary)
    """

    SOURCES: tuple[SourceSpec, ...] = (
        SourceSpec("brenda", "brenda_biokb.db.zip", "brenda_biokb.db", "brenda.db"),
        SourceSpec("chebi", "chebi_biokb.db.zip", "chebi_biokb.db", "chebi.db"),
        SourceSpec("cmaup", "cmaup_biokb.db.zip", "cmaup_biokb.db", "cmaup.db"),
        SourceSpec("taxtree", "taxtree_biokb.db.zip", "taxtree_biokb.db", "taxtree.db"),
        SourceSpec("wcvp", "wcvp_biokb.db.zip", "wcvp_biokb.db", "wcvp.db"),
        # Ethnobot zip contains prog_lab2.db, we want it as ethnobot.db
        SourceSpec("ethnobot", "prog_lab2.db.zip", "prog_lab2.db", "ethnobot.db"),
    )

    def __init__(self, db_manager: Optional[DBManager] = None) -> None:
        """Initialises the manager"""
        self.db_manager = db_manager or DBManager()

    def _download(self, url: str, dest: Path, force: bool) -> None:
        """Downloads a file if missing or if force=True."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        if force or not dest.exists():
            print(f"Downloading {url} -> {dest}")
            urllib.request.urlretrieve(url=url, filename=dest)

    def _extract_inner_db_to_temp(
        self, zip_path: Path, inner_db_filename: str, tmp_path: Path, force: bool
    ) -> None:
        """Extracts the inner .db file from a zip and writes it to temporary tmp_path."""
        tmp_path.parent.mkdir(parents=True, exist_ok=True)
        if tmp_path.exists() and not force:
            return

        with zipfile.ZipFile(zip_path) as zf:
            members = zf.namelist()
            hit = next((m for m in members if Path(m).name == inner_db_filename), None) # matches by name only, ignoring any folder structure in the zip
            if hit is None:
                raise FileNotFoundError(
                    f"{inner_db_filename} not found in {zip_path}. First members: {members[:20]}"
                )

            with zf.open(hit) as src, open(tmp_path, "wb") as dst: # write to temp path first, then renames to final destination to avoid partial files on failure
                dst.write(src.read())

    def download_extract_rename_all(self, force: bool = False) -> Dict[str, Path]:
        """Ensures DB_REGISTRY paths exist on disk under canonical names.

        Returns mapping source -> canonical db path.
        """
        PATH_DATA_FOLDER.mkdir(parents=True, exist_ok=True)

        out: Dict[str, Path] = {}
        for s in self.SOURCES:
            self._download(s.url, s.zip_path, force=force)

            tmp_db = PATH_DATA_FOLDER / f".__tmp__{s.inner_db_filename}" # temporary path during extraction, to avoid leaving partial files if something goes wrong
            self._extract_inner_db_to_temp(s.zip_path, s.inner_db_filename, tmp_db, force=True)

            # Atomic replace
            tmp_db.replace(s.canonical_db_path)

            out[s.source] = s.canonical_db_path
            print(f"Ready: {s.source} -> {s.canonical_db_path}")

        # sanity check: ligns with DB_REGISTRY keys
        for name, path in DB_REGISTRY.items():
            if not path.exists():
                print(f"WARNING: DB_REGISTRY expects missing file: {name} -> {path}")

        return out

    def _sqlite_table_names(self, sqlite_path: Path) -> list[str]:
        """Lists non-system SQLite tables in a database file."""
        with sqlite3.connect(sqlite_path) as con:
            cur = con.cursor()
            cur.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
            return sorted([r[0] for r in cur.fetchall()])

    def _copy_sqlite_table(
        self, sqlite_path: Path, sqlite_table: str, mysql_table: str, chunksize: int
    ) -> None:
        """Copies a SQLite table into MySQL in chunks."""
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
        """Stages all sources to MySQL as raw_{source}__{table}."""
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
        """Downloads GO OBO file with urllib, fallback to requests."""
        path_go_file.parent.mkdir(parents=True, exist_ok=True)
        if path_go_file.exists() and not force:
            return path_go_file

        try:
            urllib.request.urlretrieve(url=go_url, filename=path_go_file) # first try with urllib, which is simpler and has built-in filename handling
        except Exception:
            resp = requests.get(go_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60) # fallback to requests if urllib fails 
            path_go_file.write_bytes(resp.content)

        return path_go_file

    def import_go_terms_sqlite(
        self,
        *,
        go_url: str = GO_URL,
        path_go_file: Path = PATH_GO_FILE,
        sqlite_path: Path = PATH_GO_DB,
        force_download: bool = False,
        force_rebuild: bool = False,
    ) -> Path:
        """Downloads GO OBO and imports GO terms + is_a edges into a local SQLite DB."""
        path_go_file = Path(path_go_file)
        sqlite_path = Path(sqlite_path)

        self._download_go_obo(go_url=go_url, path_go_file=path_go_file, force=force_download)

        sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        if sqlite_path.exists() and force_rebuild:
            sqlite_path.unlink()

        onto = Ontology(str(path_go_file))

        with sqlite3.connect(sqlite_path) as con: # used sqlite3 due to simpler syntax for smaller tasks
            
            cur = con.cursor()
            cur.execute("PRAGMA journal_mode=WAL;")
            cur.execute("PRAGMA synchronous=NORMAL;")

            # Create tables if not exist, then optionally clear them if force_rebuild=True. 
            # This way we keep the same schema and indexes even if the data is cleared.
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS go_term (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    definition TEXT,
                    namespace TEXT,
                    is_obsolete INTEGER NOT NULL
                );
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS go_is_a (
                    child_id TEXT NOT NULL,
                    parent_id TEXT NOT NULL,
                    PRIMARY KEY (child_id, parent_id)
                );
                """
            )

            # If force_rebuild is True, we clear existing data but keep the tables and indexes. 
            # Otherwise, we keep existing data and just add/replace terms.
            if force_rebuild:
                cur.execute("DELETE FROM go_is_a;")
                cur.execute("DELETE FROM go_term;")

            # We use INSERT OR REPLACE for go_term to update existing terms if they changed, 
            # and INSERT OR IGNORE for go_is_a to avoid duplicates since the relationships are unlikely to change as often as term definitions.
            term_rows: list[tuple[str, str, str, str, int]] = []
            isa_rows: list[tuple[str, str]] = []

            # We iterate over all terms in the ontology, extract their info, and also their direct parents (is_a relationships).
            for term in onto.terms():
                term_id: str = term.id
                name: str = term.name or ""
                definition: str = str(term.definition or "")
                namespace: str = str(term.namespace or "")
                is_obsolete: int = 1 if bool(getattr(term, "obsolete", False)) else 0 # some OBO files use 'is_obsolete' as a boolean, others might use 'obsolete' or not have it at all

                term_rows.append((term_id, name, definition, namespace, is_obsolete))

                for parent in term.superclasses(distance=1, with_self=False):
                    isa_rows.append((term_id, parent.id))

            # We insert all terms and relationships in batches. The indexes on go_is_a will speed up queries later, but we create them after the bulk insert for faster loading.
            cur.executemany(
                """
                INSERT OR REPLACE INTO go_term (id, name, definition, namespace, is_obsolete)
                VALUES (?, ?, ?, ?, ?);
                """,
                term_rows,
            )
            cur.executemany(
                """
                INSERT OR IGNORE INTO go_is_a (child_id, parent_id)
                VALUES (?, ?);
                """,
                isa_rows,
            )

            cur.execute("CREATE INDEX IF NOT EXISTS idx_go_is_a_child ON go_is_a(child_id);")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_go_is_a_parent ON go_is_a(parent_id);")

            con.commit()

        return sqlite_path
