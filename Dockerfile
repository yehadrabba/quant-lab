FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /lab
COPY pyproject.toml uv.lock ./
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt PIP_CERT=/etc/ssl/certs/ca-certificates.crt python -m pip install --no-cache-dir uv==0.13.9 && SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt uv sync --frozen --no-dev --extra postgres --no-cache && useradd --create-home -u 10001 lab && mkdir var && chown lab var
COPY --chown=lab:lab . .
ENV PATH="/lab/.venv/bin:$PATH" QL_HOME=/lab/var
USER lab
VOLUME ["/lab/var"]
CMD ["python","-m","quantlab","run"]
