#!/bin/zsh
# Takes the GitHub key from the clipboard, tries it, stores it in the Worker and empties the clipboard.
# The key is never printed and never written to a file. On an error it stays on the clipboard: GitHub shows it once.
set -euo pipefail
cd "${0:A:h}"
anahtar="$(pbpaste | tr -d '[:space:]')"
[[ $anahtar == github_pat_* ]] || { print -u2 -r -- "HATA: panoda GitHub anahtarı yok. Anahtarı kopyalayıp yeniden çalıştır."; exit 1; }
kod="$(print -r -- "header = \"Authorization: Bearer $anahtar\"" | curl -sS -K - -o /dev/null -w '%{http_code}' -X POST \
  -H 'Accept: application/vnd.github+json' -d '{"ref":"main"}' \
  https://api.github.com/repos/ysirin111/gunluk-liste/actions/workflows/guncelle.yml/dispatches)"
[[ $kod == 20? ]] || { print -u2 -r -- "HATA: GitHub anahtarı kabul etmedi ($kod). Depo seçimi ve Actions izni (Read and write) doğru mu?"; exit 1; }
print -rn -- "$anahtar" | WRANGLER_HIDE_BANNER=true pnpm dlx wrangler@4.177.0 secret put GITHUB_ANAHTARI
if [[ "$(pbpaste | tr -d '[:space:]')" == "$anahtar" ]]; then pbcopy < /dev/null; fi # not if something else was copied since
print -r -- "TAMAM: anahtar denendi ve kaydedildi."
