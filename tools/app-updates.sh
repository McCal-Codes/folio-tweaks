#!/usr/bin/env bash
# Opens a pull request for every listed app whose maker has published a newer release. .github/workflows/app-updates.yml
# runs it. Each app is worked on in its own temporary copy of main, so this checkout is never changed and one app's
# trouble doesn't stop the others.
set -uo pipefail
summary="${GITHUB_STEP_SUMMARY:-/dev/stdout}"
work="$(mktemp -d)"
trouble=0

say() { echo "- $*" >> "$summary"; }

# One app, from inside its own copy. Fails when a person should look at it.
one() {
  local folder="$1" app said name version url page branch
  app="$(basename "$folder")"
  if ! said="$(python3 tools/app-release.py "$folder" --latest 2>&1)"; then
    say "$app: $(tail -n 1 <<< "$said")"
    return 1
  fi
  if git diff --quiet; then
    say "$app: up to date"
    return 0
  fi

  # The checks a pull request gets, run here because one opened by this job doesn't start them itself.
  if ! python3 tools/build.py --no-sign || ! python3 tools/app-release.py "$folder" --check; then
    say "$app: the new listing doesn't pass the checks"
    return 1
  fi

  name="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["name"])' "$folder/manifest.json")"
  version="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["version"])' "$folder/manifest.json")"
  url="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["url"])' "$folder/app.json")"
  page="${url%/*}"
  page="${page/\/releases\/download\//\/releases\/tag\/}"
  branch="app-update/$app-$version"
  if git ls-remote --exit-code --heads origin "$branch" > /dev/null; then
    say "$app: $branch was already pushed, so it is left to a maintainer"
    return 0
  fi
  git checkout -q -b "$branch"
  git add "$folder"
  git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
    commit -q -m "$name $version" || return 1
  if ! git push -q origin "$branch"; then
    say "$app: could not push $branch"
    return 1
  fi
  printf '%s\n' \
    "$name $version, from its maker's [GitHub release]($page)." "" \
    "The link, checksum, signer and version code were read from the APK. It is signed by a certificate the listing already named, and it passed the checks every pull request gets." "" \
    "Before merging, read the changelog entry and what changed in the app. Merging offers the update to everyone with this source." > "$work/body.md"
  if gh pr create --base main --head "$branch" --title "$name $version" --body-file "$work/body.md"; then
    say "$app: opened a pull request for $version"
  else
    say "$app: $version is ready, [open the pull request]($GITHUB_SERVER_URL/$GITHUB_REPOSITORY/compare/main...$branch?expand=1)"
  fi
}

for listed in packages/*/app.json; do
  folder="$(dirname "$listed")"
  app="$(basename "$folder")"
  # Someone, often the maker, may have sent this update already.
  if ! sent="$(gh pr list --state open --limit 100 --json files --jq "[.[] | select(any(.files[]; .path == \"$listed\"))] | length")"; then
    say "$app: could not read the open pull requests"
    trouble=1
    continue
  fi
  if [ "$sent" != 0 ]; then
    say "$app: an open pull request already changes it"
    continue
  fi
  git worktree add -q --detach "$work/$app" HEAD && (cd "$work/$app" && one "$folder") || trouble=1
done
exit "$trouble"
