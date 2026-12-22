FROM apache/airflow:2.10.5-python3.11

USER root
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /opt/airflow/app && chown airflow:root /opt/airflow/app
USER airflow
WORKDIR /opt/airflow/app

COPY --chown=airflow:root requirements.txt pyproject.toml README.md LICENSE ./
COPY --chown=airflow:root src ./src
COPY --chown=airflow:root dbt ./dbt
COPY --chown=airflow:root airflow/dags /opt/airflow/dags

RUN pip install --no-cache-dir \
      --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.11.txt" \
      "apache-airflow-providers-postgres==6.0.0" \
      -r requirements.txt \
      .

# dbt and Airflow require different protobuf versions. Only the dbt executable
# is linked into the Airflow path, leaving the scheduler interpreter unchanged.
RUN python -m venv /opt/airflow/app/dbt-env && \
    /opt/airflow/app/dbt-env/bin/python -m pip install --no-cache-dir \
      "dbt-core>=1.9,<1.11" "dbt-postgres>=1.9,<1.11" && \
    ln -s /opt/airflow/app/dbt-env/bin/dbt /home/airflow/.local/bin/dbt

ENV PYTHONPATH=/opt/airflow/app/src \
    DBT_PROFILES_DIR=/opt/airflow/app/dbt \
    DBT_PROJECT_DIR=/opt/airflow/app/dbt
