FROM ubuntu:24.04
LABEL role="app-api" project="infra-segmentation-lab"

ENV DEBIAN_FRONTEND=noninteractive

# Legitimate internal API — the only thing the public zone is allowed to
# talk to in net-app (see ARCHITECTURE.md §4). Never the attack target
# itself; it exists so that "reach the API" vs "reach the DB directly" is a
# meaningful, testable distinction (scenario 2, docs/attacks).
## iproute2: see docker/edge-proxy/Dockerfile for why every zone host needs it.
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-pip curl iproute2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY docker/app-api/requirements.txt .
RUN pip3 install --break-system-packages --no-cache-dir -r requirements.txt
COPY docker/app-api/app.py .

EXPOSE 8080
CMD ["python3", "app.py"]
