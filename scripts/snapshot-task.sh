#!/bin/sh
# Tarea programada de ECS Fargate: arranca el servidor en este mismo contenedor,
# espera a que responda y lanza el snapshot contra localhost. Asi el snapshot (que
# puede durar media hora) no pasa por App Runner, que corta las peticiones a los
# 120 s y congela la CPU del contenedor cuando no hay peticiones en vuelo.
set -u
npm run docker-start &
SERVER=$!

i=0
until node -e "fetch('http://localhost:3000/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"; do
  i=$((i+1))
  if [ "$i" -ge 60 ]; then
    echo "El servidor no ha arrancado en 120 s"
    kill "$SERVER" 2>/dev/null
    exit 1
  fi
  sleep 2
done

APP_PUBLIC_URL=http://localhost:3000 node scripts/run-snapshot.mjs
CODE=$?
kill "$SERVER" 2>/dev/null
exit $CODE
