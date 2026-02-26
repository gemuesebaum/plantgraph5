from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.dialects.mysql import MEDIUMTEXT


class Base(DeclarativeBase):
    pass


# ----------------------------------------------------------------------
# Tables
# ----------------------------------------------------------------------


class Article(Base):
    """
    Represents the scientific articles that document the ethnobotanical uses of plant species.
    """

    __tablename__ = "article"

    pmcid: Mapped[int] = mapped_column(primary_key=True)
    pmid: Mapped[int] = mapped_column(Integer, nullable=True)
    doi: Mapped[str] = mapped_column(String(512), nullable=True)
    title: Mapped[str] = mapped_column(String(512), nullable=True)
    abstract: Mapped[str] = mapped_column(Text().with_variant(MEDIUMTEXT, "mysql"), nullable=True)
    journal_id: Mapped[int] = mapped_column(ForeignKey("journal.id"), nullable=False)

    tables = relationship("TableInArticle", backref="article")

    def __repr__(self) -> str:
        return f"<Article(pmcid={self.pmcid}, doi='{self.doi}', title='{self.title} from journal_id={self.journal_id}')>"

class Journal(Base):
    """
    Represents the scientific journals that publish the articles documenting the ethnobotanical uses of plant species.
    """

    __tablename__ = "journal"

    id: Mapped[int] = mapped_column(primary_key=True)
    nlm_ta: Mapped[str] = mapped_column(String(512), nullable=True)
    iso_abbrev: Mapped[str] = mapped_column(String(512), nullable=True)
    publisher_identifier: Mapped[str] = mapped_column(String(512), nullable=True)

    articles = relationship("Article", backref="journal")

    def __repr__(self) -> str:
        return f"<Journal(id={self.id}, nlm_ta='{self.nlm_ta}', iso_abbrev='{self.iso_abbrev}', publisher_identifier='{self.publisher_identifier}')>"
    

class TableDiseaseTaxon(Base):
    """
    Represents the diseases and taxonomic classifications associated with plant species found in different tables.
    """

    __tablename__ = "table_disease_taxon"

    index: Mapped[int] = mapped_column(primary_key=True)
    taxon: Mapped[str] = mapped_column(String(512), nullable=False)
    disease: Mapped[str] = mapped_column(Text, nullable=False)
    table_id: Mapped[int] = mapped_column(ForeignKey("table_in_article.id"), nullable=False)
    ipni: Mapped[str] = mapped_column(String(512), nullable=True)

    def __repr__(self) -> str:
        return f"<TableDiseaseTaxon(index={self.index}, disease='{self.disease}', taxon='{self.taxon}', ipni='{self.ipni}')>"

class TableInArticle(Base):
    """
    Represents the tables found in scientific articles that document the ethnobotanical uses of plant species, including the diseases and taxonomic classifications associated with the species in those tables.
    """

    __tablename__ = "table_in_article"

    id: Mapped[int] = mapped_column(primary_key=True)
    html: Mapped[str] = mapped_column(Text().with_variant(MEDIUMTEXT, "mysql"), nullable=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("article.pmcid"), nullable=False)

    diseases = relationship("TableDiseaseTaxon", backref="table")

    # Since we don't want associationt ables and keep it as simple as possible, this is the simplest way to get the plants associated with a table, by going through the diseases and taxons in that table.
    @property
    def plant_names(self) -> list[str]:
        return [d.taxon for d in self.diseases]
    
    @property
    def ipni_ids(self) -> list[str]:
        return [d.ipni for d in self.diseases if d.ipni is not None]

    def __repr__(self) -> str:
        return f"<TableInArticle(id={self.id}, html='{self.html}', article_id={self.article_id})>"