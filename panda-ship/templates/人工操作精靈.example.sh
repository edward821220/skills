#!/usr/bin/env bash
#
# 互動式人工操作精靈（由 panda-ship 產生）
# STAGES 標記以上為共用函式庫，請保持原樣，不要手動修改。
# 只需要在 STAGES 標記下方的 run_wizard() 內撰寫各階段步驟。

set -euo pipefail

# ──────────────────────────────────────────────────────────────────────────
# 共用精靈函式庫
# ──────────────────────────────────────────────────────────────────────────

if [[ -t 1 ]] && command -v tput >/dev/null 2>&1 && [[ "$(tput colors 2>/dev/null || echo 0)" -ge 8 ]]; then
  BOLD=$(tput bold || true); DIM=$(tput dim || printf '\033[2m'); RESET=$(tput sgr0 || true)
  BLUE=$(tput setaf 4 || true); GREEN=$(tput setaf 2 || true); YELLOW=$(tput setaf 3 || true)
else
  BOLD=""; DIM=""; RESET=""; BLUE=""; GREEN=""; YELLOW=""
fi

TOTAL_STAGES=0
_STAGE_INDEX=0
ENV_FILE="${ENV_FILE:-.env}"
ENV_ALLOWED=""
WRITTEN_ENV=()
WRITTEN_SECRET=()
WRITTEN_VAR=()
SKIPPED=()

_clear() {
  [[ -t 1 ]] || return 0
  if command -v tput >/dev/null 2>&1 && tput clear 2>/dev/null; then return 0; fi
  printf '\033[2J\033[3J\033[H'
}

banner() {
  _clear
  printf '\n%s%s  %s%s\n' "$BOLD" "$BLUE" "$1" "$RESET"
  printf '%s  共 %s 個步驟%s\n\n' "$DIM" "$TOTAL_STAGES" "$RESET"
  printf '%s  這個精靈會一步步帶你開瀏覽器完成手動設定，並把你貼回的值寫進設定檔。\n' "$DIM"
  printf '  隨時按 Ctrl-C 中斷都可以；重跑時已經存好的值會自動保留，按 Enter 就能沿用。%s\n' "$RESET"
  pause "準備好就按 Enter 開始"
}

stage() {
  _clear
  _STAGE_INDEX=$((_STAGE_INDEX + 1))
  printf '\n%s%s▸ 步驟 %s/%s · %s%s\n' \
    "$BOLD" "$BLUE" "$_STAGE_INDEX" "$TOTAL_STAGES" "$1" "$RESET"
}

say()  { printf '  %s\n' "$1"; }
step() { printf '  %s•%s %s\n' "$BLUE" "$RESET" "$1"; }
note() { printf '  %s%s%s\n' "$DIM" "$1" "$RESET"; }
warn() { printf '  %s⚠ %s%s\n' "$YELLOW" "$1" "$RESET"; }

open_url() {
  local url="$1"
  printf '  %s↗ 開啟網頁%s %s\n' "$GREEN" "$RESET" "$url"
  { if   command -v open         >/dev/null 2>&1; then open "$url"
    elif command -v xdg-open     >/dev/null 2>&1; then xdg-open "$url"
    elif command -v wslview      >/dev/null 2>&1; then wslview "$url"
    elif command -v explorer.exe >/dev/null 2>&1; then explorer.exe "$url"
    else false; fi
  } >/dev/null 2>&1 || warn "無法自動開瀏覽器，請手動開啟：$url"
}

pause() {
  printf '  %s%s%s ' "$DIM" "${1:-完成後按 Enter 繼續}" "$RESET"
  read -r _ || true
}

confirm() {
  local reply=""
  printf '  %s? %s [y/N] ' "$YELLOW" "$1"
  read -r reply || true
  [[ "$reply" =~ ^[Yy] ]]
}

enter_project() {
  cd "$1" || { warn "找不到專案目錄：$1"; exit 1; }
}

_env_allowed() {
  local rc=0
  if [[ -z "$ENV_ALLOWED" ]]; then
    ENV_ALLOWED=yes
    git check-ignore -q -- "$ENV_FILE" 2>/dev/null || rc=$?
    # 只有 1 代表在 repo 內且沒被忽略；128 是不在 repo 內
    if (( rc == 1 )); then
      warn "${ENV_FILE} 沒有被 git 忽略，寫進去的機密可能會被提交"
      confirm "仍要寫入嗎？" || ENV_ALLOWED=no
    fi
  fi
  [[ "$ENV_ALLOWED" == yes ]]
}

_existing() {
  [[ -f "$ENV_FILE" ]] || return 1
  local line value sq="'\\''"
  line=$(grep -E "^${1}=" "$ENV_FILE" | tail -n1) || return 1
  value="${line#*=}"
  if [[ "$value" == \'*\' ]]; then
    value="${value:1:${#value}-2}"
    value="${value//"$sq"/\'}"
  elif [[ "$value" == \"*\" ]]; then
    value="${value:1:${#value}-2}"
    [[ "$value" == *[\\\$\"]* ]] && return 2
  fi
  printf '%s' "$value"
}

ask() {
  local key="$1" prompt="$2" current input s=$'\001' e=$'\002' p rc=0 existing_rc=0
  current=$(_existing "$key") || existing_rc=$?
  p="  $s$BOLD$e$prompt$s$RESET$e "
  [[ -n "$current" ]] && p+="$s$DIM$e[按 Enter 沿用現值]$s$RESET$e "
  while :; do
    input=""
    read -e -r -p "$p" input || rc=1
    (( existing_rc == 2 && !rc )) && [[ -z "$input" ]] || break
    warn "無法安全解析 $ENV_FILE 裡的 ${key}，請重新貼上"
  done
  if (( rc )) && [[ -z "$input" ]]; then return 1; fi
  [[ -z "$input" && -n "$current" ]] && input="$current"
  printf -v "$key" '%s' "$input"
}

ask_secret() {
  local key="$1" prompt="$2" current input rc=0 existing_rc=0
  current=$(_existing "$key") || existing_rc=$?
  while :; do
    if [[ -n "$current" ]]; then
      printf '  %s%s%s %s[按 Enter 沿用現值，輸入不顯示]%s ' "$BOLD" "$prompt" "$RESET" "$DIM" "$RESET"
    else
      printf '  %s%s%s %s[輸入不顯示]%s ' "$BOLD" "$prompt" "$RESET" "$DIM" "$RESET"
    fi
    input=""
    read -rs input || rc=1
    printf '\n'
    (( existing_rc == 2 && !rc )) && [[ -z "$input" ]] || break
    warn "無法安全解析 $ENV_FILE 裡的 ${key}，請重新貼上"
  done
  if (( rc )) && [[ -z "$input" ]]; then return 1; fi
  [[ -z "$input" && -n "$current" ]] && input="$current"
  printf -v "$key" '%s' "$input"
}

write_env() {
  local key="$1" value="$2" tmp sq="'\\''"
  if ! _env_allowed; then
    SKIPPED+=("${ENV_FILE} 的 ${key}（先把 ${ENV_FILE} 加進 .gitignore 再重跑）")
    return 0
  fi
  [[ -e "$ENV_FILE" ]] || (umask 077 && : > "$ENV_FILE")
  chmod 600 "$ENV_FILE"
  tmp=$(mktemp)
  grep -vE "^${key}=" "$ENV_FILE" > "$tmp" || true
  printf "%s='%s'\n" "$key" "${value//\'/$sq}" >> "$tmp"
  cat "$tmp" > "$ENV_FILE"
  rm -f "$tmp"
  printf -v "$key" '%s' "$value"
  WRITTEN_ENV+=("$key")
  printf '  %s✓ 已寫入%s %s → %s\n' "$GREEN" "$RESET" "$key" "$ENV_FILE"
}

set_secret() {
  local name="$1" value="$2"
  if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
    if printf '%s' "$value" | gh secret set "$name" >/dev/null 2>&1; then
      WRITTEN_SECRET+=("$name")
      printf '  %s✓ 已寫入%s GitHub Secret %s\n' "$GREEN" "$RESET" "$name"
      return
    fi
  fi
  SKIPPED+=("GitHub Secret ${name}（請手動執行：gh secret set ${name}）")
  warn "略過 GitHub Secret ${name}：gh 尚未登入或不可用，稍後需手動補設"
}

set_var() {
  local name="$1" value="$2"
  if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
    if gh variable set "$name" --body "$value" >/dev/null 2>&1; then
      WRITTEN_VAR+=("$name")
      printf '  %s✓ 已寫入%s GitHub Variable %s\n' "$GREEN" "$RESET" "$name"
      return
    fi
  fi
  SKIPPED+=("GitHub Variable $name")
  warn "略過 GitHub Variable ${name}：gh 尚未登入或不可用，稍後需手動補設"
}

finish() {
  _clear
  printf '\n%s%s  ✓ 設定完成%s\n' "$BOLD" "$GREEN" "$RESET"
  (( ${#WRITTEN_ENV[@]} ))    && note "已寫入 ${ENV_FILE}（${#WRITTEN_ENV[@]} 項）：${WRITTEN_ENV[*]}"
  (( ${#WRITTEN_SECRET[@]} )) && note "已設定 GitHub Secret（${#WRITTEN_SECRET[@]} 項）：${WRITTEN_SECRET[*]}"
  (( ${#WRITTEN_VAR[@]} ))    && note "已設定 GitHub Variable（${#WRITTEN_VAR[@]} 項）：${WRITTEN_VAR[*]}"
  if (( ${#SKIPPED[@]} )); then
    printf '\n'; warn "以下項目需手動補齊："
    for s in "${SKIPPED[@]}"; do note "  - $s"; done
  fi
  printf '\n'
}

# ──────────────────────────────────────────────────────────────────────────
# STAGES：只改寫這個區塊。一個 stage 對應一個人工步驟，並更新 TOTAL_STAGES。
# ──────────────────────────────────────────────────────────────────────────

run_wizard() {

TOTAL_STAGES=2

enter_project "/Users/edward/Desktop/ultralearning"

banner "Cloudflare Workers 部署設定"

stage "Cloudflare：取得 Account ID 與部署 Token"
say "這一步會開啟 Cloudflare 後台，取得本機與 GitHub Actions 部署所需的憑證。"
open_url "https://dash.cloudflare.com/profile/api-tokens"
step "從網址列或右側欄複製你的 Account ID。"
ask CLOUDFLARE_ACCOUNT_ID "貼上 CLOUDFLARE_ACCOUNT_ID："
step "建立具 Workers Scripts Edit 與 D1 Edit 權限的 API Token 並複製。"
ask_secret CLOUDFLARE_API_TOKEN "貼上 CLOUDFLARE_API_TOKEN："
write_env CLOUDFLARE_ACCOUNT_ID "$CLOUDFLARE_ACCOUNT_ID"
write_env CLOUDFLARE_API_TOKEN "$CLOUDFLARE_API_TOKEN"
set_var CLOUDFLARE_ACCOUNT_ID "$CLOUDFLARE_ACCOUNT_ID"
set_secret CLOUDFLARE_API_TOKEN "$CLOUDFLARE_API_TOKEN"

stage "正式站：確認功能開關初始值"
say "確認正式環境的 HANDWRITING_V2 預設先關閉，等內部實測完再開啟。"
if confirm "是否將 HANDWRITING_V2=false 寫入本機 ${ENV_FILE}？"; then
  write_env HANDWRITING_V2 "false"
fi

finish
}

run_wizard "$@"; exit
