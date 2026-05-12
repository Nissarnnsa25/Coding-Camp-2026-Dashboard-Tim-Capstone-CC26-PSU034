import streamlit as st
import pandas as pd
import plotly.express as px
import re

# =========================
# 1. CONFIG & STYLING
# =========================
st.set_page_config(page_title="Job Market Analytics", layout="wide")

# =========================
# 2. KPI CARD
# =========================
st.markdown("""
<style>
[data-testid="stMetric"] {
    background-color: transparent;
    padding: 15px;
    border-radius: 12px;
    border: 1px solid rgba(128,128,128,0.2);
}

/* BIAR TEXT NGIKUT THEME */
[data-testid="stMetricLabel"] {
    color: inherit;
}

[data-testid="stMetricValue"] {
    color: inherit;
}

</style>
""", unsafe_allow_html=True)

# =========================
# 3. LOAD & PREPARE DATA
# =========================
@st.cache_data
def load_data():
    try:
        df = pd.read_csv("jobs_description_Clean.csv")
    except:
        df = pd.read_csv("jobs_description_Clean.csv", encoding="latin1")
    
    df = df.dropna(subset=["job_title", "salary", "location"])
    df['experience_level'] = pd.to_numeric(df['experience_level'], errors='coerce').fillna(0)
    return df

df = load_data()

# =========================
# 4. SIDEBAR FILTER
# =========================
st.sidebar.title("🔎 Filter")

location_filter = st.sidebar.multiselect("Location", sorted(df["location"].unique()))
experience_filter = st.sidebar.multiselect("Experience Level (Years)", sorted(df["experience_level"].unique()))
education_filter = st.sidebar.multiselect("Education", sorted(df["education_level"].unique()))
industry_filter = st.sidebar.multiselect("Industry", sorted(df["company_industry"].unique()))

filtered_df = df.copy()
if location_filter:
    filtered_df = filtered_df[filtered_df["location"].isin(location_filter)]
if experience_filter:
    filtered_df = filtered_df[filtered_df["experience_level"].isin(experience_filter)]
if education_filter:
    filtered_df = filtered_df[filtered_df["education_level"].isin(education_filter)]
if industry_filter:
    filtered_df = filtered_df[filtered_df["company_industry"].isin(industry_filter)]
if industry_filter:
    filtered_df = filtered_df[filtered_df["company_industry"].isin(industry_filter)]

# =========================
# DATA VALIDATION
# =========================
if filtered_df.empty:
    st.warning("⚠️ Data tidak ditemukan untuk kombinasi filter yang dipilih.")
    st.stop()

# =========================
# 5. HEADER & KPI
# =========================
st.title("💼 Job Market Analytics")
col1, col2, col3, col4 = st.columns(4)

med_salary = filtered_df["salary"].median() if not filtered_df.empty else 0
top_ind = filtered_df["company_industry"].mode()[0] if not filtered_df.empty else "-"

# Cari kolom perusahaan secara dinamis
col_perusahaan = next((c for c in filtered_df.columns if 'company' in c.lower() and 'industry' not in c.lower()), None)
total_companies = filtered_df[col_perusahaan].nunique() if col_perusahaan else 0

col1.metric("📌 Total Jobs", f"{len(filtered_df):,}")
col2.metric("💰 Median Salary", f"IDR {med_salary:,.0f}")
col3.metric("🏭 Top Industry", top_ind)
col4.metric("📊 Total Companies", f"{total_companies:,}")

st.divider()

# =========================
# 6. MARKET DISTRIBUTION
# =========================
st.subheader("🌍 Market Distribution")

if not filtered_df.empty:
    col_dist1, col_dist2 = st.columns(2)
    with col_dist1:
        loc_data = filtered_df['location'].value_counts().nlargest(10).reset_index()
        loc_data.columns = ['Location', 'Total Jobs']
        fig_loc = px.bar(loc_data, x='Total Jobs', y='Location', orientation='h',
                         title="Top 10 Locations", color='Total Jobs',
                         color_continuous_scale="Blues", template="plotly_dark")
        fig_loc.update_layout(yaxis={'categoryorder':'total ascending'}, showlegend=False)
        st.plotly_chart(fig_loc, use_container_width=True)

    with col_dist2:
        ind_data = filtered_df['company_industry'].value_counts().nlargest(10).reset_index()
        ind_data.columns = ['Industry', 'Total Jobs']
        fig_ind = px.bar(ind_data, x='Total Jobs', y='Industry', orientation='h',
                         title="Top 10 Industries", color='Total Jobs',
                         color_continuous_scale="Reds", template="plotly_dark")
        fig_ind.update_layout(yaxis={'categoryorder':'total ascending'}, showlegend=False)
        st.plotly_chart(fig_ind, use_container_width=True)

st.divider()

# =========================
# 7. SKILL ANALYSIS
# =========================
st.subheader("🧠 Skill Demand Analysis")

def get_skills(text):
    target_skills = ['Python', 'SQL', 'Java', 'Javascript', 'React', 'Machine Learning', 'API', 'AWS', 'Docker', 'Communication', 'Leadership', 'Excel']
    found = [s for s in target_skills if re.search(rf'\b{s}\b', str(text), re.I)]
    return found

df_tech = filtered_df[filtered_df['job_title'].str.contains('Data|Software|Developer|Analyst|Engineer|Tech', case=False, na=False)].copy()

if not df_tech.empty:
    df_tech['extracted_skills'] = df_tech['job_description'].apply(get_skills)
    df_tech['career_group'] = df_tech['experience_level'].apply(lambda x: 'Entry (0-2y)' if x <= 2 else 'Senior (3y+)')
    
    col_k1, col_k2 = st.columns(2)
    with col_k1:
        all_skills = df_tech.explode('extracted_skills')['extracted_skills'].value_counts().head(10).reset_index()
        fig_skill = px.bar(all_skills, x='count', y='extracted_skills', orientation='h', 
                           title="Most Demanded Skills", template="plotly_dark", 
                           color='count', color_continuous_scale="Viridis")
        st.plotly_chart(fig_skill, use_container_width=True)
    with col_k2:
        skill_comp = df_tech.explode('extracted_skills').groupby(['career_group', 'extracted_skills']).size().reset_index(name='count')
        fig_comp = px.bar(skill_comp, x='extracted_skills', y='count', color='career_group',
                          barmode='group', title="Skill Needs: Entry vs Senior", 
                          template="plotly_dark", color_discrete_sequence=['#4A90E2', '#FF6B6B'])
        st.plotly_chart(fig_comp, use_container_width=True)

st.divider()

# =========================
# 8. SALARY & RECRUITMENT (REMASTERED)
# =========================
st.subheader("💰 Salary & ⏱️ Recruitment Insights")
col_f1, col_f2 = st.columns(2)

with col_f1:
    salary_trend = filtered_df.groupby("experience_level")["salary"].median().reset_index()
    fig_trend = px.line(salary_trend, x="experience_level", y="salary", 
                        title="Median Salary Trend", markers=True, 
                        template="plotly_dark", line_shape="spline")
    st.plotly_chart(fig_trend, use_container_width=True)

with col_f2:
    # Nama kolom diganti jadi 'company_process_time_num' sesuai request
    col_time = "company_process_time_num" 
    
    if col_time in filtered_df.columns:
        # Menghapus data kosong agar grafik bersih
        temp_df = filtered_df.dropna(subset=[col_time])
        
        # Bikin histogram dengan gradasi warna berdasarkan jumlah (count)
        fig_time = px.histogram(
            temp_df, 
            x=col_time, 
            title="Recruitment Process Duration",
            nbins=10,
            template="plotly_dark",
            color=col_time, # Pakai kolom waktu sebagai warna biar gradasi
            color_discrete_sequence=px.colors.sequential.Tealgrn # Gradasi warna yang adem
        )
        
        # Rapihin tampilan axis dan jarak antar batang
        fig_time.update_layout(
            xaxis_title="Company Process Time (Days)",
            yaxis_title="Number of Jobs",
            bargap=0.1, # Ngasih celah biar nggak dempet berantakan
            showlegend=False
        )
        st.plotly_chart(fig_time, use_container_width=True)
    else:
        st.error(f"Kolom '{col_time}' tidak ditemukan di dataset.")

# =========================
# 9. AUTOMATED INSIGHT
# =========================
if not filtered_df.empty:
    st.success(f"""
    💡 **Quick Business Insight:**
    *   **Market Leader**: Kota **{loc_data.iloc[0]['Location'] if not loc_data.empty else '-'}** memiliki peluang kerja terbanyak.
    *   **Top Sector**: Industri **{top_ind}** adalah yang paling dominan saat ini.
    *   **Salary Benchmark**: Hasil median dari analisis gaji berdasarkan filter secara menyeluruh adalah sekitar **IDR {med_salary:,.0f}**.
    """)

# =========================
# 9. FOOTER / COPYRIGHT (Sesuai Desain Web)
# =========================
st.divider()

footer_html = """
<div style="text-align: center; color: #6b7280; line-height: 1.8; padding: 20px;">
    <p style="margin: 0; font-size: 0.95rem;">
        <b>Tentang SkillMap AI</b> — Platform pemetaan karir berbasis AI yang membantu menjembatani kesenjangan skill dengan data pasar kerja real-time.
    </p>
    <p style="margin: 0; font-size: 0.9rem;">
        Tim Capstone — Coding Camp 2026 <b>CC26-PSU034</b> | Tema: Accessible & Adaptive Learning
    </p>
    <p style="margin: 0; font-size: 0.85rem;">
        © 2026 SkillMap AI — DBS Foundation
    </p>
</div>
"""
st.markdown(footer_html, unsafe_allow_html=True)
