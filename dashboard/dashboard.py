from collections import Counter
import re
import pandas as pd
import plotly.express as px
import requests
import streamlit as st

# ============================================================
# CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Support Vala Bleu",
    page_icon="🛠️",
    layout="wide"
)

FLASK_URL = "http://127.0.0.1:5000/tickets"
ERRORS_URL = "http://127.0.0.1:5000/errors"
NOTIFY_URL = "http://127.0.0.1:5000/notify_client"


# ============================================================
# STYLE
# ============================================================

st.markdown(
    """
    <style>
        .main-title {
            font-size: 2.2rem;
            font-weight: 700;
            margin-bottom: 0;
        }

        .subtitle {
            color: #777;
            font-size: 1rem;
            margin-bottom: 1.5rem;
        }

        div[data-testid="stMetric"] {
            border: 1px solid rgba(128,128,128,0.2);
            border-radius: 10px;
            padding: 12px;
            height: 100%;
        }

        div[data-testid="stMetricValue"],
        div[data-testid="stMetricValue"] > div,
        div[data-testid="stMetricValue"] span,
        div[data-testid="stMetricValue"] * {
            white-space: nowrap !important;
            word-break: keep-all !important;
            overflow: visible !important;
            font-size: 1.25rem !important;
            line-height: 1.2 !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)
# ============================================================
# CHARGEMENT DES TICKETS
# ============================================================
@st.cache_data(ttl=30)
def load_tickets():
    try:
        response = requests.get(FLASK_URL, timeout=10)
        response.raise_for_status()
        data = response.json()
        df = pd.DataFrame(data)
        if df.empty:
            return df
        required_columns = [
            "message_client",
            "reponse_ia",
            "categorie",
            "priorite",
            "date_creation",
            "statut",
            "email_client"
        ]
        for column in required_columns:
            if column not in df.columns:
                df[column] = None

        df["date_creation"] = pd.to_datetime(
            df["date_creation"],
            errors="coerce"
        )
        df["categorie"] = (
            df["categorie"]
            .fillna("Non catégorisé")
            .astype(str)
            .str.strip()
        )
        df["priorite"] = (
            df["priorite"]
            .fillna("Non définie")
            .astype(str)
            .str.strip()
        )
        df["statut"] = (
            df["statut"]
            .fillna("nouveau")
            .astype(str)
            .str.strip()
            .str.lower()
        )
        df["message_client"] = (
            df["message_client"]
            .fillna("")
            .astype(str)
        )
        df["reponse_ia"] = (
            df["reponse_ia"]
            .fillna("")
            .astype(str)
        )
        df["email_client"] = (
            df["email_client"]
            .fillna("")
            .astype(str)
        )
        df["jour"] = df["date_creation"].dt.date
        df["heure"] = df["date_creation"].dt.hour
        df["jour_semaine"] = df["date_creation"].dt.day_name()
        return df
    except requests.exceptions.ConnectionError:
        st.error(
            "❌ Impossible de contacter Flask. "
            "Vérifiez que votre serveur Flask est démarré."
        )
        return pd.DataFrame()
    except requests.exceptions.RequestException as e:
        st.error(
            f"❌ Erreur lors de la récupération des tickets : {e}"
        )
        return pd.DataFrame()
    except Exception as e:
        st.error(
            f"❌ Erreur inattendue : {e}"
        )
        return pd.DataFrame()

# ============================================================
# CHARGEMENT DES ERREURS SYSTEME
# ============================================================

@st.cache_data(ttl=30)
def load_errors():
    try:
        response = requests.get(
            ERRORS_URL,
            timeout=10
        )
        response.raise_for_status()

        df_err = pd.DataFrame(
            response.json()
        )
        if not df_err.empty:
            df_err["date_erreur"] = pd.to_datetime(
                df_err["date_erreur"],
                errors="coerce"
            )
        return df_err
    except requests.exceptions.RequestException:
        return pd.DataFrame()

# ============================================================
# CHARGEMENT DES DONNEES
# ============================================================

df = load_tickets()
df_errors = load_errors()

# ============================================================
# HEADER
# ============================================================
col_title, col_refresh = st.columns([6, 1])

with col_title:
    st.markdown(
        '<div class="main-title">🛠️ Support Client — Vala Bleu</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="subtitle">'
        "Dashboard analytique de l'assistant IA de support"
        "</div>",
        unsafe_allow_html=True
    )
with col_refresh:
    if st.button(
        "🔄 Rafraîchir",
        use_container_width=True
    ):
        st.cache_data.clear()
        st.rerun()

# ============================================================
# VERIFICATION
# ============================================================

if df.empty:
    st.warning(
        "📭 Aucun ticket trouvé pour le moment."
    )
    st.stop()

# ============================================================
# FILTRES
# ============================================================

st.sidebar.header("🔍 Filtres")
categories = sorted(
    df["categorie"]
    .dropna()
    .unique()
    .tolist()
)
categorie_choisie = st.sidebar.selectbox(
    "Catégorie",
    ["Toutes"] + categories
)

priorites = sorted(
    df["priorite"]
    .dropna()
    .unique()
    .tolist()
)
priorite_choisie = st.sidebar.selectbox(
    "Priorité",
    ["Toutes"] + priorites
)
statuts = sorted(
    df["statut"]
    .dropna()
    .unique()
    .tolist()
)
statut_choisi = st.sidebar.selectbox(
    "Statut",
    ["Tous"] + statuts,
    format_func=lambda x: x.replace("_", " ")
)
recherche = st.sidebar.text_input(
    "🔎 Rechercher dans les messages"
)
# ============================================================
# APPLICATION DES FILTRES
# ============================================================
df_filtre = df.copy()
if categorie_choisie != "Toutes":
    df_filtre = df_filtre[
        df_filtre["categorie"] == categorie_choisie
    ]
if priorite_choisie != "Toutes":
    df_filtre = df_filtre[
        df_filtre["priorite"] == priorite_choisie
    ]
if statut_choisi != "Tous":
    df_filtre = df_filtre[
        df_filtre["statut"] == statut_choisi
    ]
if recherche:
    df_filtre = df_filtre[
        df_filtre["message_client"].str.contains(
            recherche,
            case=False,
            na=False,
            regex=False
        )
    ]
st.sidebar.divider()
st.sidebar.metric(
    "🎫 Tickets affichés",
    len(df_filtre)
)
# ============================================================
# METRIQUES
# ============================================================
total = len(df_filtre)
haute = len(
    df_filtre[
        df_filtre["priorite"].str.lower() == "haute"
    ]
)
moyenne = len(
    df_filtre[
        df_filtre["priorite"].str.lower() == "moyenne"
    ]
)
basse = len(
    df_filtre[
        df_filtre["priorite"].str.lower() == "basse"
    ]
)
non_resolus = len(
    df_filtre[
        df_filtre["statut"] != "resolu"
    ]
)
cat_dominante = (
    df_filtre["categorie"]
    .mode()
    .iloc[0]
    if not df_filtre.empty
    else "-"
)
col1, col2, col3, col4, col5, col6 = st.columns(6)
col1.metric("🎫 Total tickets", total)
col2.metric(
    "🔴 Priorité haute",
    haute
)
col3.metric(
    "🟠 Priorité moyenne",
    moyenne
)
col4.metric(
    "🟢 Priorité basse",
    basse
)
col5.metric(
    "⏳ Non résolus",
    non_resolus
)
col6.metric(
    "🏆 Catégorie dominante",
    cat_dominante
)
st.divider()

# ============================================================
# TABS
# ============================================================
(
    tab_overview,
    tab_trends,
    tab_content,
    tab_table,
    tab_monitoring
) = st.tabs([

    "📊 Vue d'ensemble",
    "📈 Tendances",
    "🔤 Analyse du contenu",
    "📋 Tickets détaillés",
    "🚨 Monitoring"

])

# ============================================================
# TAB 1 : VUE D'ENSEMBLE
# ============================================================

with tab_overview:
    if df_filtre.empty:
        st.info(
            "Aucun ticket ne correspond aux filtres sélectionnés."
        )
    else:
        col_a, col_b = st.columns(2)
        with col_a:
            cat_counts = (
                df_filtre["categorie"]
                .value_counts()
                .reset_index()
            )
            cat_counts.columns = [
                "categorie",
                "nombre"
            ]
            fig_cat = px.pie(
                cat_counts,
                names="categorie",
                values="nombre",
                title="Répartition par catégorie",
                hole=0.45
            )
            fig_cat.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(
                fig_cat,
                use_container_width=True
            )
        with col_b:
            prio_counts = (
                df_filtre["priorite"]
                .value_counts()
                .reset_index()
            )
            prio_counts.columns = [
                "priorite",
                "nombre"
            ]
            fig_prio = px.bar(
                prio_counts,
                x="priorite",
                y="nombre",
                title="Répartition par priorité",
                text="nombre"
            )
            fig_prio.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(
                fig_prio,
                use_container_width=True
            )
        col_e, col_f = st.columns(2)
        with col_e:
            statut_counts = (
                df_filtre["statut"]
                .value_counts()
                .reset_index()
            )
            statut_counts.columns = [
                "statut",
                "nombre"
            ]
            statut_counts["statut_affichage"] = (
                statut_counts["statut"]
                .str.replace("_", " ")
            )
            fig_statut = px.bar(
                statut_counts,
                x="statut_affichage",
                y="nombre",
                title="Répartition par statut",
                text="nombre",
                color="statut"
            )
            fig_statut.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(
                fig_statut,
                use_container_width=True
            )
        with col_f:
            croisement = pd.crosstab(
                df_filtre["categorie"],
                df_filtre["priorite"]
            )
            if not croisement.empty:
                fig_heatmap = px.imshow(
                    croisement,
                    text_auto=True,
                    title="Croisement Catégorie × Priorité"
                )
                fig_heatmap.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)"
                )
                st.plotly_chart(
                    fig_heatmap,
                    use_container_width=True
                )

# ============================================================
# TAB 2 : TENDANCES
# ============================================================

with tab_trends:
    if df_filtre.empty:
        st.info(
            "Aucune donnée disponible pour les tendances."
        )
    else:
        evolution = (
            df_filtre
            .dropna(
                subset=["jour"]
            )
            .groupby("jour")
            .size()
            .reset_index(
                name="nombre_tickets"
            )
        )
        fig_evolution = px.area(
            evolution,
            x="jour",
            y="nombre_tickets",
            title="📈 Évolution des tickets par jour"
        )
        fig_evolution.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(
            fig_evolution,
            use_container_width=True
        )
        col_c, col_d = st.columns(2)
        with col_c:
            par_heure = (
                df_filtre
                .dropna(
                    subset=["heure"]
                )
                .groupby("heure")
                .size()
                .reset_index(
                    name="nombre"
                )
            )
            fig_heure = px.bar(
                par_heure,
                x="heure",
                y="nombre",
                title="🕐 Tickets par heure"
            )
            fig_heure.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(
                fig_heure,
                use_container_width=True
            )
        with col_d:
            evolution_cat = (
                df_filtre
                .dropna(
                    subset=["jour"]
                )
                .groupby([
                    "jour",
                    "categorie"
                ])
                .size()
                .reset_index(
                    name="nombre"
                )
            )
            fig_stack = px.bar(
                evolution_cat,
                x="jour",
                y="nombre",
                color="categorie",
                title="📊 Évolution par catégorie",
                barmode="stack"
            )
            fig_stack.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(
                fig_stack,
                use_container_width=True
            )

# ============================================================
# TAB 3 : ANALYSE DU CONTENU
# ============================================================

with tab_content:
    st.subheader(
        "🔤 Mots les plus fréquents dans les messages clients"
    )
    stopwords = {
        "avec", "alors", "après", "aussi",
        "dans", "pour", "sans", "mais",
        "plus", "moins", "être", "avoir",
        "faire", "vous", "nous", "votre",
        "notre", "leur", "leurs", "elle",
        "elles", "ils", "sont", "cette",
        "cela", "comme", "tout", "tous",
        "très", "une", "des", "les",
        "aux", "sur", "par", "pas",
        "que", "qui", "quoi", "est",
        "mon", "ma", "mes", "le",
        "la", "du", "de", "un",
        "et", "je", "me", "en",
        "ce", "se"
    }
    tous_mots = " ".join(
        df_filtre["message_client"]
        .dropna()
        .astype(str)
    ).lower()
    mots = re.findall(
        r"\b[a-zàâäéèêëïîôöùûüç]{4,}\b",
        tous_mots
    )
    mots_filtres = [
        mot
        for mot in mots
        if mot not in stopwords
    ]
    top_mots = pd.DataFrame(
        Counter(
            mots_filtres
        ).most_common(15),
        columns=[
            "mot",
            "occurrences"
        ]
    )
    if not top_mots.empty:
        fig_mots = px.bar(
            top_mots,
            x="occurrences",
            y="mot",
            orientation="h",
            title="🔎 Top 15 des mots-clés"
        )
        fig_mots.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis={
                "categoryorder": "total ascending"
            }
        )
        st.plotly_chart(
            fig_mots,
            use_container_width=True
        )
    else:
        st.info(
            "Pas assez de texte pour effectuer l'analyse."
        )
    st.subheader(
        "🎫 Derniers tickets"
    )
    derniers = (
        df_filtre
        .sort_values(
            "date_creation",
            ascending=False
        )
        .head(5)
    )
    for _, row in derniers.iterrows():
        date_affichee = (
            row["date_creation"]
            .strftime("%d/%m/%Y %H:%M")
            if pd.notna(
                row["date_creation"]
            )
            else "Date inconnue"
        )
        statut_affiche = str(
            row["statut"]
        ).replace(
            "_",
            " "
        )
        with st.expander(
            f"{date_affichee} — "
            f"{row['categorie']} "
            f"({row['priorite']}) — "
            f"{statut_affiche}"
        ):
            st.markdown(
                f"**👤 Client :** "
                f"{row['message_client']}"
            )
            if row["email_client"]:
                st.markdown(
                    f"**📧 Email client :** "
                    f"`{row['email_client']}`"
                )
            st.markdown(
                f"**🤖 Réponse IA :** "
                f"{row['reponse_ia']}"
            )
# ============================================================
# TAB 4 : TICKETS DETAILLES
# ============================================================

with tab_table:
    st.subheader(
        f"📋 {len(df_filtre)} ticket(s)"
    )
    sous_tab_liste, sous_tab_tableau = st.tabs([
        "🗂️ Vue action",
        "🧾 Vue tableau"
    ])
    STATUTS_POSSIBLES = [
        "nouveau",
        "en_cours",
        "resolu"
    ]

    # --------------------------------------------------------
    # VUE ACTION
    # --------------------------------------------------------

    with sous_tab_liste:
        if df_filtre.empty:
            st.info(
                "Aucun ticket ne correspond aux filtres sélectionnés."
            )
        else:
            tickets_tries = df_filtre.sort_values(
                "date_creation",
                ascending=False
            )
            for _, row in tickets_tries.iterrows():
                col_info, col_action = st.columns([4, 2])
                date_affichee = (
                    row["date_creation"]
                    .strftime(
                        "%d/%m/%Y %H:%M"
                    )
                    if pd.notna(
                        row["date_creation"]
                    )
                    else "Date inconnue"
                )

                # ==============================
                # INFORMATIONS DU TICKET
                # ==============================

                with col_info:
                    statut_affichage = str(
                        row["statut"]
                    ).replace(
                        "_",
                        " "
                    )
                    st.markdown(
                        f"**#{row['id']}** — "
                        f"{date_affichee} — "
                        f"*{row['categorie']}* — "
                        f"**{row['priorite']}** — "
                        f"Statut actuel : "
                        f"`{statut_affichage}`"
                    )
                    with st.expander(
                        "Voir le détail"
                    ):
                        st.markdown(
                            f"**👤 Client :** "
                            f"{row['message_client']}"
                        )
                        if row["email_client"]:
                            st.markdown(
                                f"**📧 Email :** "
                                f"`{row['email_client']}`"
                            )
                        st.markdown(
                            f"**🤖 Réponse IA :** "
                            f"{row['reponse_ia']}"
                        )

                # ==============================
                # ACTIONS
                # ==============================

                with col_action:
                    statut_actuel = (
                        row["statut"]
                        if row["statut"]
                        in STATUTS_POSSIBLES
                        else "nouveau"
                    )
                    nouveau_statut = st.selectbox(
                        "Changer statut",
                        STATUTS_POSSIBLES,
                        index=STATUTS_POSSIBLES.index(
                            statut_actuel
                        ),
                        key=f"statut_{row['id']}",
                        label_visibility="collapsed",
                        format_func=lambda x:
                            x.replace("_", " ")
                    )

                    # ==================================
                    # CHANGER LE STATUT MANUELLEMENT
                    # ==================================

                    if nouveau_statut != row["statut"]:
                        try:
                            response = requests.put(
                                f"{FLASK_URL}/"
                                f"{int(row['id'])}",
                                json={
                                    "statut":
                                    nouveau_statut
                                },
                                timeout=10
                            )
                            if response.status_code == 200:
                                st.success(
                                    "✅ Statut mis à jour."
                                )
                                st.cache_data.clear()
                                st.rerun()
                            else:
                                st.error(
                                    f"❌ Échec de la mise à jour "
                                    f"(code {response.status_code})"
                                )
                        except requests.exceptions.RequestException as e:
                            st.error(
                                f"❌ Erreur : {e}"
                            )

                    # ==================================
                    # RESOUDRE ET NOTIFIER LE CLIENT
                    # ==================================

                    if (
                        row["email_client"]
                        and
                        row["statut"] != "resolu"
                    ):
                        if st.button(
                            "📧 Résoudre & Notifier le client",
                            key=f"btn_notify_{row['id']}",
                            use_container_width=True
                        ):
                            try:
                                update_res = requests.put(
                                    f"{FLASK_URL}/"
                                    f"{int(row['id'])}",
                                    json={
                                        "statut": "resolu"
                                    },
                                    timeout=10
                                )
                                if update_res.status_code != 200:
                                    st.error(
                                        "❌ Impossible de "
                                        "mettre le ticket à résolu."
                                    )
                                else:
                                    # 2. ENVOYER LA NOTIFICATION
                                    notify_res = requests.post(
                                        NOTIFY_URL,
                                        json={
                                            "ticket_id":
                                            int(row["id"])
                                        },
                                        timeout=10
                                    )
                                    if notify_res.status_code in [
                                        200,
                                        201
                                    ]:
                                        st.success(
                                            "✅ Ticket résolu et "
                                            "notification envoyée "
                                            "au client !"
                                        )
                                    else:
                                        try:
                                            error_message = (
                                                notify_res
                                                .json()
                                                .get(
                                                    "error",
                                                    "Échec de la notification"
                                                )
                                            )
                                        except ValueError:
                                            error_message = (
                                                "Échec de la notification"
                                            )
                                        st.warning(
                                            f"⚠️ Ticket résolu, "
                                            f"mais la notification "
                                            f"a échoué : "
                                            f"{error_message}"
                                        )
                                    # 3. RAFRAICHIR
                                    st.cache_data.clear()
                                    st.rerun()
                            except requests.exceptions.RequestException as e:
                                st.error(
                                    f"❌ Erreur lors de l'appel "
                                    f"à Flask : {e}"
                                )
                st.divider()
    # --------------------------------------------------------
    # VUE TABLEAU
    # --------------------------------------------------------
    with sous_tab_tableau:
        colonnes = [
            "id",
            "date_creation",
            "message_client",
            "email_client",
            "reponse_ia",
            "categorie",
            "priorite",
            "statut"
        ]
        tableau = (
            df_filtre[colonnes]
            .sort_values(
                "date_creation",
                ascending=False
            )
            .copy()
        )
        tableau["statut"] = (
            tableau["statut"]
            .astype(str)
            .str.replace(
                "_",
                " ",
                regex=False
            )
        )
        st.dataframe(
            tableau,
            use_container_width=True,
            hide_index=True,
            column_config={
                "id":
                st.column_config.NumberColumn(
                    "ID"
                ),
                "date_creation":
                st.column_config.DatetimeColumn(
                    "Date",
                    format="DD/MM/YYYY HH:mm"
                ),
                "message_client":
                st.column_config.TextColumn(
                    "Message client",
                    width="large"
                ),
                "email_client":
                st.column_config.TextColumn(
                    "Email client"
                ),
                "reponse_ia":
                st.column_config.TextColumn(
                    "Réponse IA",
                    width="large"
                ),
                "categorie":
                st.column_config.TextColumn(
                    "Catégorie"
                ),
                "priorite":
                st.column_config.TextColumn(
                    "Priorité"
                ),
                "statut":
                st.column_config.TextColumn(
                    "Statut"
                )
            }
        )
        csv = (
            tableau
            .to_csv(
                index=False
            )
            .encode(
                "utf-8-sig"
            )
        )
        st.download_button(
            label="⬇️ Télécharger les tickets en CSV",
            data=csv,
            file_name="tickets_export.csv",
            mime="text/csv"
        )
# ============================================================
# TAB 5 : MONITORING
# ============================================================
with tab_monitoring:
    st.subheader(
        "🚨 Historique des incidents système"
    )
    if df_errors.empty:
        st.success(
            "✅ Aucune erreur enregistrée. "
            "Le système fonctionne normalement."
        )
    else:
        col_m1, col_m2, col_m3 = st.columns(3)
        col_m1.metric(
            "Total incidents",
            len(df_errors)
        )
        derniere_erreur = (
            df_errors["date_erreur"].max()
        )
        col_m2.metric(
            "Dernier incident",
            derniere_erreur.strftime(
                "%d/%m/%Y %H:%M"
            )
            if pd.notna(
                derniere_erreur
            )
            else "-"
        )
        workflow_frequent = (
            df_errors["workflow"]
            .mode()
            .iloc[0]
            if not df_errors.empty
            else "-"
        )
        col_m3.metric(
            "Workflow le + touché",
            workflow_frequent
        )
        st.divider()
        col_n1, col_n2 = st.columns(2)
        with col_n1:
            err_par_node = (
                df_errors["node"]
                .value_counts()
                .reset_index()
            )
            err_par_node.columns = [
                "node",
                "nombre"
            ]
            fig_err_node = px.bar(
                err_par_node,
                x="node",
                y="nombre",
                title="Erreurs par node"
            )
            fig_err_node.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(
                fig_err_node,
                use_container_width=True
            )
        with col_n2:
            df_errors_valides = (
                df_errors
                .dropna(
                    subset=["date_erreur"]
                )
                .copy()
            )
            df_errors_valides["jour"] = (
                df_errors_valides["date_erreur"]
                .dt.date
            )
            err_par_jour = (
                df_errors_valides
                .groupby("jour")
                .size()
                .reset_index(
                    name="nombre"
                )
            )
            fig_err_jour = px.bar(
                err_par_jour,
                x="jour",
                y="nombre",
                title="Erreurs par jour"
            )
            fig_err_jour.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(
                fig_err_jour,
                use_container_width=True
            )
        st.subheader(
            "Détail des incidents"
        )
        st.dataframe(
            df_errors[
                [
                    "date_erreur",
                    "workflow",
                    "node",
                    "message_erreur"
                ]
            ]
            .sort_values(
                "date_erreur",
                ascending=False
            ),
            use_container_width=True,
            hide_index=True
        )