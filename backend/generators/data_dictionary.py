"""Data Dictionary Generator - Generate data model documentation.

Produces data dictionary with:
- Entity definitions
- Attributes
- Data types
- Constraints
- Relationships
"""

from dataclasses import dataclass, field
import structlog

logger = structlog.get_logger()


@dataclass
class Attribute:
    """Entity attribute."""

    name: str
    data_type: str
    nullable: bool
    description: str
    constraints: list[str]
    source: str  # Which obligation requires this


@dataclass
class Entity:
    """Data entity."""

    name: str
    description: str
    attributes: list[Attribute]
    primary_key: str
    foreign_keys: list[str]
    obligations: list[str]  # Related obligation IDs


@dataclass
class DataDictionaryResult:
    """Result of data dictionary generation."""

    entities: list[Entity]
    total_entities: int
    total_attributes: int


class DataDictionaryGenerator:
    """Generates data dictionary from obligations."""

    # System module to entity mapping
    ENTITY_MAP = {
        "contratos": "Contrato",
        "licitacoes": "Licitacao",
        "fiscalizacao": "Fiscalizacao",
        "cadastro_fornecedores": "Fornecedor",
        "penalidades": "Penalidade",
        "publicacao": "Publicacao",
        "pagamentos": "Pagamento",
        "recebimento": "Recebimento",
        "editais": "Edital",
        "termo_referencia": "TermoReferencia",
        "empenhos": "Empenho",
    }

    # Base attributes for each entity type
    BASE_ATTRIBUTES = {
        "Contrato": [
            Attribute("id", "UUID", False, "Identificador único", ["PRIMARY KEY"], "system"),
            Attribute("numero", "VARCHAR(50)", False, "Número do contrato", ["UNIQUE", "NOT NULL"], "system"),
            Attribute("objeto", "TEXT", False, "Objeto do contrato", ["NOT NULL"], "system"),
            Attribute("valor", "DECIMAL(15,2)", False, "Valor do contrato", ["NOT NULL", "CHECK > 0"], "system"),
            Attribute("data_inicio", "DATE", False, "Data de início", ["NOT NULL"], "system"),
            Attribute("data_fim", "DATE", True, "Data de término", [], "system"),
            Attribute("status", "VARCHAR(20)", False, "Status do contrato", ["NOT NULL"], "system"),
            Attribute("fornecedor_id", "UUID", False, "FK para Fornecedor", ["FOREIGN KEY"], "system"),
            Attribute("created_at", "TIMESTAMP", False, "Data de criação", ["NOT NULL", "DEFAULT NOW()"], "system"),
            Attribute("updated_at", "TIMESTAMP", False, "Data de atualização", ["NOT NULL"], "system"),
        ],
        "Licitacao": [
            Attribute("id", "UUID", False, "Identificador único", ["PRIMARY KEY"], "system"),
            Attribute("numero", "VARCHAR(50)", False, "Número da licitação", ["UNIQUE", "NOT NULL"], "system"),
            Attribute("modalidade", "VARCHAR(30)", False, "Modalidade licitatória", ["NOT NULL"], "system"),
            Attribute("objeto", "TEXT", False, "Objeto da licitação", ["NOT NULL"], "system"),
            Attribute("valor_estimado", "DECIMAL(15,2)", True, "Valor estimado", [], "system"),
            Attribute("data_abertura", "TIMESTAMP", False, "Data de abertura", ["NOT NULL"], "system"),
            Attribute("status", "VARCHAR(20)", False, "Status", ["NOT NULL"], "system"),
        ],
        "Fornecedor": [
            Attribute("id", "UUID", False, "Identificador único", ["PRIMARY KEY"], "system"),
            Attribute("cnpj", "VARCHAR(14)", False, "CNPJ do fornecedor", ["UNIQUE", "NOT NULL"], "system"),
            Attribute("razao_social", "VARCHAR(200)", False, "Razão social", ["NOT NULL"], "system"),
            Attribute("status", "VARCHAR(20)", False, "Status cadastral", ["NOT NULL"], "system"),
        ],
        "Fiscalizacao": [
            Attribute("id", "UUID", False, "Identificador único", ["PRIMARY KEY"], "system"),
            Attribute("contrato_id", "UUID", False, "FK para Contrato", ["FOREIGN KEY", "NOT NULL"], "system"),
            Attribute("fiscal_id", "UUID", False, "FK para Servidor", ["FOREIGN KEY", "NOT NULL"], "system"),
            Attribute("tipo_fiscal", "VARCHAR(20)", False, "Tipo de fiscal", ["NOT NULL"], "system"),
            Attribute("data_designacao", "DATE", False, "Data de designação", ["NOT NULL"], "system"),
        ],
    }

    def __init__(self):
        self._entities: dict[str, Entity] = {}

    def _get_or_create_entity(self, sistema: str) -> Entity:
        """Get or create entity for a system module."""
        entity_name = self.ENTITY_MAP.get(sistema.lower(), sistema.title())

        if entity_name not in self._entities:
            base_attrs = self.BASE_ATTRIBUTES.get(entity_name, [
                Attribute("id", "UUID", False, "Identificador único", ["PRIMARY KEY"], "system"),
                Attribute("descricao", "TEXT", True, "Descrição", [], "system"),
                Attribute("status", "VARCHAR(20)", False, "Status", ["NOT NULL"], "system"),
                Attribute("created_at", "TIMESTAMP", False, "Data criação", ["NOT NULL"], "system"),
            ])

            self._entities[entity_name] = Entity(
                name=entity_name,
                description=f"Entidade para {sistema}",
                attributes=base_attrs.copy(),
                primary_key="id",
                foreign_keys=[],
                obligations=[],
            )

        return self._entities[entity_name]

    def _add_obligation_attributes(self, entity: Entity, obligation: dict):
        """Add attributes based on obligation requirements."""
        tipo = obligation.get("tipo", "")
        obr_id = obligation.get("obrigacao_id", "")

        entity.obligations.append(obr_id)

        # Add compliance-related attributes
        if tipo == "VEDACAO":
            attr = Attribute(
                name=f"check_{obr_id.lower().replace('-', '_')}",
                data_type="BOOLEAN",
                nullable=False,
                description=f"Validação de conformidade com {obr_id}",
                constraints=["NOT NULL", "DEFAULT FALSE"],
                source=obr_id,
            )
            if attr.name not in [a.name for a in entity.attributes]:
                entity.attributes.append(attr)

        elif tipo == "AUTORIZACAO":
            attr = Attribute(
                name="autorizado_por",
                data_type="UUID",
                nullable=True,
                description="Servidor que autorizou",
                constraints=["FOREIGN KEY"],
                source=obr_id,
            )
            if attr.name not in [a.name for a in entity.attributes]:
                entity.attributes.append(attr)

            attr2 = Attribute(
                name="data_autorizacao",
                data_type="TIMESTAMP",
                nullable=True,
                description="Data da autorização",
                constraints=[],
                source=obr_id,
            )
            if attr2.name not in [a.name for a in entity.attributes]:
                entity.attributes.append(attr2)

    def generate(self, obligations: list[dict]) -> DataDictionaryResult:
        """Generate data dictionary from obligations."""
        self._entities = {}

        for obr in obligations:
            sistemas = obr.get("sistemas_afetados", [])
            for sistema in sistemas:
                entity = self._get_or_create_entity(sistema)
                self._add_obligation_attributes(entity, obr)

        entities = list(self._entities.values())
        total_attrs = sum(len(e.attributes) for e in entities)

        logger.info(
            "Data dictionary generated",
            entities=len(entities),
            attributes=total_attrs,
        )

        return DataDictionaryResult(
            entities=entities,
            total_entities=len(entities),
            total_attributes=total_attrs,
        )

    def to_markdown(self, result: DataDictionaryResult) -> str:
        """Convert to Markdown format."""
        lines = [
            "# Dicionário de Dados",
            "",
            "## Sumário",
            "",
            f"- **Total de Entidades:** {result.total_entities}",
            f"- **Total de Atributos:** {result.total_attributes}",
            "",
            "## Diagrama Entidade-Relacionamento",
            "",
            "![ERD - Entity Relationship Diagram](../docs/diagrams/erd-obligations.png)",
            "",
            "> **Fonte:** Gerado automaticamente a partir das obrigações extraídas da Lei 14.133/2021 e portarias CGE-PI.",
            "",
            "---",
            "",
            "### Entidades",
            "",
        ]

        for entity in result.entities:
            lines.append(f"- [{entity.name}](#{entity.name.lower()}) ({len(entity.attributes)} atributos)")

        lines.extend(["", "---", ""])

        for entity in result.entities:
            lines.extend([
                f"## {entity.name}",
                "",
                f"**Descrição:** {entity.description}",
                f"**Chave Primária:** {entity.primary_key}",
                f"**Obrigações Relacionadas:** {', '.join(entity.obligations[:5])}{'...' if len(entity.obligations) > 5 else ''}",
                "",
                "### Atributos",
                "",
                "| Atributo | Tipo | Nulo | Descrição | Restrições |",
                "|----------|------|------|-----------|------------|",
            ])

            for attr in entity.attributes:
                constraints = ", ".join(attr.constraints) if attr.constraints else "-"
                nullable = "Sim" if attr.nullable else "Não"
                lines.append(f"| {attr.name} | {attr.data_type} | {nullable} | {attr.description} | {constraints} |")

            lines.extend(["", "---", ""])

        return "\n".join(lines)

    def to_dict(self, result: DataDictionaryResult) -> dict:
        """Convert to dictionary."""
        return {
            "summary": {
                "total_entities": result.total_entities,
                "total_attributes": result.total_attributes,
            },
            "entities": [
                {
                    "name": e.name,
                    "description": e.description,
                    "primary_key": e.primary_key,
                    "foreign_keys": e.foreign_keys,
                    "obligations": e.obligations,
                    "attributes": [
                        {
                            "name": a.name,
                            "data_type": a.data_type,
                            "nullable": a.nullable,
                            "description": a.description,
                            "constraints": a.constraints,
                            "source": a.source,
                        }
                        for a in e.attributes
                    ],
                }
                for e in result.entities
            ],
        }
