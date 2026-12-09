# NYC Yellow Taxi Analytics

An end-to-end data engineering and analytics project that processes NYC Yellow Taxi trip data on AWS and presents interactive insights through a Streamlit dashboard.


## 🚀 Live Dashboard

[**View NYC Yellow Taxi Analytics Dashboard**](https://nyc-yellow-taxi-analytics.streamlit.app/)

An interactive dashboard analyzing 3.47M+ NYC Yellow Taxi trip records using AWS and Python.


## Project overview

This project demonstrates a cloud-based data workflow using **Amazon S3, AWS Glue, Amazon Athena, Python, and Streamlit**. Raw taxi data is stored in S3, transformed into a curated dataset through AWS Glue, cataloged for querying, and analyzed with Athena. The Streamlit application provides an interactive dashboard with date filtering and multiple visual analyses.

## Architecture

```mermaid
flowchart LR
    A["NYC Yellow Taxi data"] --> B["Amazon S3<br/>Raw data"]
    B --> C["AWS Glue ETL"]
    C --> D["Amazon S3<br/>Curated data"]
    D --> E["AWS Glue Crawler<br/>Data Catalog"]
    E --> F["Amazon Athena"]
    F --> G["Python + PyAthena"]
    G --> H["Streamlit Dashboard"]
```

## AWS services and technologies

| Technology | Purpose |
|---|---|
| Amazon S3 | Stores raw data, curated data, and Athena query results |
| AWS Glue ETL | Transforms raw taxi data into a curated dataset |
| AWS Glue Crawler and Data Catalog | Discovers and catalogs the curated dataset |
| Amazon Athena | Runs SQL queries against the curated data in S3 |
| Python and PyAthena | Connects the dashboard to Athena and processes query results |
| Streamlit | Provides the interactive analytics dashboard |
| Pandas | Organizes query results for analysis |
| Plotly | Creates interactive charts |

## Dashboard features

- Select a pickup-date range to filter the analysis.
- KPI cards for total trips, average fare, average trip distance, and total revenue.
- Monthly trip trends.
- Top 10 pickup zones and drop-off zones.
- Borough-wise pickup distribution.
- Interactive borough explorer.
- Pickup-versus-drop-off zone comparison.
- Passenger-count and payment-type analysis.
- Fare and trip-distance distributions.

All dashboard analyses use the selected pickup-date range.

## Dashboard screenshots

Add the following screenshots to a folder named `screenshots` in the repository. Use these exact filenames so the images render below:

### Dashboard overview

![NYC Yellow Taxi dashboard overview](screenshots/dashboard-overview.png)

### Monthly trip trends

![Monthly Yellow Taxi trip trends](screenshots/monthly-trip-trends.png)

### Borough-wise trip distribution

![Borough-wise trip distribution](screenshots/borough-distribution.png)

## Data and AWS configuration

The project was configured with the following AWS resources:

| Resource | Configuration |
|---|---|
| AWS Region | `ap-southeast-2` |
| S3 bucket | `nyc-taxi-dataset-006` |
| Raw Yellow Taxi data | `s3://nyc-taxi-dataset-006/raw/yellow-taxi/` |
| Raw taxi-zone data | `s3://nyc-taxi-dataset-006/raw/taxi-zone/` |
| Curated data | `s3://nyc-taxi-dataset-006/curated/yellow-taxi/` |
| Athena query results | `s3://nyc-taxi-dataset-006/athena-query-results/` |
| Glue database | `nyc_taxi_db` |
| Athena table used by the dashboard | `curated_yellow_taxi` |
| Athena workgroup | `primary` |

The curated dataset is partitioned by pickup year and pickup month.

> **Note:** These values describe the current project configuration. If you recreate the project in another AWS account or region, update the bucket, database, table, and region settings accordingly.

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/Prabhat2802/NYC-Taxi-Streamlit.git
cd NYC-Taxi-Streamlit
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure AWS credentials

The local application uses the standard AWS credential chain. One option is to configure the AWS CLI:

```bash
aws configure
```

Enter credentials for an IAM user or role with the required access. Do not put access keys in source code, commit them to Git, or share them publicly.

The IAM identity needs permissions to:
- Start and inspect Athena queries and retrieve query results.
- Read the Glue Data Catalog database and table metadata.
- Read the curated S3 dataset.
- Write to the S3 Athena query-results location.

Use least-privilege IAM permissions and restrict access to the required resources.

### 5. Run the dashboard

```bash
streamlit run app.py
```

Streamlit will display a local URL in the terminal, usually `http://localhost:8501`.

## Deploy on Streamlit Community Cloud

1. Push the project to a GitHub repository.
2. Create an app at [Streamlit Community Cloud](https://share.streamlit.io/).
3. Select this repository, the `main` branch, and `app.py` as the main file.
4. Open the app's **Settings → Secrets** section.
5. Add AWS credentials in TOML format:

```toml
[aws]
aws_access_key_id = "YOUR_AWS_ACCESS_KEY_ID"
aws_secret_access_key = "YOUR_AWS_SECRET_ACCESS_KEY"
# Optional: include only when using temporary AWS credentials
# aws_session_token = "YOUR_AWS_SESSION_TOKEN"
```

6. Save the secrets and allow the app to restart.

Keep credentials in Streamlit Secrets or another secure secret manager. Never add real credentials to this README, Python files, screenshots, or GitHub.

## Repository structure

```text
NYC-Taxi-Streamlit/
├── app.py
├── test_athena.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Important considerations

- The dashboard queries Amazon Athena, so the AWS resources must exist and be accessible for the app to work.
- Athena query results require a writable S3 staging location.
- The dashboard filters records by **pickup timestamp**, including in drop-off and pickup-versus-drop-off analyses.
- Query costs may apply when using Amazon Athena and S3. Review AWS pricing and monitor usage.
- Do not commit `.env` files, AWS credential files, Streamlit secrets, or access keys.

## Future improvements

- Add automated business insights and anomaly explanations.
- Add CSV/Excel report downloads.
- Add data-quality checks and monitoring to the ETL workflow.
- Improve dashboard layout and accessibility.
- Add automated tests and CI/CD.

## Author

**Prabhat Verma**

GitHub: [Prabhat2802](https://github.com/Prabhat2802)

---

*Built as a hands-on project to practice AWS data engineering, SQL analytics, and Python dashboard development.*
