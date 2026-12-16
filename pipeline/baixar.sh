#!/bin/bash
# Baixa legenda (manual en, senão auto en-orig) e data de cada vídeo das linhas DE..ATE de lista-videos.tsv.
# Se o YouTube barrar o seu IP, defina PROXY (ex.: PROXY=socks5h://127.0.0.1:40100).
# Uso: bash baixar.sh DE ATE  (rodar de <corpus>/_build). Grava subs/<id>.*.vtt e datas.tsv (id, upload_date).
A=${1:-1}; B=${2:-300}
sed -n "${A},${B}p" lista-videos.tsv | cut -f1 | while IFS= read -r id; do
  [[ -n "$id" ]] || continue
  recorded=
  if [[ -f datas.tsv ]]; then
    recorded=$(awk -F '\t' -v id="$id" '($1 "") == (id "") {
      if ($2 != "" && $2 != "ERRO") { date = $2; exit }
      date = "ERRO"
    } END { print date }' datas.tsv) || exit 1
  fi
  [[ -n "$recorded" && "$recorded" != ERRO ]] && continue

  if d=$(timeout 150 yt-dlp --js-runtimes node ${PROXY:+--proxy "$PROXY"} --skip-download \
      --write-subs --write-auto-subs --sub-langs 'en,en-orig' --sub-format vtt \
      -o "subs/%(id)s.%(ext)s" --print "%(upload_date)s" --no-simulate "https://youtu.be/$id" 2>>baixar.err); then
    d=${d##*$'\n'}
  else
    d=
  fi

  if [[ "$recorded" != ERRO ]]; then
    printf '%s\t%s\n' "$id" "${d:-ERRO}" >> datas.tsv || exit 1
  elif [[ -n "$d" && "$d" != ERRO ]]; then
    # Substitui o registro de falha sem duplicar o ID nem alterar as outras linhas.
    tmp=$(mktemp .datas.tsv.XXXXXX) || exit 1
    if ! awk -F '\t' -v id="$id" -v date="$d" '($1 "") == (id "") {
      if (!written++) printf "%s\t%s\n", id, date
      next
    } { print }' datas.tsv > "$tmp" ||
        ! chmod --reference=datas.tsv "$tmp" || ! mv -- "$tmp" datas.tsv; then
      rm -f -- "$tmp"
      exit 1
    fi
  fi
  sleep 2
done
