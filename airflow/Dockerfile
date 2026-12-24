FROM node:22-bookworm-slim AS node
FROM apache/airflow:3.4.0-python3.12
COPY --chown=airflow:root airflow/requirements.txt /tmp/airflow-requirements.txt
COPY --chown=airflow:root airflow/constraints-tested.txt /tmp/airflow-constraints.txt
RUN pip install --no-cache-dir -r /tmp/airflow-requirements.txt -c /tmp/airflow-constraints.txt
USER root
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm && python -m venv /opt/research
COPY requirements.txt /tmp/lst-requirements.txt
RUN /opt/research/bin/pip install --no-cache-dir -r /tmp/lst-requirements.txt
RUN install -d -m 0755 -o airflow -g root /run/lst-status
USER airflow
