# vediqx-bench-builds

Build scripts for the unmodified open-source apps in Vediqx's runtime benchmark. Each workflow run checks out one
app at a commit given by its full sha, exactly as published upstream, and tries to build it on a GitHub-hosted runner
with no secrets and no token permissions. Nothing here is modified app code, and nothing here is the benchmark: the
ground truth, the chosen pull requests and the scores live elsewhere, and are published after scoring. The shas built
here are a large mix that says nothing about which, if any, are in the benchmark.
