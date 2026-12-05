
from pyathena import connect

conn = connect(
    s3_staging_dir="s3://nyc-taxi-dataset-006/athena-query-results/",
    region_name="ap-southeast-2",
    schema_name="nyc_taxi_db",
    work_group="primary"
)

cursor = conn.cursor()

query = """
SELECT
    date_format(tpep_pickup_datetime, '%Y-%m') AS actual_month,
    pickup_year,
    pickup_month,
    COUNT(*) AS total_trips,
    MIN(tpep_pickup_datetime) AS first_pickup,
    MAX(tpep_pickup_datetime) AS last_pickup
FROM curated_yellow_taxi
GROUP BY
    date_format(tpep_pickup_datetime, '%Y-%m'),
    pickup_year,
    pickup_month
ORDER BY actual_month
"""

cursor.execute(query)

print("\n===== MONTHLY DATA VALIDATION =====")

for row in cursor.fetchall():
    print(row)
