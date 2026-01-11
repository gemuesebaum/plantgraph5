from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, String, Table
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# ----------------------------------------------------------------------
# Association Tables (Many-to-Many)
# ----------------------------------------------------------------------

species_habitat_association = Table(
    "species_habitat_association",
    Base.metadata,
    Column("species_id", ForeignKey("species.id"), primary_key=True),
    Column("habitat_id", ForeignKey("habitat.id"), primary_key=True),
)

species_region_association = Table(
    "species_region_association",
    Base.metadata,
    Column("species_id", ForeignKey("species.id"), primary_key=True),
    Column("region_id", ForeignKey("region.id"), primary_key=True),
)

# -- REMOVED: species_traditional_usage_association --
#    (We no longer link usage directly to Species.)

plant_specimen_molecule_association = Table(
    "plant_specimen_molecule_association",
    Base.metadata,
    Column("plant_specimen_id", ForeignKey("plant_specimen.id"), primary_key=True),
    Column("molecule_id", ForeignKey("molecule.id"), primary_key=True),
)

plant_specimen_pharmacological_effect_association = Table(
    "plant_specimen_pharmacological_effect_association",
    Base.metadata,
    Column("plant_specimen_id", ForeignKey("plant_specimen.id"), primary_key=True),
    Column("pharmacological_effect_id", ForeignKey("pharmacological_effect.id"), primary_key=True),
)

plant_specimen_toxicological_effect_association = Table(
    "plant_specimen_toxicological_effect_association",
    Base.metadata,
    Column("plant_specimen_id", ForeignKey("plant_specimen.id"), primary_key=True),
    Column("toxicological_effect_id", ForeignKey("toxicological_effect.id"), primary_key=True),
)

plant_specimen_specimen_part_association = Table(
    "plant_specimen_specimen_part_association",
    Base.metadata,
    Column("plant_specimen_id", ForeignKey("plant_specimen.id"), primary_key=True),
    Column("specimen_part_id", ForeignKey("specimen_part.id"), primary_key=True),
)

plant_specimen_mode_of_preparation_association = Table(
    "plant_specimen_mode_of_preparation_association",
    Base.metadata,
    Column("plant_specimen_id", ForeignKey("plant_specimen.id"), primary_key=True),
    Column("mode_of_preparation_id", ForeignKey("mode_of_preparation.id"), primary_key=True),
)

# -- NEW: plant_specimen_traditional_usage_association --
#    Replaces direct usage links with Species or Formulation:
plant_specimen_traditional_usage_association = Table(
    "plant_specimen_traditional_usage_association",
    Base.metadata,
    Column("plant_specimen_id", ForeignKey("plant_specimen.id"), primary_key=True),
    Column("traditional_usage_id", ForeignKey("traditional_usage.id"), primary_key=True),
)

formulation_mode_of_administration_association = Table(
    "formulation_mode_of_administration_association",
    Base.metadata,
    Column("formulation_id", ForeignKey("formulation.id"), primary_key=True),
    Column("mode_of_administration_id", ForeignKey("mode_of_administration.id"), primary_key=True),
)

formulation_molecule_association = Table(
    "formulation_molecule_association",
    Base.metadata,
    Column("formulation_id", ForeignKey("formulation.id"), primary_key=True),
    Column("molecule_id", ForeignKey("molecule.id"), primary_key=True),
)

# -- REMOVED: formulation_traditional_usage_association --
#    (We no longer link usage directly to Formulation.)

formulation_adverse_effect_association = Table(
    "formulation_adverse_effect_association",
    Base.metadata,
    Column("formulation_id", ForeignKey("formulation.id"), primary_key=True),
    Column("adverse_effect_id", ForeignKey("adverse_effect.id"), primary_key=True),
)

formulation_region_association = Table(
    "formulation_region_association",
    Base.metadata,
    Column("formulation_id", ForeignKey("formulation.id"), primary_key=True),
    Column("region_id", ForeignKey("region.id"), primary_key=True),
)

# ----------------------------------------------------------------------
# Tables
# ----------------------------------------------------------------------


class Habitat(Base):
    """
    Represents the environmental conditions and characteristics of where plant species grow.
    """

    __tablename__ = "habitat"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    habitus: Mapped[str] = mapped_column(String(512), nullable=True)
    soil: Mapped[str] = mapped_column(String(512), nullable=True)
    temperature: Mapped[str] = mapped_column(String(512), nullable=True)
    humidity: Mapped[str] = mapped_column(String(512), nullable=True)
    altitude: Mapped[str] = mapped_column(String(512), nullable=True)
    light_intensity: Mapped[str] = mapped_column(String(512), nullable=True)
    pollutants: Mapped[str] = mapped_column(String(512), nullable=True)

    species = relationship(
        "Species", secondary=species_habitat_association, back_populates="habitats"
    )

    def __repr__(self) -> str:
        return f"<Habitat(id={self.id}, habitus='{self.habitus}')>"


class ConservationStatus(Base):
    """
    Tracks the conservation status of plant species.
    """

    __tablename__ = "conservation_status"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    status_type: Mapped[str] = mapped_column(String(512), nullable=True)
    status_year: Mapped[int] = mapped_column(nullable=True)
    status_source: Mapped[str] = mapped_column(String(512), nullable=True)

    species = relationship("Species", back_populates="conservation_status")

    def __repr__(self) -> str:
        return f"<ConservationStatus(id={self.id}, status_type='{self.status_type}')>"


class RegionType(Base):
    """
    Categorizes different types of regions (usage, distribution, collection).
    """

    __tablename__ = "region_type"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    formulation_usage_region: Mapped[str] = mapped_column(String(512), nullable=True)
    species_distribution_region: Mapped[str] = mapped_column(String(512), nullable=True)
    specimen_collection_region: Mapped[str] = mapped_column(String(512), nullable=True)

    regions = relationship("Region", back_populates="region_type")

    def __repr__(self) -> str:
        return f"<RegionType(id={self.id}, usage_region='{self.formulation_usage_region}')>"


class Region(Base):
    """
    Stores geographical and environmental information about specific locations.
    """

    __tablename__ = "region"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    region: Mapped[str] = mapped_column(String(512), nullable=True)
    location: Mapped[str] = mapped_column(String(512), nullable=True)
    province: Mapped[str] = mapped_column(String(512), nullable=True)
    country: Mapped[str] = mapped_column(String(512), nullable=True)
    biome: Mapped[str] = mapped_column(String(512), nullable=True)
    latitude: Mapped[float] = mapped_column(nullable=True)
    longitude: Mapped[float] = mapped_column(nullable=True)
    elevation: Mapped[float] = mapped_column(nullable=True)
    # Added for ingestor compatibility
    ontology_id: Mapped[str] = mapped_column(String(128), nullable=True)

    region_type_id: Mapped[int] = mapped_column(ForeignKey("region_type.id"), nullable=True)
    region_type = relationship("RegionType", back_populates="regions")

    # Direct links if desired
    species = relationship(
        "Species", secondary=species_region_association, back_populates="regions"
    )
    plant_specimens = relationship("PlantSpecimen", back_populates="region")
    formulations = relationship(
        "Formulation", secondary=formulation_region_association, back_populates="regions"
    )

    def __repr__(self) -> str:
        return f"<Region(id={self.id}, region='{self.region}')>"


class EBIndex(Base):
    """
    Ethnobotanical Index for a specific PlantSpecimen.
    """

    __tablename__ = "eb_index"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    use_reports: Mapped[int] = mapped_column(nullable=True)
    citation_frequency: Mapped[int] = mapped_column(nullable=True)
    informants_per_species: Mapped[int] = mapped_column(nullable=True)
    preparation_citations: Mapped[int] = mapped_column(nullable=True)
    use_value: Mapped[float] = mapped_column(nullable=True)
    relative_citation_frequency: Mapped[float] = mapped_column(nullable=True)
    relative_importance: Mapped[float] = mapped_column(nullable=True)
    fidelity_level: Mapped[float] = mapped_column(nullable=True)

    plant_specimen_id: Mapped[int] = mapped_column(
        ForeignKey("plant_specimen.id"), unique=True, nullable=True
    )
    plant_specimen = relationship("PlantSpecimen", back_populates="eb_index")

    def __repr__(self) -> str:
        return f"<EBIndex(id={self.id}, use_value={self.use_value})>"


class Species(Base):
    """
    Represents distinct plant species with their taxonomic classification.
    """

    __tablename__ = "species"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    scientific_name: Mapped[str] = mapped_column(String(512), nullable=True)
    english_name: Mapped[str] = mapped_column(String(512), nullable=True)
    species: Mapped[str] = mapped_column(String(512), nullable=True)
    family: Mapped[str] = mapped_column(String(512), nullable=True)
    genus: Mapped[str] = mapped_column(String(512), nullable=True)
    # Added for ingestor compatibility
    ontology_id: Mapped[str] = mapped_column(String(128), nullable=True)

    conservation_status_id: Mapped[int] = mapped_column(
        ForeignKey("conservation_status.id"), nullable=True
    )
    conservation_status = relationship("ConservationStatus", back_populates="species")

    habitats = relationship(
        "Habitat", secondary=species_habitat_association, back_populates="species"
    )
    plant_specimens = relationship("PlantSpecimen", back_populates="species")

    # If you still want direct region links, keep:
    regions = relationship("Region", secondary=species_region_association, back_populates="species")

    def __repr__(self) -> str:
        return f"<Species(id={self.id}, scientific_name='{self.scientific_name}')>"


class SpecimenPart(Base):
    """
    Catalogs the different physical parts of plants that are collected and used.
    """

    __tablename__ = "specimen_part"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    specimen_part: Mapped[str] = mapped_column(String(512), nullable=True)

    plant_specimens = relationship(
        "PlantSpecimen",
        secondary=plant_specimen_specimen_part_association,
        back_populates="specimen_parts",
    )

    def __repr__(self) -> str:
        return f"<SpecimenPart(id={self.id}, specimen_part='{self.specimen_part}')>"


class EthnicInfo(Base):
    """
    Stores cultural and linguistic information related to plant specimens.
    """

    __tablename__ = "ethnic_info"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    local_species_name: Mapped[str] = mapped_column(String(512), nullable=True)
    local_language: Mapped[str] = mapped_column(String(512), nullable=True)
    ethnic_group: Mapped[str] = mapped_column(String(512), nullable=True)

    plant_specimen_id: Mapped[int] = mapped_column(ForeignKey("plant_specimen.id"), nullable=True)
    plant_specimen = relationship("PlantSpecimen", back_populates="ethnic_infos")

    def __repr__(self) -> str:
        return f"<EthnicInfo(id={self.id}, local_species_name='{self.local_species_name}')>"


class TraditionalUsage(Base):
    """
    Documents the various traditional medicinal applications and uses.
    Now linked ONLY via PlantSpecimen through the new association table.
    """

    __tablename__ = "traditional_usage"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    usage_term: Mapped[str] = mapped_column(String(512), nullable=True)
    usage_category: Mapped[str] = mapped_column(String(512), nullable=True)
    usage_subcategory: Mapped[str] = mapped_column(String(512), nullable=True)
    # Added for ingestor compatibility
    ontology_id: Mapped[str] = mapped_column(String(128), nullable=True)

    usage_type_id: Mapped[int] = mapped_column(ForeignKey("usage_type.id"), nullable=True)
    usage_type = relationship("UsageType", back_populates="traditional_usages")

    # Linked via PlantSpecimen
    plant_specimens = relationship(
        "PlantSpecimen",
        secondary=plant_specimen_traditional_usage_association,
        back_populates="traditional_usages",
    )

    def __repr__(self) -> str:
        return f"<TraditionalUsage(id={self.id}, usage_term='{self.usage_term}')>"


class UsageType(Base):
    """
    Provides a standardized classification system for different types of uses.
    """

    __tablename__ = "usage_type"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    usage_type: Mapped[str] = mapped_column(String(512), nullable=True)

    traditional_usages = relationship("TraditionalUsage", back_populates="usage_type")

    def __repr__(self) -> str:
        return f"<UsageType(id={self.id}, usage_type='{self.usage_type}')>"


class AdverseEffect(Base):
    """
    Records known side effects of formulations.
    """

    __tablename__ = "adverse_effect"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    effect_term: Mapped[str] = mapped_column(String(512), nullable=True)
    effect_type: Mapped[str] = mapped_column(String(512), nullable=True)

    formulations = relationship(
        "Formulation",
        secondary=formulation_adverse_effect_association,
        back_populates="adverse_effects",
    )

    def __repr__(self) -> str:
        return f"<AdverseEffect(id={self.id}, effect_term='{self.effect_term}')>"


class PharmacologicalEffect(Base):
    """
    Therapeutic/medicinal effects observed in plant specimens.
    """

    __tablename__ = "pharmacological_effect"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    effect_type: Mapped[str] = mapped_column(String(512), nullable=True)
    description: Mapped[str] = mapped_column(String(512), nullable=True)

    plant_specimens = relationship(
        "PlantSpecimen",
        secondary=plant_specimen_pharmacological_effect_association,
        back_populates="pharmacological_effects",
    )

    def __repr__(self) -> str:
        return f"<PharmacologicalEffect(id={self.id}, effect_type='{self.effect_type}')>"


class ToxicologicalEffect(Base):
    """
    Known toxic effects associated with a plant specimen.
    """

    __tablename__ = "toxicological_effect"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    effect_type: Mapped[str] = mapped_column(String(512), nullable=True)
    description: Mapped[str] = mapped_column(String(512), nullable=True)

    plant_specimens = relationship(
        "PlantSpecimen",
        secondary=plant_specimen_toxicological_effect_association,
        back_populates="toxicological_effects",
    )

    def __repr__(self) -> str:
        return f"<ToxicologicalEffect(id={self.id}, effect_type='{self.effect_type}')>"


class Molecule(Base):
    """
    Documents molecular compounds found in plant specimens or used in formulations.
    """

    __tablename__ = "molecule"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    molecule_name: Mapped[str] = mapped_column(String(512), nullable=True)
    iupac_name: Mapped[str] = mapped_column(String(512), nullable=True)
    smiles: Mapped[str] = mapped_column(String(512), nullable=True)
    inchi: Mapped[str] = mapped_column(String(512), nullable=True)
    inchi_key: Mapped[str] = mapped_column(String(512), nullable=True)
    mol_formula: Mapped[str] = mapped_column(String(512), nullable=True)
    mol_weight: Mapped[float] = mapped_column(nullable=True)
    molecule_class: Mapped[str] = mapped_column(String(512), nullable=True)
    molecule_subclass: Mapped[str] = mapped_column(String(512), nullable=True)
    is_species_molecule: Mapped[bool] = mapped_column(nullable=True)
    is_formulation_molecule: Mapped[bool] = mapped_column(nullable=True)
    # Added for ingestor compatibility
    ontology_id: Mapped[str] = mapped_column(String(128), nullable=True)

    formulations = relationship(
        "Formulation", secondary=formulation_molecule_association, back_populates="molecules"
    )
    plant_specimens = relationship(
        "PlantSpecimen", secondary=plant_specimen_molecule_association, back_populates="molecules"
    )

    def __repr__(self) -> str:
        return f"<Molecule(id={self.id}, molecule_name='{self.molecule_name}')>"


class ModeOfPreparation(Base):
    """
    Documents the various methods used to prepare a plant or plant part.
    """

    __tablename__ = "mode_of_preparation"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    method: Mapped[str] = mapped_column(String(512), nullable=True)

    plant_specimens = relationship(
        "PlantSpecimen",
        secondary=plant_specimen_mode_of_preparation_association,
        back_populates="mode_of_preparations",
    )
    formulations = relationship("Formulation", back_populates="mode_of_preparation")

    def __repr__(self) -> str:
        return f"<ModeOfPreparation(id={self.id}, method='{self.method}')>"


class ModeOfAdministration(Base):
    """
    Methods by which a formulation is administered.
    """

    __tablename__ = "mode_of_administration"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    mode: Mapped[str] = mapped_column(String(512), nullable=True)

    formulations = relationship(
        "Formulation",
        secondary=formulation_mode_of_administration_association,
        back_populates="modes_of_administration",
    )

    def __repr__(self) -> str:
        return f"<ModeOfAdministration(id={self.id}, mode='{self.mode}')>"


class Reference(Base):
    """
    Stores bibliographic information for scientific literature and other sources.
    """

    __tablename__ = "reference"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    reference_text: Mapped[str] = mapped_column(String(512), nullable=True)
    title: Mapped[str] = mapped_column(String(512), nullable=True)
    doi: Mapped[str] = mapped_column(String(512), nullable=True)
    url: Mapped[str] = mapped_column(String(512), nullable=True)
    journal: Mapped[str] = mapped_column(String(512), nullable=True)
    authors: Mapped[str] = mapped_column(String(512), nullable=True)
    volume: Mapped[str] = mapped_column(String(512), nullable=True)
    issue: Mapped[str] = mapped_column(String(512), nullable=True)
    page: Mapped[str] = mapped_column(String(512), nullable=True)
    year: Mapped[int] = mapped_column(nullable=True)

    formulations = relationship("Formulation", back_populates="reference")

    def __repr__(self) -> str:
        return f"<Reference(id={self.id}, title='{self.title}')>"


class Formulation(Base):
    """
    Represents traditional medicine preparations that combine multiple plant specimens
    or ingredients in a particular way.
    """

    __tablename__ = "formulation"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    formulation_description: Mapped[str] = mapped_column(String(512), nullable=True)
    recipe_description: Mapped[str] = mapped_column(String(512), nullable=True)
    dosage_description: Mapped[str] = mapped_column(String(512), nullable=True)
    usage_description: Mapped[str] = mapped_column(String(512), nullable=True)
    adverse_effect_description: Mapped[str] = mapped_column(String(512), nullable=True)

    mode_of_preparation_id: Mapped[int] = mapped_column(
        ForeignKey("mode_of_preparation.id"), nullable=True
    )
    mode_of_preparation = relationship("ModeOfPreparation", back_populates="formulations")

    reference_id: Mapped[int] = mapped_column(ForeignKey("reference.id"), nullable=True)
    reference = relationship("Reference", back_populates="formulations")

    plant_specimens = relationship("PlantSpecimen", back_populates="formulation")

    modes_of_administration = relationship(
        "ModeOfAdministration",
        secondary=formulation_mode_of_administration_association,
        back_populates="formulations",
    )
    molecules = relationship(
        "Molecule", secondary=formulation_molecule_association, back_populates="formulations"
    )
    adverse_effects = relationship(
        "AdverseEffect",
        secondary=formulation_adverse_effect_association,
        back_populates="formulations",
    )
    regions = relationship(
        "Region", secondary=formulation_region_association, back_populates="formulations"
    )

    def __repr__(self) -> str:
        return f"<Formulation(id={self.id}, description='{self.formulation_description}')>"


class PlantSpecimen(Base):
    """
    Represents a specific physical specimen. Now also connects to TraditionalUsage
    via the plant_specimen_traditional_usage_association table, ensuring all usage
    context flows through the specimen.
    """

    __tablename__ = "plant_specimen"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    voucher_codes: Mapped[str] = mapped_column(String(512), nullable=True)
    herbarium_codes: Mapped[str] = mapped_column(String(512), nullable=True)

    species_id: Mapped[int] = mapped_column(ForeignKey("species.id"), nullable=True)
    formulation_id: Mapped[int] = mapped_column(ForeignKey("formulation.id"), nullable=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("region.id"), nullable=True)

    species = relationship("Species", back_populates="plant_specimens")
    formulation = relationship("Formulation", back_populates="plant_specimens")
    region = relationship("Region", back_populates="plant_specimens")

    eb_index = relationship("EBIndex", back_populates="plant_specimen", uselist=False)

    molecules = relationship(
        "Molecule", secondary=plant_specimen_molecule_association, back_populates="plant_specimens"
    )
    pharmacological_effects = relationship(
        "PharmacologicalEffect",
        secondary=plant_specimen_pharmacological_effect_association,
        back_populates="plant_specimens",
    )
    toxicological_effects = relationship(
        "ToxicologicalEffect",
        secondary=plant_specimen_toxicological_effect_association,
        back_populates="plant_specimens",
    )
    specimen_parts = relationship(
        "SpecimenPart",
        secondary=plant_specimen_specimen_part_association,
        back_populates="plant_specimens",
    )
    ethnic_infos = relationship("EthnicInfo", back_populates="plant_specimen")
    mode_of_preparations = relationship(
        "ModeOfPreparation",
        secondary=plant_specimen_mode_of_preparation_association,
        back_populates="plant_specimens",
    )

    # NEW: TraditionalUsage is exclusively linked through PlantSpecimen
    traditional_usages = relationship(
        "TraditionalUsage",
        secondary=plant_specimen_traditional_usage_association,
        back_populates="plant_specimens",
    )

    def __repr__(self) -> str:
        return f"<PlantSpecimen(id={self.id}, voucher_codes='{self.voucher_codes}')>"
