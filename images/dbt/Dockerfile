# DBT_BASE_IMAGE and the adjacent wheelhouse are supplied by the approved build contract.
ARG DBT_BASE_IMAGE
FROM ${DBT_BASE_IMAGE}

WORKDIR /opt/warehouse
COPY requirements.lock /opt/locked/requirements.lock
COPY wheelhouse/ /opt/locked/wheels/
RUN --network=none python3 -m venv /opt/dbt \
    && /opt/dbt/bin/python -m pip --isolated install --require-hashes --no-index \
        --find-links=/opt/locked/wheels -r /opt/locked/requirements.lock \
    && rm -rf /opt/locked \
    && chown 65532:65532 /opt/warehouse

COPY --chown=65532:65532 project/ /opt/warehouse/
ENV PATH="/opt/dbt/bin:${PATH}" HOME=/tmp PYTHONDONTWRITEBYTECODE=1
USER 65532:65532
ENTRYPOINT ["/opt/dbt/bin/dbt"]
CMD ["build"]
