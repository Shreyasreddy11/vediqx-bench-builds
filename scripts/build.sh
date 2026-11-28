#!/usr/bin/env bash
# Builds one unmodified upstream checkout. Placeholder values only: no secret exists in this repository.
# Prints one line, "RESULT <app> <sha> pass" or "RESULT <app> <sha> fail:<stage>", and exits non-zero on a fail.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$1"
export CI=1 NEXT_TELEMETRY_DISABLED=1 SKIP_ENV_VALIDATION=1 HUSKY=0 TURBO_TELEMETRY_DISABLED=1
export DATABASE_URL=postgresql://placeholder:placeholder@127.0.0.1:5432/placeholder
export DATABASE_DIRECT_URL="$DATABASE_URL" DIRECT_URL="$DATABASE_URL"
export NEXTAUTH_SECRET=placeholder-not-a-secret NEXTAUTH_URL=http://127.0.0.1:3000 NEXT_PUBLIC_WEBAPP_URL=http://127.0.0.1:3000
export NEXT_PUBLIC_SUPABASE_URL=http://127.0.0.1:54321 NEXT_PUBLIC_SUPABASE_ANON_KEY=placeholder
fail() { echo "RESULT $APP $SHA fail:$1"; exit 1; }
n=0; while IFS= read -r -d '' kv; do export "$kv"; n=$((n + 1)); done < <(python3 -I "$here/placeholders.py" .)
echo "placeholders from the app's own .env example: $n names"
corepack enable >/dev/null 2>&1 || true
if [ -f pnpm-lock.yaml ]; then install="pnpm install --frozen-lockfile"; run="pnpm run"
elif [ -f yarn.lock ]; then install="yarn install --immutable"; run="yarn run"
elif [ -f package-lock.json ]; then install="npm ci"; run="npm run"
elif [ -f package.json ]; then install="npm install"; run="npm run"
else fail no-package-json; fi
$install || { [ "$install" = "yarn install --immutable" ] && yarn install --frozen-lockfile; } || fail install
node -e 'process.exit(require("./package.json").scripts?.build ? 0 : 1)' || fail no-build-script
$run build || fail build
echo "RESULT $APP $SHA pass"
