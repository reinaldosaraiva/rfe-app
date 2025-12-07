"""Streamlit Dashboard for RFE - Regulatory Feature Extractor."""

import json
from pathlib import Path

import streamlit as st
import pandas as pd

# Page config
st.set_page_config(
    page_title="RFE Dashboard",
    page_icon="📋",
    layout="wide",
)

DATA_DIR = Path(__file__).parent.parent.parent / "data"


@st.cache_data
def load_obligations():
    """Load obligations from JSON."""
    path = DATA_DIR / "obligations_opus_hyde_deduplicated.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return []


@st.cache_data
def load_validation_report():
    """Load validation report."""
    path = DATA_DIR / "validation_report.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return None


@st.cache_data
def load_gap_report():
    """Load gap analysis report."""
    path = DATA_DIR / "gap_analysis_report.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return None


@st.cache_data
def load_stories():
    """Load user stories."""
    path = DATA_DIR / "user_stories.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return None


def main():
    """Main dashboard."""
    st.title("📋 RFE - Regulatory Feature Extractor")
    st.markdown("Dashboard para análise de obrigações legais extraídas da Lei 14.133/2021")

    # Load data
    obligations = load_obligations()
    validation = load_validation_report()
    gap_report = load_gap_report()
    stories = load_stories()

    if not obligations:
        st.error("Nenhuma obrigação encontrada. Execute a extração primeiro.")
        st.code("uv run python scripts/extract_with_hyde.py")
        return

    # Sidebar filters
    st.sidebar.header("Filtros")

    # Filter by type
    types = list(set(o.get("tipo", "?") for o in obligations))
    selected_types = st.sidebar.multiselect("Tipo", types, default=types)

    # Filter by priority
    priorities = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    selected_priorities = st.sidebar.multiselect("Prioridade", priorities, default=priorities)

    # Filter by source
    sources = list(set(o.get("fonte_doc", "?") for o in obligations))
    selected_sources = st.sidebar.multiselect("Fonte", sources, default=sources)

    # Apply filters
    filtered = [
        o for o in obligations
        if o.get("tipo") in selected_types
        and o.get("prioridade") in selected_priorities
        and o.get("fonte_doc") in selected_sources
    ]

    # Tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Overview",
        "📋 Obrigações",
        "✅ Validação",
        "🔍 Gap Analysis",
        "📝 User Stories",
    ])

    with tab1:
        st.header("Overview")

        # Metrics row
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Total Obrigações", len(obligations))

        with col2:
            critical = sum(1 for o in obligations if o.get("prioridade") == "CRITICAL")
            st.metric("Críticas", critical)

        with col3:
            avg_conf = sum(o.get("confianca", 0) for o in obligations) / len(obligations)
            st.metric("Confiança Média", f"{avg_conf:.2%}")

        with col4:
            if stories:
                st.metric("User Stories", stories["summary"]["total_stories"])

        st.divider()

        # Charts
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Por Tipo")
            type_counts = pd.DataFrame([
                {"Tipo": o.get("tipo", "?"), "Count": 1}
                for o in obligations
            ]).groupby("Tipo").count().reset_index()
            st.bar_chart(type_counts.set_index("Tipo"))

        with col2:
            st.subheader("Por Prioridade")
            prio_counts = pd.DataFrame([
                {"Prioridade": o.get("prioridade", "?"), "Count": 1}
                for o in obligations
            ]).groupby("Prioridade").count().reset_index()
            st.bar_chart(prio_counts.set_index("Prioridade"))

        st.divider()

        # Source distribution
        st.subheader("Por Fonte Legal")
        source_counts = pd.DataFrame([
            {"Fonte": o.get("fonte_doc", "?"), "Count": 1}
            for o in obligations
        ]).groupby("Fonte").count().reset_index()
        st.bar_chart(source_counts.set_index("Fonte"))

    with tab2:
        st.header(f"Obrigações ({len(filtered)} de {len(obligations)})")

        # Search
        search = st.text_input("🔍 Buscar", placeholder="Digite para filtrar...")

        if search:
            filtered = [
                o for o in filtered
                if search.lower() in o.get("descricao", "").lower()
                or search.lower() in o.get("titulo", "").lower()
                or search.lower() in o.get("artigo_referencia", "").lower()
            ]

        # Display obligations
        for obr in filtered[:50]:  # Limit to 50 for performance
            with st.expander(f"**{obr.get('obrigacao_id')}** - {obr.get('tipo')} ({obr.get('prioridade')})"):
                st.markdown(f"**Descrição:** {obr.get('descricao')}")
                st.markdown(f"**Artigo:** {obr.get('artigo_referencia')}")
                st.markdown(f"**Fonte:** {obr.get('fonte_doc')}")
                st.markdown(f"**Confiança:** {obr.get('confianca', 0):.2%}")

                sistemas = obr.get("sistemas_afetados", [])
                if sistemas:
                    st.markdown(f"**Sistemas:** {', '.join(sistemas)}")

                if obr.get("prazo"):
                    st.markdown(f"**Prazo:** {obr.get('prazo')}")

                if obr.get("penalidade"):
                    st.markdown(f"**Penalidade:** {obr.get('penalidade')}")

        if len(filtered) > 50:
            st.info(f"Mostrando 50 de {len(filtered)} resultados")

    with tab3:
        st.header("Validação L-MARS")

        if validation:
            summary = validation["summary"]

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Válidas", summary["valid"], delta=f"{summary['valid_pct']:.0f}%")
            with col2:
                st.metric("Revisão", summary["needs_review"])
            with col3:
                st.metric("Inválidas", summary["invalid"])
            with col4:
                st.metric("Score Médio", f"{summary['avg_score']:.2f}")

            st.divider()

            st.subheader("Distribuição de Scores")
            scores = validation["score_distribution"]
            score_df = pd.DataFrame([
                {"Critério": k.replace("_", " ").title(), "Score": v}
                for k, v in scores.items()
            ])
            st.bar_chart(score_df.set_index("Critério"))

            st.divider()

            # Show issues
            st.subheader("Obrigações com Issues")
            for result in validation["results"]:
                if result["issues"]:
                    with st.expander(f"**{result['obligation_id']}** - {result['status']}"):
                        st.markdown(f"**Score:** {result['overall_score']:.2f}")
                        st.markdown("**Issues:**")
                        for issue in result["issues"]:
                            st.markdown(f"- {issue}")
                        if result["suggestions"]:
                            st.markdown("**Sugestões:**")
                            for sug in result["suggestions"]:
                                st.markdown(f"- {sug}")
        else:
            st.warning("Relatório de validação não encontrado. Execute o pipeline completo.")
            st.code("uv run python scripts/run_full_pipeline.py")

    with tab4:
        st.header("Gap Analysis")

        if gap_report:
            summary = gap_report["summary"]

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Cobertas", summary["covered"])
            with col2:
                st.metric("Parciais", summary["partial"])
            with col3:
                st.metric("Gaps", summary["gaps"])
            with col4:
                st.metric("Cobertura", f"{summary['coverage_pct']:.1f}%")

            st.divider()

            # Gap by priority
            if summary["priority_gaps"]:
                st.subheader("Gaps por Prioridade")
                gap_df = pd.DataFrame([
                    {"Prioridade": k, "Gaps": v}
                    for k, v in summary["priority_gaps"].items()
                ])
                st.bar_chart(gap_df.set_index("Prioridade"))

            st.divider()

            # Show gaps
            st.subheader("Detalhamento dos Gaps")
            gaps = [r for r in gap_report["results"] if r["status"] == "gap"]
            for gap in gaps[:20]:
                with st.expander(f"**{gap['obligation_id']}** - {gap['priority']}"):
                    st.markdown(f"**Descrição:** {gap['obligation_desc']}")
                    st.markdown(f"**Gap:** {gap['gap_description']}")
                    st.markdown(f"**Recomendação:** {gap['recommendation']}")
                    st.markdown(f"**Esforço:** {gap['effort_estimate']}")
        else:
            st.warning("Relatório de gap analysis não encontrado. Execute o pipeline completo.")
            st.code("uv run python scripts/run_full_pipeline.py")

    with tab5:
        st.header("User Stories")

        if stories:
            summary = stories["summary"]

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Stories", summary["total_stories"])
            with col2:
                st.metric("Story Points", summary["total_story_points"])
            with col3:
                epics = len(summary["by_epic"])
                st.metric("Epics", epics)

            st.divider()

            # By epic
            st.subheader("Stories por Epic")
            epic_df = pd.DataFrame([
                {"Epic": k, "Count": v}
                for k, v in summary["by_epic"].items()
            ])
            st.bar_chart(epic_df.set_index("Epic"))

            st.divider()

            # Filter by epic
            epics = list(summary["by_epic"].keys())
            selected_epic = st.selectbox("Filtrar por Epic", ["Todos"] + epics)

            # Show stories
            story_list = stories["stories"]
            if selected_epic != "Todos":
                story_list = [s for s in story_list if s["epic"] == selected_epic]

            for story in story_list[:20]:
                with st.expander(f"**{story['story_id']}** - {story['title'][:50]}..."):
                    st.markdown(f"**Epic:** {story['epic']}")
                    st.markdown(f"**Prioridade:** {story['priority']} | **Points:** {story['story_points']}")
                    st.markdown("---")
                    st.markdown(f"**Como** {story['as_a']},")
                    st.markdown(f"**Eu quero** {story['i_want']},")
                    st.markdown(f"**Para que** {story['so_that']}.")
                    st.markdown("---")
                    st.markdown("**Critérios de Aceite:**")
                    for ac in story["acceptance_criteria"]:
                        st.markdown(f"- {ac}")
                    st.markdown(f"**Labels:** {', '.join(story['labels'])}")

            if len(story_list) > 20:
                st.info(f"Mostrando 20 de {len(story_list)} stories")

            st.divider()

            # Download
            st.download_button(
                "📥 Download Stories (Markdown)",
                open(DATA_DIR / "user_stories.md").read() if (DATA_DIR / "user_stories.md").exists() else "",
                "user_stories.md",
                "text/markdown",
            )
        else:
            st.warning("User stories não encontradas. Execute o pipeline completo.")
            st.code("uv run python scripts/run_full_pipeline.py")


if __name__ == "__main__":
    main()
