FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        nmap hping3 hydra slowhttptest curl mosquitto-clients iputils-ping dnsutils ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /