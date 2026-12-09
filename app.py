import streamlit as st
import pandas as pd
import plotly.express as px
from pyathena import connect

# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------
st.set_page_config(
    page_title="NYC Yellow Taxi Analytics",
    page_icon="🚕",
    layout="wide"
)

st.title("🚕 NYC Yellow Taxi Analytics")
st.caption("Data Engineering & Analytics Dashboard | AWS + Python")

# ---------------------------------------------------------
# DATE FILTER
# ---------------------------------------------------------
st.divider()
st.subheader("📅 Analysis Period")

date_range = st.date_input(
    "Select pickup date range",
    value=(
        pd.to_datetime("2024-12-01").date(),
        pd.to_datetime("2025-02-28").date()
    ),
    min_value=pd.to_datetime("2024-12-01").date(),
    max_value=pd.to_datetime("2025-02-28").date()
)

# Require both dates before querying Athena
if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Please select both a start date and an end date.")
    st.stop()

start_date, end_date = date_range

if start_date > end_date:
    st.error("The start date must be on or before the end date.")
    st.stop()

# Half-open interval includes the complete selected end date
end_exclusive = end_date + pd.Timedelta(days=1)
date_filter_sql = f"""
    tpep_pickup_datetime >= TIMESTAMP '{start_date} 00:00:00'
    AND tpep_pickup_datetime < TIMESTAMP '{end_exclusive} 00:00:00'
"""

st.caption(f"Showing pickup records from {start_date} through {end_date}.")
st.divider()

# ---------------------------------------------------------
# ATHENA CONNECTION AND QUERY HELPER
# ---------------------------------------------------------
@st.cache_resource
def get_connection():
    """
    Connect to Athena.

    On Streamlit Community Cloud, credentials are read from:
    [aws] in Streamlit Secrets.
    Locally, PyAthena uses the normal AWS credential chain
    (for example, credentials configured with `aws configure`).
    """
    connection_options = {
        "s3_staging_dir": "s3://nyc-taxi-dataset-006/athena-query-results/",
        "region_name": "ap-southeast-2",
        "schema_name": "nyc_taxi_db",
        "work_group": "primary",
    }

    try:
        aws_secrets = st.secrets["aws"]
        st.write("AWS secrets section found:", True)
        st.write("Access key present:", bool(aws_secrets.get("aws_access_key_id")))
        st.write("Secret key present:", bool(aws_secrets.get("aws_secret_access_key")))
    except (KeyError, FileNotFoundError):
        aws_secrets = None
        st.write("AWS secrets section NOT found")

    if aws_secrets is not None:
        access_key = aws_secrets.get("aws_access_key_id")
        secret_key = aws_secrets.get("aws_secret_access_key")
        session_token = aws_secrets.get("aws_session_token")

        if not access_key or not secret_key:
            raise ValueError(
                "Streamlit Secrets are missing aws_access_key_id or "
                "aws_secret_access_key. Add both under the [aws] section."
            )

        connection_options["aws_access_key_id"] = access_key
        connection_options["aws_secret_access_key"] = secret_key

        if session_token:
            connection_options["aws_session_token"] = session_token

    return connect(**connection_options)


def run_query(query):
    """Execute an Athena query and return its results as a DataFrame."""
    cursor = get_connection().cursor()
    cursor.execute(query)
    rows = cursor.fetchall()
    columns = [column[0] for column in cursor.description]
    return pd.DataFrame(rows, columns=columns)


# ---------------------------------------------------------
# MONTHLY SUMMARY
# ---------------------------------------------------------
@st.cache_data(ttl=3600)
def load_monthly_data(start_date_text, end_exclusive_text):
    query = f"""
        SELECT
            date_format(tpep_pickup_datetime, '%Y-%m') AS month,
            COUNT(*) AS total_trips,
            ROUND(AVG(fare_amount), 2) AS avg_fare,
            ROUND(AVG(trip_distance), 2) AS avg_distance,
            ROUND(SUM(total_amount), 2) AS total_revenue
        FROM curated_yellow_taxi
        WHERE tpep_pickup_datetime >= TIMESTAMP '{start_date_text} 00:00:00'
          AND tpep_pickup_datetime < TIMESTAMP '{end_exclusive_text} 00:00:00'
        GROUP BY date_format(tpep_pickup_datetime, '%Y-%m')
        ORDER BY month
    """
    return run_query(query)


# ---------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------
try:
    df = load_monthly_data(str(start_date), str(end_exclusive))

    if df.empty:
        st.warning("No taxi records were found for the selected date range.")
        st.stop()

    total_trips = int(df["total_trips"].sum())

    # These are weighted monthly averages (the monthly averages are rounded
    # in the SQL query, as in the original dashboard).
    avg_fare = (
        (df["avg_fare"] * df["total_trips"]).sum() / total_trips
    )
    avg_distance = (
        (df["avg_distance"] * df["total_trips"]).sum() / total_trips
    )
    total_revenue = df["total_revenue"].sum()

    # KPI CARDS
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Trips", f"{total_trips:,}")
    col2.metric("Average Fare", f"${avg_fare:.2f}")
    col3.metric("Average Distance", f"{avg_distance:.2f} miles")
    col4.metric("Total Revenue", f"${total_revenue:,.0f}")

    st.divider()

    # MONTHLY TRIP TRENDS
    st.subheader("Monthly Trip Trends")
    fig = px.bar(
        df,
        x="month",
        y="total_trips",
        text="total_trips",
        title="Monthly Yellow Taxi Trips",
        labels={"month": "Month", "total_trips": "Total Trips"}
    )
    fig.update_xaxes(type="category")
    fig.update_layout(template="plotly_dark")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Monthly Analytics Data")
    st.dataframe(df, width="stretch")

    # -----------------------------------------------------
    # LOCATION ANALYSIS
    # -----------------------------------------------------
    st.divider()
    st.header("📍 Location Analysis")

    st.subheader("Top 10 Pickup Zones")
    pickup_query = f"""
        SELECT
            pickup_zone_name,
            pickup_borough,
            COUNT(*) AS total_trips
        FROM curated_yellow_taxi
        WHERE {date_filter_sql}
          AND pickup_zone_name IS NOT NULL
        GROUP BY pickup_zone_name, pickup_borough
        ORDER BY total_trips DESC
        LIMIT 10
    """
    pickup_df = run_query(pickup_query)
    pickup_df.columns = ["Pickup Zone", "Borough", "Total Trips"]

    fig_pickup = px.bar(
        pickup_df,
        x="Total Trips",
        y="Pickup Zone",
        color="Borough",
        orientation="h",
        title="Top 10 NYC Taxi Pickup Zones",
        template="plotly_dark"
    )
    fig_pickup.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig_pickup, width="stretch")
    st.dataframe(pickup_df, width="stretch")

    # TOP DROPOFF ZONES: filter is by pickup date, as selected above
    st.divider()
    st.subheader("Top 10 Drop-off Zones")
    dropoff_query = f"""
        SELECT
            dropoff_zone_name,
            dropoff_borough,
            COUNT(*) AS total_trips
        FROM curated_yellow_taxi
        WHERE {date_filter_sql}
          AND dropoff_zone_name IS NOT NULL
        GROUP BY dropoff_zone_name, dropoff_borough
        ORDER BY total_trips DESC
        LIMIT 10
    """
    dropoff_df = run_query(dropoff_query)
    dropoff_df.columns = ["Drop-off Zone", "Borough", "Total Trips"]

    fig_dropoff = px.bar(
        dropoff_df,
        x="Total Trips",
        y="Drop-off Zone",
        color="Borough",
        orientation="h",
        title="Top 10 NYC Taxi Drop-off Zones",
        template="plotly_dark"
    )
    fig_dropoff.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig_dropoff, width="stretch")
    st.dataframe(dropoff_df, width="stretch")

    # BOROUGH DISTRIBUTION
    st.divider()
    st.header("🏙️ Borough-wise Trip Distribution")
    borough_query = f"""
        SELECT
            pickup_borough,
            COUNT(*) AS total_trips
        FROM curated_yellow_taxi
        WHERE {date_filter_sql}
          AND pickup_borough IS NOT NULL
        GROUP BY pickup_borough
        ORDER BY total_trips DESC
    """
    borough_df = run_query(borough_query)
    borough_df.columns = ["Borough", "Total Trips"]

    col1, col2 = st.columns(2)
    with col1:
        fig_borough = px.pie(
            borough_df,
            names="Borough",
            values="Total Trips",
            title="Pickup Trips by Borough",
            hole=0.45,
            template="plotly_dark"
        )
        st.plotly_chart(fig_borough, width="stretch")

    with col2:
        fig_borough_bar = px.bar(
            borough_df,
            x="Borough",
            y="Total Trips",
            title="Trip Distribution by Borough",
            color="Borough",
            template="plotly_dark"
        )
        st.plotly_chart(fig_borough_bar, width="stretch")

    st.dataframe(borough_df, width="stretch")

    # INTERACTIVE BOROUGH EXPLORER
    st.divider()
    st.header("🔎 Interactive Borough Explorer")

    borough_options = sorted(
        pickup_df["Borough"].dropna().unique().tolist()
    )

    if borough_options:
        selected_borough = st.selectbox(
            "Select a borough",
            borough_options
        )
        safe_borough = selected_borough.replace("'", "''")

        zone_query = f"""
            SELECT
                pickup_zone_name,
                COUNT(*) AS total_trips,
                ROUND(AVG(fare_amount), 2) AS avg_fare,
                ROUND(AVG(trip_distance), 2) AS avg_distance
            FROM curated_yellow_taxi
            WHERE {date_filter_sql}
              AND pickup_borough = '{safe_borough}'
              AND pickup_zone_name IS NOT NULL
            GROUP BY pickup_zone_name
            ORDER BY total_trips DESC
            LIMIT 15
        """
        zone_df = run_query(zone_query)
        zone_df.columns = [
            "Pickup Zone", "Total Trips", "Average Fare", "Average Distance"
        ]

        st.subheader(f"Top Pickup Zones in {selected_borough}")
        if not zone_df.empty:
            fig_zone = px.bar(
                zone_df,
                x="Total Trips",
                y="Pickup Zone",
                orientation="h",
                title=f"Top Pickup Zones - {selected_borough}",
                template="plotly_dark"
            )
            fig_zone.update_layout(
                yaxis={"categoryorder": "total ascending"}
            )
            st.plotly_chart(fig_zone, width="stretch")
            st.dataframe(zone_df, width="stretch")
        else:
            st.info("No pickup zones found for this borough in the selected dates.")
    else:
        st.info("No pickup boroughs are available for the selected dates.")

    # PICKUP VS DROPOFF
    st.divider()
    st.header("🔄 Pickup vs Drop-off Analysis")

    comparison_query = f"""
        SELECT
            zone_name,
            SUM(pickup_trips) AS pickup_trips,
            SUM(dropoff_trips) AS dropoff_trips
        FROM (
            SELECT
                pickup_zone_name AS zone_name,
                COUNT(*) AS pickup_trips,
                0 AS dropoff_trips
            FROM curated_yellow_taxi
            WHERE {date_filter_sql}
              AND pickup_zone_name IS NOT NULL
            GROUP BY pickup_zone_name

            UNION ALL

            SELECT
                dropoff_zone_name AS zone_name,
                0 AS pickup_trips,
                COUNT(*) AS dropoff_trips
            FROM curated_yellow_taxi
            WHERE {date_filter_sql}
              AND dropoff_zone_name IS NOT NULL
            GROUP BY dropoff_zone_name
        ) AS zone_counts
        GROUP BY zone_name
        ORDER BY 2 DESC
        LIMIT 10
    """
    comparison_df = run_query(comparison_query)
    comparison_df.columns = ["Zone", "Pickup Trips", "Drop-off Trips"]

    fig_comparison = px.bar(
        comparison_df,
        x="Zone",
        y=["Pickup Trips", "Drop-off Trips"],
        barmode="group",
        title="Pickup vs Drop-off by Zone",
        template="plotly_dark"
    )
    st.plotly_chart(fig_comparison, width="stretch")
    st.dataframe(comparison_df, width="stretch")

    # -----------------------------------------------------
    # TRIP CHARACTERISTICS
    # -----------------------------------------------------
    st.divider()
    st.header("🚕 Trip Characteristics Analysis")

    passenger_query = f"""
        SELECT
            passenger_count,
            COUNT(*) AS total_trips
        FROM curated_yellow_taxi
        WHERE {date_filter_sql}
          AND passenger_count IS NOT NULL
        GROUP BY passenger_count
        ORDER BY passenger_count
    """
    passenger_df = run_query(passenger_query)
    passenger_df.columns = ["Passengers", "Total Trips"]

    payment_query = f"""
        SELECT
            payment_type,
            COUNT(*) AS total_trips
        FROM curated_yellow_taxi
        WHERE {date_filter_sql}
          AND payment_type IS NOT NULL
        GROUP BY payment_type
        ORDER BY payment_type
    """
    payment_df = run_query(payment_query)
    payment_df.columns = ["Payment Type", "Total Trips"]

    col1, col2 = st.columns(2)
    with col1:
        fig_passenger = px.bar(
            passenger_df,
            x="Passengers",
            y="Total Trips",
            title="Passenger Count Distribution",
            template="plotly_dark"
        )
        st.plotly_chart(fig_passenger, width="stretch")

    with col2:
        fig_payment = px.pie(
            payment_df,
            names="Payment Type",
            values="Total Trips",
            title="Payment Type Distribution",
            hole=0.45,
            template="plotly_dark"
        )
        st.plotly_chart(fig_payment, width="stretch")

    st.subheader("Passenger Count Data")
    st.dataframe(passenger_df, width="stretch")
    st.subheader("Payment Type Data")
    st.dataframe(payment_df, width="stretch")

    # -----------------------------------------------------
    # FARE AND DISTANCE ANALYSIS
    # -----------------------------------------------------
    st.divider()
    st.header("💰 Fare & Trip Distance Analysis")

    distance_query = f"""
        SELECT
            CASE
                WHEN trip_distance <= 0 THEN '0 or Invalid'
                WHEN trip_distance <= 1 THEN '0-1 miles'
                WHEN trip_distance <= 3 THEN '1-3 miles'
                WHEN trip_distance <= 5 THEN '3-5 miles'
                WHEN trip_distance <= 10 THEN '5-10 miles'
                ELSE 'Above 10 miles'
            END AS distance_range,
            COUNT(*) AS total_trips
        FROM curated_yellow_taxi
        WHERE {date_filter_sql}
          AND trip_distance IS NOT NULL
        GROUP BY 1
        ORDER BY
            CASE
                WHEN distance_range = '0 or Invalid' THEN 1
                WHEN distance_range = '0-1 miles' THEN 2
                WHEN distance_range = '1-3 miles' THEN 3
                WHEN distance_range = '3-5 miles' THEN 4
                WHEN distance_range = '5-10 miles' THEN 5
                ELSE 6
            END
    """
    distance_df = run_query(distance_query)
    distance_df.columns = ["Distance Range", "Total Trips"]

    fare_query = f"""
        SELECT
            CASE
                WHEN fare_amount < 0 THEN 'Negative Fare'
                WHEN fare_amount = 0 THEN 'Zero Fare'
                WHEN fare_amount <= 10 THEN '0-10 dollars'
                WHEN fare_amount <= 20 THEN '10-20 dollars'
                WHEN fare_amount <= 50 THEN '20-50 dollars'
                ELSE 'Above 50 dollars'
            END AS fare_range,
            COUNT(*) AS total_trips
        FROM curated_yellow_taxi
        WHERE {date_filter_sql}
          AND fare_amount IS NOT NULL
        GROUP BY 1
    """
    fare_df = run_query(fare_query)
    fare_df.columns = ["Fare Range", "Total Trips"]

    col1, col2 = st.columns(2)
    with col1:
        fig_distance = px.bar(
            distance_df,
            x="Distance Range",
            y="Total Trips",
            title="Trip Distance Distribution",
            template="plotly_dark"
        )
        st.plotly_chart(fig_distance, width="stretch")

    with col2:
        fig_fare = px.bar(
            fare_df,
            x="Fare Range",
            y="Total Trips",
            title="Fare Amount Distribution",
            template="plotly_dark"
        )
        st.plotly_chart(fig_fare, width="stretch")

    st.subheader("Distance Distribution Data")
    st.dataframe(distance_df, width="stretch")
    st.subheader("Fare Distribution Data")
    st.dataframe(fare_df, width="stretch")

except Exception as e:
    st.error(f"Dashboard error: {e}")
