#!/usr/bin/env bash
# Builds one unmodified upstream checkout. Placeholder values only: no secret exists in this repository.
# Prints one line, "RESULT <app> <sha> pass" or "RESULT <app> <sha> fail:<stage>", and exits non-zero on a fail.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$1"
export CI=1 NEXT_TELEMETRY_DISABLED=1 SKIP_ENV_VALIDATION=1 HUSKY=0 TURBO_TELEMETRY_DISABLED=1
export DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/app
export DATABASE_DIRECT_URL="$DATABASE_URL" DIRECT_URL="$DATABASE_URL"
export NEXTAUTH_SECRET=placeholder-not-a-secret NEXTAUTH_URL=http://127.0.0.1:3000 NEXT_PUBLIC_WEBAPP_URL=http://127.0.0.1:3000
export NEXT_PUBLIC_SUPABASE_URL=http://127.0.0.1:54321 NEXT_PUBLIC_SUPABASE_ANON_KEY=placeholder
fail() { echo "RESULT $APP $SHA fail:$1"; exit 1; }
n=0; while IFS= read -r -d '' kv; do export "$kv"; n=$((n + 1)); done < <(python3 -I "$here/placeholders.py" .)
echo "placeholders from the app's own .env example: $n names"
# COREPACK UPDATED FIRST (v2): the one bundled with older Node can't verify npm's newer signing keys ("Cannot find
# matching keyid"), a tooling bug that is no commit's own.
npm install -g corepack@latest >/dev/null 2>&1 || true
corepack enable >/dev/null 2>&1 || true
export npm_config_python="$(command -v python3)"   # v3: the job's Python 3.10, for node-gyp
# THE INSTALL, the same rule for every commit (decided 28 Nov, before any result was read): the lockfile-exact
# install first; if the committed lockfile has drifted from package.json, the plain install a developer would run,
# once. No --legacy-peer-deps or --force: a dependency conflict is the commit's own. Which one ran is printed.
if [ -f pnpm-lock.yaml ]; then strict="pnpm install --frozen-lockfile"; loose="pnpm install --no-frozen-lockfile"; run="pnpm run"
elif [ -f yarn.lock ]; then strict="yarn install --immutable"; loose="env YARN_ENABLE_IMMUTABLE_INSTALLS=false yarn install"; run="yarn run"
elif [ -f package-lock.json ]; then strict="npm ci"; loose="npm install"; run="npm run"
elif [ -f package.json ]; then strict="npm install"; loose=""; run="npm run"
else fail no_package_json; fi
if $strict; then echo "INSTALL strict"
elif [ -n "$loose" ] && { rm -rf node_modules; $loose; }; then echo "INSTALL fallback"
else fail install; fi
# THE BUILD SCRIPT (v3): "build" where the commit has one; else the app's own whole-repo build that apps.json names for
# every commit of that app alike (hoppscotch's root builds with "generate"); else there is none, the commit's own.
script=build
node -e 'process.exit(require("./package.json").scripts?.build ? 0 : 1)' || script="${FALLBACK_BUILD:-}"
[ -n "$script" ] && S="$script" node -e 'process.exit(require("./package.json").scripts?.[process.env.S] ? 0 : 1)' || fail no_build_script
echo "BUILD SCRIPT $script"
# THE SEED (v2): every committed Prisma schema with migrations applies them to the empty database, before the build.
# A schema whose migrations don't apply is the commit's own failure.
while IFS= read -r -d '' schema; do
  [ -d "$(dirname "$schema")/migrations" ] || continue
  # v3c: FROM THE SCHEMA'S OWN PACKAGE, as its package scripts run it: there Prisma finds the CLI its package installed
  # (pnpm doesn't hoist it to the root), and the root .env and the package's linked one are the same path.
  pkg=$(dirname "$schema"); while [ "$pkg" != "." ] && [ ! -f "$pkg/package.json" ]; do pkg=$(dirname "$pkg"); done
  rel=$(python3 -I -c 'import os,sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))' "$schema" "$pkg")
  # No Prisma CLI in that package is the harness's to fix, so it gets its own stage, never "migrate".
  (cd "$pkg" && npx --no-install prisma --version >/dev/null 2>&1) || fail no_prisma_cli
  (cd "$pkg" && npx --no-install prisma migrate deploy --schema "$rel") || fail migrate
  echo "MIGRATED $schema"
done < <(find . -name schema.prisma -not -path "*/node_modules/*" -print0)
$run "$script" || fail build
echo "RESULT $APP $SHA pass"
