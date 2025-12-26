"""
Streamlit UI for Compliance Impact Agent.
Interactive dashboard for monitoring policy changes and compliance impacts.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.database import DatabaseHandler
from src.rag_engine import RAGEngine

# Page config
st.set_page_config(
    page_title="Compliance Impact Agent",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .impact-critical {
        color: #d32f2f;
        font-weight: bold;
    }
    .impact-high {
        color: #f57c00;
        font-weight: bold;
    }
    .impact-medium {
        color: #fbc02d;
        font-weight: bold;
    }
    .impact-low {
        color: #388e3c;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Initialize database and RAG engine
@st.cache_resource
def init_services():
    db = DatabaseHandler()
    rag = RAGEngine()
    return db, rag

db, rag_engine = init_services()


def main():
    """Main Streamlit app."""
    
    # Sidebar
    with st.sidebar:
        st.image("https://via.placeholder.com/150x50/1f77b4/ffffff?text=Compliance+Agent", 
                use_container_width=True)
        st.markdown("---")
        
        page = st.radio(
            "Navigation",
            ["📊 Dashboard", "📄 Documents", "🔍 Changes", "⚠️ Impacts", "👥 Stakeholders", "🔎 Search"],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        st.markdown("### ⚙️ Settings")
        auto_refresh = st.checkbox("Auto-refresh", value=False)
        if auto_refresh:
            refresh_interval = st.slider("Refresh interval (seconds)", 10, 300, 60)
        
        st.markdown("---")
        st.markdown("### 📊 System Status")
        
        try:
            stats = db.get_dashboard_stats()
            st.metric("Total Documents", stats.get('total_documents', 0))
            st.metric("Recent Changes", stats.get('recent_changes', 0))
            st.metric("Critical Impacts", stats.get('critical_impacts', 0))
        except Exception as e:
            st.error(f"Error loading stats: {e}")
    
    # Main content
    if page == "📊 Dashboard":
        show_dashboard()
    elif page == "📄 Documents":
        show_documents()
    elif page == "🔍 Changes":
        show_changes()
    elif page == "⚠️ Impacts":
        show_impacts()
    elif page == "👥 Stakeholders":
        show_stakeholders()
    elif page == "🔎 Search":
        show_search()


def show_dashboard():
    """Dashboard page with overview metrics and charts."""
    st.markdown('<p class="main-header">📊 Compliance Dashboard</p>', unsafe_allow_html=True)
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    try:
        stats = db.get_dashboard_stats()
        
        with col1:
            st.metric("Total Documents", stats.get('total_documents', 0), delta=None)
        
        with col2:
            st.metric("Recent Changes (7d)", stats.get('recent_changes', 0))
        
        with col3:
            st.metric("Critical Impacts", stats.get('critical_impacts', 0))
        
        with col4:
            st.metric("Pending Notifications", stats.get('pending_notifications', 0))
    except Exception as e:
        st.error(f"Error loading metrics: {e}")
    
    st.markdown("---")
    
    # Recent activity
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📋 Recent Document Changes")
        try:
            recent_changes = db.get_recent_changes(limit=10)
            if recent_changes:
                df = pd.DataFrame(recent_changes)
                df['detected_at'] = pd.to_datetime(df['detected_at'])
                
                for _, row in df.iterrows():
                    with st.expander(f"{row['document_name']} - {row['change_type']}"):
                        st.write(f"**Time:** {row['detected_at'].strftime('%Y-%m-%d %H:%M')}")
                        st.write(f"**Type:** {row['change_type']}")
                        st.write(f"**Summary:** {row['change_summary']}")
            else:
                st.info("No recent changes")
        except Exception as e:
            st.error(f"Error loading changes: {e}")
    
    with col2:
        st.subheader("⚠️ Recent Compliance Impacts")
        try:
            impacts = db.get_compliance_impacts(limit=10)
            if impacts:
                for impact in impacts:
                    impact_class = f"impact-{impact['impact_level']}"
                    with st.expander(f"{impact['document_name']} - {impact['impact_level'].upper()}"):
                        st.markdown(f"**Impact Level:** <span class='{impact_class}'>{impact['impact_level'].upper()}</span>", 
                                  unsafe_allow_html=True)
                        st.write(f"**Affected Areas:** {impact['compliance_areas']}")
                        st.write(f"**Risk:** {impact['risk_assessment'][:200]}...")
            else:
                st.info("No recent impacts")
        except Exception as e:
            st.error(f"Error loading impacts: {e}")
    
    # Impact distribution chart
    st.markdown("---")
    st.subheader("📈 Impact Level Distribution")
    
    try:
        impacts = db.get_compliance_impacts(limit=100)
        if impacts:
            df = pd.DataFrame(impacts)
            impact_counts = df['impact_level'].value_counts()
            
            fig = px.pie(
                values=impact_counts.values,
                names=impact_counts.index,
                title="Compliance Impacts by Severity",
                color=impact_counts.index,
                color_discrete_map={
                    'critical': '#d32f2f',
                    'high': '#f57c00',
                    'medium': '#fbc02d',
                    'low': '#388e3c',
                    'none': '#9e9e9e'
                }
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No impact data available")
    except Exception as e:
        st.error(f"Error creating chart: {e}")


def show_documents():
    """Documents management page."""
    st.markdown('<p class="main-header">📄 Policy Documents</p>', unsafe_allow_html=True)
    
    try:
        documents = db.list_all_documents(limit=100)
        
        if documents:
            df = pd.DataFrame(documents)
            df['modified_at'] = pd.to_datetime(df['modified_at'])
            
            # Filters
            col1, col2, col3 = st.columns(3)
            with col1:
                search_term = st.text_input("🔍 Search documents", "")
            with col2:
                file_type_filter = st.multiselect(
                    "File Type",
                    options=df['file_type'].unique().tolist(),
                    default=[]
                )
            with col3:
                status_filter = st.multiselect(
                    "Status",
                    options=df['status'].unique().tolist(),
                    default=[]
                )
            
            # Apply filters
            filtered_df = df.copy()
            if search_term:
                filtered_df = filtered_df[filtered_df['name'].str.contains(search_term, case=False)]
            if file_type_filter:
                filtered_df = filtered_df[filtered_df['file_type'].isin(file_type_filter)]
            if status_filter:
                filtered_df = filtered_df[filtered_df['status'].isin(status_filter)]
            
            # Display documents
            st.dataframe(
                filtered_df[['name', 'file_type', 'version', 'modified_at', 'status']],
                use_container_width=True,
                hide_index=True
            )
            
            # Document details
            if not filtered_df.empty:
                st.markdown("---")
                st.subheader("Document Details")
                selected_doc = st.selectbox(
                    "Select document to view details",
                    options=filtered_df['name'].tolist()
                )
                
                if selected_doc:
                    doc = filtered_df[filtered_df['name'] == selected_doc].iloc[0]
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**Name:** {doc['name']}")
                        st.write(f"**Type:** {doc['file_type']}")
                        st.write(f"**Version:** {doc['version']}")
                        st.write(f"**Size:** {doc['size_bytes']} bytes")
                    with col2:
                        st.write(f"**Created:** {doc['created_at']}")
                        st.write(f"**Modified:** {doc['modified_at']}")
                        st.write(f"**Status:** {doc['status']}")
                        st.write(f"**Hash:** {doc['content_hash'][:16]}...")
                    
                    # Show version history
                    versions = db.get_document_versions(doc['id'])
                    if versions:
                        st.markdown("**Version History:**")
                        version_df = pd.DataFrame(versions)
                        st.dataframe(version_df, hide_index=True)
        else:
            st.info("No documents found. Upload documents to your Google Drive folder to get started.")
    
    except Exception as e:
        st.error(f"Error loading documents: {e}")


def show_changes():
    """Changes monitoring page."""
    st.markdown('<p class="main-header">🔍 Document Changes</p>', unsafe_allow_html=True)
    
    try:
        changes = db.get_recent_changes(limit=50)
        
        if changes:
            df = pd.DataFrame(changes)
            df['detected_at'] = pd.to_datetime(df['detected_at'])
            
            # Time range filter
            col1, col2 = st.columns(2)
            with col1:
                days_back = st.slider("Show changes from last N days", 1, 30, 7)
            with col2:
                change_type_filter = st.multiselect(
                    "Change Type",
                    options=df['change_type'].unique().tolist(),
                    default=[]
                )
            
            # Filter by date
            cutoff_date = datetime.now() - timedelta(days=days_back)
            filtered_df = df[df['detected_at'] >= cutoff_date]
            
            if change_type_filter:
                filtered_df = filtered_df[filtered_df['change_type'].isin(change_type_filter)]
            
            st.write(f"Showing {len(filtered_df)} changes")
            
            # Display changes
            for _, change in filtered_df.iterrows():
                with st.expander(
                    f"📝 {change['document_name']} - {change['change_type']} "
                    f"({change['detected_at'].strftime('%Y-%m-%d %H:%M')})"
                ):
                    st.write(f"**Change Type:** {change['change_type']}")
                    st.write(f"**Version:** {change['old_version']} → {change['new_version']}")
                    st.write(f"**Detected:** {change['detected_at']}")
                    
                    st.markdown("**Change Summary:**")
                    st.text(change['change_summary'])
                    
                    if st.button(f"View Full Diff", key=f"diff_{change['id']}"):
                        st.code(change.get('diff_text', 'No diff available')[:1000])
        else:
            st.info("No changes recorded yet.")
    
    except Exception as e:
        st.error(f"Error loading changes: {e}")


def show_impacts():
    st.markdown('<p class="main-header">⚠️ Compliance Impacts</p>', unsafe_allow_html=True)

    impacts = db.get_compliance_impacts(limit=50)

    if not impacts:
        st.info("No compliance impacts found.")
        return

    ICONS = {
        "critical": "🔴",
        "high": "🟠",
        "medium": "🟡",
        "low": "🟢",
        "none": "⚪"
    }

    for impact in impacts:
        icon = ICONS.get(impact["impact_level"], "⚪")

        with st.expander(
            f"{icon} {impact['document_name']} — {impact['impact_level'].upper()}"
        ):
            st.markdown(f"### Impact Level: **{impact['impact_level'].upper()}**")

            st.markdown("### 🧠 Risk Assessment")
            st.error(impact["risk_assessment"])

            st.markdown("### 📜 Compliance Areas")
            for area in impact["compliance_areas"].split(","):
                if area.strip():
                    st.write(f"- {area}")

            st.markdown("### ✅ Recommended Actions")
            for action in impact["recommended_actions"].split("\n"):
                if action.strip():
                    st.write(f"✔ {action}")


def show_stakeholders():
    """Stakeholders management page."""
    st.markdown('<p class="main-header">👥 Stakeholders</p>', unsafe_allow_html=True)
    
    try:
        stakeholders = db.get_stakeholders(active_only=False)
        
        if stakeholders:
            df = pd.DataFrame(stakeholders)
            
            st.dataframe(
                df[['name', 'email', 'department', 'role', 'active']],
                use_container_width=True,
                hide_index=True
            )
            
            st.markdown("---")
            st.subheader("Stakeholder Distribution by Department")
            
            dept_counts = df['department'].value_counts()
            fig = px.bar(
                x=dept_counts.index,
                y=dept_counts.values,
                labels={'x': 'Department', 'y': 'Number of Stakeholders'},
                title="Stakeholders by Department"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No stakeholders configured.")
    
    except Exception as e:
        st.error(f"Error loading stakeholders: {e}")


def show_search():
    """Semantic search page using RAG."""
    st.markdown('<p class="main-header">🔎 Semantic Search</p>', unsafe_allow_html=True)
    
    st.write("Search across all policy documents using semantic similarity.")
    
    query = st.text_input("Enter your search query", "")
    top_k = st.slider("Number of results", 1, 10, 5)
    
    if st.button("Search") and query:
        with st.spinner("Searching..."):
            try:
                results = rag_engine.search_similar_documents(query, top_k=top_k)
                
                if results:
                    st.success(f"Found {len(results)} relevant results")
                    
                    for i, result in enumerate(results, 1):
                        with st.expander(
                            f"Result {i}: {result['metadata'].get('name', 'Unknown')} "
                            f"(Score: {result['similarity_score']:.3f})"
                        ):
                            st.write(f"**Document:** {result['metadata'].get('name')}")
                            st.write(f"**Type:** {result['metadata'].get('type')}")
                            st.write(f"**Similarity Score:** {result['similarity_score']:.3f}")
                            st.markdown("**Content:**")
                            st.text(result['content'])
                else:
                    st.warning("No results found")
            except Exception as e:
                st.error(f"Search error: {e}")


if __name__ == "__main__":
    main()