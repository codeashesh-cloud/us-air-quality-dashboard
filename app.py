import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import ssl
import urllib.request
import io

# ── Page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="U.S. Air Quality 2023",
    page_icon="💨",
    layout="wide"
)

# ── Custom CSS ────────────────────────────────────────────────
st.markdown("""
<style>
    .metric-card {
        background-color: #1e1e2e;
        padding: 1rem;
        border-radius: 10px;
        border-left: 4px solid #ff6b6b;
    }
    .stMetric {
        background-color: #1e1e2e;
        padding: 10px;
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)

# ── AQI category order & colors ───────────────────────────────
CATEGORY_ORDER = ['Good', 'Moderate', 'Unhealthy for Sensitive Groups',
                  'Unhealthy', 'Very Unhealthy', 'Hazardous']
CATEGORY_COLORS = {
    'Good': '#00e400',
    'Moderate': '#ffff00',
    'Unhealthy for Sensitive Groups': '#ff7e00',
    'Unhealthy': '#ff0000',
    'Very Unhealthy': '#8f3f97',
    'Hazardous': '#7e0023'
}

# ── Load data ─────────────────────────────────────────────────
@st.cache_data
def load_data():
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    url = "https://aqs.epa.gov/aqsweb/airdata/daily_aqi_by_county_2023.zip"
    with urllib.request.urlopen(url, context=ssl_context) as response:
        data = io.BytesIO(response.read())
    df = pd.read_csv(data, compression='zip')
    df['Date'] = pd.to_datetime(df['Date'])
    df['Month'] = df['Date'].dt.month
    return df

df = load_data()

# ── Header ────────────────────────────────────────────────────
st.title("💨 U.S. Air Quality Dashboard — 2023")
st.markdown(
    "Explore how air quality varies across states, seasons, and pollutants. "
    "Use the sidebar filters to drill into any state, month range, or pollutant. "
    "**Insight:** The national average looks healthy — but filtering reveals hidden danger zones."
)
st.divider()

# ── Sidebar ───────────────────────────────────────────────────
st.sidebar.header("🔧 Filters")
st.sidebar.markdown("Adjust filters to update all charts below.")

selected_state = st.sidebar.selectbox(
    "Select a State",
    options=sorted(df['State Name'].unique()),
    index=sorted(df['State Name'].unique()).index('California')
)

selected_pollutants = st.sidebar.multiselect(
    "Filter by Pollutant",
    options=sorted(df['Defining Parameter'].unique()),
    default=sorted(df['Defining Parameter'].unique())
)

month_range = st.sidebar.slider(
    "Month Range",
    min_value=1, max_value=12,
    value=(1, 12),
    format="Month %d"
)

st.sidebar.divider()
st.sidebar.markdown("**📖 AQI Scale**")
for cat, color in CATEGORY_COLORS.items():
    st.sidebar.markdown(
        f"<span style='color:{color}'>■</span> {cat}",
        unsafe_allow_html=True
    )

# ── Filter data ───────────────────────────────────────────────
filtered_df = df[
    (df['Month'] >= month_range[0]) &
    (df['Month'] <= month_range[1]) &
    (df['Defining Parameter'].isin(selected_pollutants))
]

state_df = filtered_df[filtered_df['State Name'] == selected_state]

# ── VIEW 1: Choropleth Map ────────────────────────────────────
st.subheader("🗺️ View 1 — Average AQI by State")

map_data = filtered_df.groupby('State Name').agg(
    avg_aqi=('AQI', 'mean'),
    max_aqi=('AQI', 'max'),
    hazardous_days=('Category', lambda x: (x == 'Hazardous').sum())
).reset_index()

state_abbrev = {
    'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'Arkansas': 'AR',
    'California': 'CA', 'Colorado': 'CO', 'Connecticut': 'CT', 'Delaware': 'DE',
    'District Of Columbia': 'DC', 'Florida': 'FL', 'Georgia': 'GA', 'Hawaii': 'HI',
    'Idaho': 'ID', 'Illinois': 'IL', 'Indiana': 'IN', 'Iowa': 'IA', 'Kansas': 'KS',
    'Kentucky': 'KY', 'Louisiana': 'LA', 'Maine': 'ME', 'Maryland': 'MD',
    'Massachusetts': 'MA', 'Michigan': 'MI', 'Minnesota': 'MN', 'Mississippi': 'MS',
    'Missouri': 'MO', 'Montana': 'MT', 'Nebraska': 'NE', 'Nevada': 'NV',
    'New Hampshire': 'NH', 'New Jersey': 'NJ', 'New Mexico': 'NM', 'New York': 'NY',
    'North Carolina': 'NC', 'North Dakota': 'ND', 'Ohio': 'OH', 'Oklahoma': 'OK',
    'Oregon': 'OR', 'Pennsylvania': 'PA', 'Rhode Island': 'RI', 'South Carolina': 'SC',
    'South Dakota': 'SD', 'Tennessee': 'TN', 'Texas': 'TX', 'Utah': 'UT',
    'Vermont': 'VT', 'Virginia': 'VA', 'Washington': 'WA', 'West Virginia': 'WV',
    'Wisconsin': 'WI', 'Wyoming': 'WY', 'Puerto Rico': 'PR', 'Virgin Islands': 'VI',
    'Country Of Mexico': 'MX'
}

map_data['abbrev'] = map_data['State Name'].map(state_abbrev)
map_data = map_data.dropna(subset=['abbrev'])

fig_map = px.choropleth(
    map_data,
    locations='abbrev',
    locationmode='USA-states',
    color='avg_aqi',
    hover_name='State Name',
    hover_data={
        'avg_aqi': ':.1f',
        'max_aqi': True,
        'hazardous_days': True,
        'abbrev': False
    },
    color_continuous_scale='YlOrRd',
    scope='usa',
    labels={
        'avg_aqi': 'Avg AQI',
        'max_aqi': 'Max AQI',
        'hazardous_days': 'Hazardous Days'
    },
    title=f"Average AQI by State — Months {month_range[0]} to {month_range[1]}"
)
fig_map.update_layout(
    height=420,
    margin=dict(l=0, r=0, t=40, b=0),
    coloraxis_colorbar=dict(title="Avg AQI")
)
st.plotly_chart(fig_map, use_container_width=True)

st.divider()

# ── VIEWS 2 & 3 ───────────────────────────────────────────────
col1, col2 = st.columns(2)

# VIEW 2: Time Series with national average
with col1:
    st.subheader(f"📈 View 2 — Daily AQI Trend: {selected_state}")

    state_daily = state_df.groupby('Date').agg(
        avg_aqi=('AQI', 'mean')
    ).reset_index()

    national_daily = filtered_df.groupby('Date').agg(
        national_avg=('AQI', 'mean')
    ).reset_index()

    fig_line = go.Figure()

    fig_line.add_trace(go.Scatter(
        x=national_daily['Date'],
        y=national_daily['national_avg'],
        name='National Avg',
        line=dict(color='gray', dash='dot', width=1.5),
        opacity=0.6
    ))

    fig_line.add_trace(go.Scatter(
        x=state_daily['Date'],
        y=state_daily['avg_aqi'],
        name=selected_state,
        line=dict(color='#ff6b6b', width=2),
        fill='tozeroy',
        fillcolor='rgba(255,107,107,0.1)'
    ))

    fig_line.add_hline(
        y=100, line_dash='dash', line_color='orange',
        annotation_text='Unhealthy (100)', annotation_position='top left'
    )
    fig_line.add_hline(
        y=150, line_dash='dash', line_color='red',
        annotation_text='Very Unhealthy (150)', annotation_position='top left'
    )

    fig_line.update_layout(
        height=380,
        xaxis_title='Date',
        yaxis_title='Average AQI',
        legend=dict(orientation='h', y=1.1),
        hovermode='x unified',
        title=f"Daily AQI — {selected_state} vs National Average"
    )
    st.plotly_chart(fig_line, use_container_width=True)

# VIEW 3: Pollutant Breakdown
with col2:
    st.subheader(f"🧪 View 3 — Pollutant Breakdown: {selected_state}")

    pollutant_data = state_df.groupby('Defining Parameter').agg(
        avg_aqi=('AQI', 'mean'),
        days=('AQI', 'count')
    ).reset_index().sort_values('avg_aqi', ascending=False)

    fig_bar = px.bar(
        pollutant_data,
        x='Defining Parameter',
        y='avg_aqi',
        color='avg_aqi',
        color_continuous_scale='YlOrRd',
        labels={
            'avg_aqi': 'Avg AQI',
            'Defining Parameter': 'Pollutant',
            'days': 'Days Monitored'
        },
        title=f"Avg AQI by Pollutant — {selected_state}",
        text='days',
        hover_data={'days': True, 'avg_aqi': ':.1f'}
    )
    fig_bar.update_traces(
        texttemplate='%{text} days',
        textposition='outside'
    )
    fig_bar.update_layout(
        height=380,
        showlegend=False,
        yaxis_title='Average AQI',
        xaxis_title='Pollutant'
    )
    st.plotly_chart(fig_bar, use_container_width=True)

st.divider()

# ── VIEW 4: AQI Category Distribution ────────────────────────
st.subheader(f"🥧 View 4 — AQI Category Distribution: {selected_state}")

col3, col4 = st.columns([1, 2])

with col3:
    cat_data = state_df['Category'].value_counts().reset_index()
    cat_data.columns = ['Category', 'Count']
    cat_data['Color'] = cat_data['Category'].map(CATEGORY_COLORS)

    fig_pie = px.pie(
        cat_data,
        names='Category',
        values='Count',
        color='Category',
        color_discrete_map=CATEGORY_COLORS,
        title=f"Days by AQI Category — {selected_state}",
        hole=0.4
    )
    fig_pie.update_traces(textposition='inside', textinfo='percent+label')
    fig_pie.update_layout(height=380, showlegend=False)
    st.plotly_chart(fig_pie, use_container_width=True)

with col4:
    st.markdown("#### How does this state compare nationally?")

    national_cat = filtered_df['Category'].value_counts(normalize=True).mul(100).round(1)
    state_cat = state_df['Category'].value_counts(normalize=True).mul(100).round(1)

    compare_df = pd.DataFrame({
        'Category': CATEGORY_ORDER,
        'National %': [national_cat.get(c, 0) for c in CATEGORY_ORDER],
        f'{selected_state} %': [state_cat.get(c, 0) for c in CATEGORY_ORDER]
    })

    fig_compare = px.bar(
        compare_df.melt(id_vars='Category', var_name='Scope', value_name='Percentage'),
        x='Category', y='Percentage', color='Scope',
        barmode='group',
        color_discrete_sequence=['#636efa', '#ff6b6b'],
        title=f"{selected_state} vs National — AQI Category Distribution (%)",
        labels={'Percentage': '% of Days', 'Category': 'AQI Category'}
    )
    fig_compare.update_layout(height=380, xaxis_tickangle=-20)
    st.plotly_chart(fig_compare, use_container_width=True)

st.divider()

# ── Summary Metrics ───────────────────────────────────────────
st.subheader(f"📊 Summary Statistics — {selected_state}")

national_avg = filtered_df['AQI'].mean()

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Avg AQI", f"{state_df['AQI'].mean():.1f}",
          delta=f"{state_df['AQI'].mean() - national_avg:+.1f} vs national",
          delta_color="inverse")
m2.metric("Max AQI", f"{state_df['AQI'].max():.0f}")
m3.metric("Hazardous Days", f"{(state_df['Category'] == 'Hazardous').sum()}")
m4.metric("Good Air Days", f"{(state_df['Category'] == 'Good').sum()}")
m5.metric("Days Monitored", f"{len(state_df['Date'].dt.date.unique())}")

# ── Footer ────────────────────────────────────────────────────
st.divider()
st.caption("Data source: EPA Air Quality System (AQS) — Daily AQI by County, 2023 | "
           "Built for DATA 4980 Final Project, University of Toledo")