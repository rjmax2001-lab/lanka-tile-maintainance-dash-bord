
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

# --- PAGE CONFIGURATION ---
st.set_page_config(layout="wide", page_title="LankaTiles Maintenance Dashboard", page_icon="🏭")

# --- CUSTOM CSS & LIVE CLOCK ---
st.markdown("""
    <style>
        .main { background-color: #f4f6f9; }
        .stMetric { background-color: white; padding: 10px; border-radius: 8px; border-left: 5px solid #007bff; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .clock-container {
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            padding: 15px;
            border-radius: 10px;
            text-align: center;
            color: white;
            box-shadow: 0 4px 6px rgba(0,0,0,0.2);
            margin-bottom: 20px;
        }
        .clock-time { font-family: 'Courier New', monospace; font-size: 38px; font-weight: bold; color: #ffeb3b; }
        .clock-date { font-size: 16px; margin-top: 5px; }
        .logo-img { display: block; margin-left: auto; margin-right: auto; width: 150px; }
    </style>
    
    <script>
    function updateClock() {
        const now = new Date();
        const timeString = now.toLocaleTimeString();
        const dateString = now.toLocaleDateString(undefined, { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
        
        const tObj = document.getElementById('live-time');
        const dObj = document.getElementById('live-date');
        
        if(tObj) tObj.innerHTML = timeString;
        if(dObj) dObj.innerHTML = dateString;
        
        setTimeout(updateClock, 1000);
    }
    window.addEventListener('load', updateClock);
    </script>
""", unsafe_allow_html=True)

# --- DATA LOADER ---
@st.cache_data
def load_data(file):
    try:
        if file.name.endswith('.csv'):
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file)
            
        # 1. Clean Numeric Costs
        cols_num = ['TotSum (actual)', 'TotSum (plan)', 'Order']
        for c in cols_num:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors='coerce').fillna(0)

        # 2. Parse Dates
        def parse_date(val):
            try:
                val_str = str(val).split('.')[0]
                return pd.to_datetime(val_str, format='%Y%m%d')
            except:
                return pd.NaT

        if 'Created On' in df.columns:
            df['Created_Date'] = df['Created On'].apply(parse_date)
            df['Day_Name'] = df['Created_Date'].dt.day_name()
            
        if 'Bas. start date' in df.columns:
            df['Start_Date'] = pd.to_datetime(df['Bas. start date'], errors='coerce')

        # 3. Calculations
        df['Cost_Variance'] = df['TotSum (actual)'] - df['TotSum (plan)']
        if 'Start_Date' in df.columns and 'Created_Date' in df.columns:
            df['Lead_Time'] = (df['Start_Date'] - df['Created_Date']).dt.days
        else:
            df['Lead_Time'] = 0

        # 4. Work Category
        def cat_work(row):
            d = str(row.get('Description', '')).lower()
            if 'pm' in d or 'preventive' in d: return 'Preventive'
            if 'repair' in d or 'breakdown' in d: return 'Corrective'
            return 'General'
        df['Work_Category'] = df.apply(cat_work, axis=1)

        return df
    except Exception as e:
        st.error(f"Error: {e}")
        return None

# --- MAIN APP ---
def main():
    # SIDEBAR
    with st.sidebar:
        # LOGO PLACEHOLDER (Replace URL with your own if needed)
        st.image("https://cdn-icons-png.flaticon.com/512/3063/3063823.png", width=120)
        st.markdown("<h3 style='text-align: center;'>Maintenance Dept</h3>", unsafe_allow_html=True)
        
        st.header("🎛️ Data Upload")
        uploaded_file = st.file_uploader("Upload SAP File", type=['xlsx', 'csv'])
        
        st.info("Supported: SAP Nov25 eng dpt 1.xlsx")

    # HEADER & CLOCK
    c1, c2 = st.columns([3, 1])
    with c1:
        st.title("🏭 Plant Maintenance Dashboard")
        st.markdown("**Real-Time Engineering Analytics**")
    with c2:
        st.markdown("""
            <div class="clock-container">
                <div id="live-time" class="clock-time">--:--:--</div>
                <div id="live-date" class="clock-date">Loading Time...</div>
            </div>
            <script>updateClock();</script>
        """, unsafe_allow_html=True)

    if uploaded_file:
        df = load_data(uploaded_file)
        if df is not None:
            
            # --- TABS ---
            tabs = st.tabs(["💰 Cost & Budget", "⚡ Efficiency", "🔧 Reliability (Top 20)", "👷 Workforce", "🧹 Data Quality"])

            # =================================================
            # TAB 1: COST & BUDGET
            # =================================================
            with tabs[0]:
                st.subheader("1. Cost & Budget Analysis")
                
                # High Level Metrics
                m1, m2, m3, m4 = st.columns(4)
                tot_act = df['TotSum (actual)'].sum()
                tot_plan = df['TotSum (plan)'].sum()
                variance = tot_act - tot_plan
                
                m1.metric("Total Actual Cost", f"LKR. {tot_act:,.2f}")
                m2.metric("Total Planned Cost", f"LKR. {tot_plan:,.2f}")
                m3.metric("Variance", f"LKR. {variance:,.2f}", delta_color="inverse" if variance > 0 else "normal")
                m4.metric("Total Orders", len(df))

                st.markdown("---")
                
                # --- FILTERABLE COST TABLE ---
                st.markdown("### 📋 Top 20 Costliest Maintenance Jobs")
                
                # Filters
                cf1, cf2 = st.columns(2)
                depts = ['All'] + sorted(list(df['Main WorkCtr'].astype(str).unique()))
                o_types = ['All'] + sorted(list(df['Order Type'].astype(str).unique()))
                
                sel_dept = cf1.selectbox("Filter by Dept (Work Center):", depts, key='cost_dept')
                sel_type = cf2.selectbox("Filter by Order Type:", o_types, key='cost_type')
                
                # Apply Logic
                dff_cost = df.copy()
                if sel_dept != 'All': dff_cost = dff_cost[dff_cost['Main WorkCtr'] == sel_dept]
                if sel_type != 'All': dff_cost = dff_cost[dff_cost['Order Type'] == sel_type]
                
                # Show Top 20
                top20_cost = dff_cost.nlargest(20, 'TotSum (actual)')[['Order', 'Description', 'Main WorkCtr', 'Order Type', 'TotSum (actual)']]
                # Format Currency in Table
                st.dataframe(top20_cost.style.format({"TotSum (actual)": "LKR. {:,.2f}"}), use_container_width=True)

                # Charts
                rc1, rc2 = st.columns(2)
                with rc1:
                    fig_dept = px.pie(df, values='TotSum (actual)', names='Main WorkCtr', title="Cost Utilization: ELEC vs MECH")
                    st.plotly_chart(fig_dept, use_container_width=True)
                with rc2:
                    fig_type = px.bar(df.groupby('Order Type')['TotSum (actual)'].sum().reset_index(), 
                                      x='Order Type', y='TotSum (actual)', title="Cost by Order Type", color='TotSum (actual)')
                    st.plotly_chart(fig_type, use_container_width=True)

            # =================================================
            # TAB 2: EFFICIENCY
            # =================================================
            with tabs[1]:
                st.subheader("2. Operational Efficiency")
                
                # KPI Row
                k1, k2, k3 = st.columns(3)
                if 'User Status Text' in df.columns:
                    waiting = df['User Status Text'].str.contains('Awaiting', na=False).sum()
                    k1.metric("Awaiting Approval", int(waiting), delta="Bottleneck", delta_color="inverse")
                
                avg_lead = df['Lead_Time'].mean()
                k2.metric("Avg Planning Lead Time", f"{avg_lead:.1f} Days")
                
                emergency = df[df['Lead_Time'] == 0].shape[0]
                k3.metric("Same-Day Emergency Orders", int(emergency))

                # Visuals
                ec1, ec2 = st.columns(2)
                with ec1:
                    # Status Bar Chart
                    if 'User Status Text' in df.columns:
                        status_df = df['User Status Text'].value_counts().head(10).reset_index()
                        fig_stat = px.bar(status_df, x='count', y='User Status Text', orientation='h', title="Workflow Status")
                        st.plotly_chart(fig_stat, use_container_width=True)
                with ec2:
                    # Proactive Ratio
                    fig_work = px.pie(df['Work_Category'].value_counts().reset_index(), values='count', names='Work_Category', title="Proactive vs Reactive")
                    st.plotly_chart(fig_work, use_container_width=True)

            # =================================================
            # TAB 3: RELIABILITY (BAD ACTORS)
            # =================================================
            with tabs[2]:
                st.subheader("3. Asset Reliability & Bad Actors")
                
                # Filters for this Tab
                st.markdown("#### 🔍 Filter Analysis")
                rf1, rf2 = st.columns(2)
                
                r_depts = ['All'] + sorted(list(df['Main WorkCtr'].astype(str).unique()))
                r_types = ['All'] + sorted(list(df['Order Type'].astype(str).unique()))
                
                sel_r_dept = rf1.selectbox("Filter by Dept:", r_depts, key='rel_dept')
                sel_r_type = rf2.selectbox("Filter by Order Type:", r_types, key='rel_type')
                
                # Filter Logic
                dff_rel = df.copy()
                if sel_r_dept != 'All': dff_rel = dff_rel[dff_rel['Main WorkCtr'] == sel_r_dept]
                if sel_r_type != 'All': dff_rel = dff_rel[dff_rel['Order Type'] == sel_r_type]

                # --- 1. TOP 20 BAD ACTORS (FREQUENCY) ---
                col_ba, col_ca = st.columns(2)
                
                with col_ba:
                    st.markdown("##### 📉 Top 20 Bad Actors (Highest Frequency)")
                    if 'Equipment description' in dff_rel.columns:
                        bad_actors = dff_rel['Equipment description'].value_counts().head(20).reset_index()
                        bad_actors.columns = ['Machine Name', 'Breakdown Count']
                        st.dataframe(bad_actors, hide_index=True, use_container_width=True)
                
                # --- 2. TOP 20 COSTLIEST MACHINES ---
                with col_ca:
                    st.markdown("##### 💸 Top 20 Costliest Machines (Total Spend)")
                    if 'Equipment description' in dff_rel.columns:
                        costly = dff_rel.groupby('Equipment description')['TotSum (actual)'].sum().nlargest(20).reset_index()
                        costly.columns = ['Machine Name', 'Total Repair Cost (LKR)']
                        # Format column
                        st.dataframe(costly.style.format({"Total Repair Cost (LKR)": "LKR. {:,.2f}"}), hide_index=True, use_container_width=True)

                # Timeline Chart (>10 Jobs)
                st.markdown("---")
                st.markdown("##### 📅 Timeline of Frequent Breakdowns (>10 Jobs)")
                
                # We use the filtered dataframe dff_rel
                counts = dff_rel['Equipment description'].value_counts()
                freq_machines = counts[counts > 10].index.tolist()
                timeline_data = dff_rel[dff_rel['Equipment description'].isin(freq_machines)]
                
                if not timeline_data.empty:
                    fig_time = px.scatter(timeline_data, x='Start_Date', y='Equipment description', 
                                          size='TotSum (actual)', color='Main WorkCtr',
                                          title="Breakdown Timeline (Bubble Size = LKR Cost)", height=600)
                    st.plotly_chart(fig_time, use_container_width=True)
                else:
                    st.info("No machines match the filter with > 10 jobs.")

            # =================================================
            # TAB 4: WORKFORCE
            # =================================================
            with tabs[3]:
                st.subheader("4. Workforce Management")
                
                w1, w2 = st.columns(2)
                with w1:
                    fig_w = px.bar(df['Main WorkCtr'].value_counts().reset_index(), x='Main WorkCtr', y='count', title="Orders by Team")
                    st.plotly_chart(fig_w, use_container_width=True)
                with w2:
                    if 'Entered By' in df.columns:
                        admin = df['Entered By'].value_counts().head(10).reset_index()
                        fig_a = px.bar(admin, x='Entered By', y='count', title="Top Admin Users (Data Entry)")
                        st.plotly_chart(fig_a, use_container_width=True)
                
                # Shift Analysis
                if 'Day_Name' in df.columns:
                    days = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
                    d_counts = df['Day_Name'].value_counts().reindex(days).reset_index()
                    fig_day = px.line(d_counts, x='Day_Name', y='count', markers=True, title="Weekly Workload")
                    st.plotly_chart(fig_day, use_container_width=True)

            # =================================================
            # TAB 5: DATA QUALITY
            # =================================================
            with tabs[4]:
                st.subheader("5. Data Quality Audit")
                
                q1, q2 = st.columns(2)
                miss_eq = df['Equipment'].isnull().sum()
                miss_fl = df['Functional Loc.'].isnull().sum() if 'Functional Loc.' in df.columns else 0
                
                q1.metric("Orders missing Equipment ID", int(miss_eq), delta="Fix Required", delta_color="inverse")
                q2.metric("Orders missing Func Location", int(miss_fl), delta="Fix Required", delta_color="inverse")
                
                st.markdown("##### 📝 Description Standardization (Top Frequent Descriptions)")
                desc_df = df['Description'].value_counts().head(20).reset_index()
                desc_df.columns = ['Description', 'Frequency']
                st.dataframe(desc_df)

if __name__ == "__main__":
    main()
