#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
mkdir -p .hydradb/store
if [ ! -s .hydradb/auth-token ]; then openssl rand -hex 32 >.hydradb/auth-token; fi
if docker inspect spectra-hydra >/dev/null 2>&1; then
  docker start spectra-hydra >/dev/null
else
  docker run -d --name spectra-hydra -p 127.0.0.1:7687:7687 -p 127.0.0.1:9090:9090 \
    -v "$PWD/.hydradb/store:/data" -v "$PWD/.hydradb/auth-token:/run/secrets/auth-token:ro" \
    -e CLOUD_PROVIDER=local -e LOCAL_PATH=/data -e GRAPH_NAMESPACE=default -e GRAPH_ID=default \
    -e GRAPH_CELL_ID=cell-0 -e GRAPH_CELLS=cell-0 -e GRAPH_NODE_ID=node-0 \
    -e GRAPH_ADVERTISED_BOLT_ADDR=127.0.0.1:7687 -e GRAPH_BOLT_NODE_ADDRESSES=node-0=127.0.0.1:7687 \
    -e GRAPH_AUTH_TOKEN_FILE=/run/secrets/auth-token -e GRAPH_ALLOW_PLAINTEXT=true ghcr.io/hydra-db/hydradb:0.5.0
fi
for n in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:9090/readyz 2>/dev/null; then exit 0; fi
  sleep 1
done
docker logs --tail 15 spectra-hydra
exit 1
