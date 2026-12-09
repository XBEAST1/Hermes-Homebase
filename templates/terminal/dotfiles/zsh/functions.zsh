# -----------------------------
# MKCD (create + enter folder)
# -----------------------------
mkcd() {
  mkdir -p "$1" && cd "$1"
}

# -----------------------------
# GIT INIT QUICK START
# -----------------------------
ginit() {
  git init
  git add .
  git commit -m "init"
}

# -----------------------------
# FAST PORT KILL
# -----------------------------
killport() {
  lsof -ti:"$1" | xargs kill -9
}

# -----------------------------
# EXTRACT ANY ARCHIVE
# -----------------------------
extract() {
  if [ -f "$1" ]; then
    case "$1" in
      *.tar.bz2) tar xjf "$1" ;;
      *.tar.gz) tar xzf "$1" ;;
      *.zip) unzip "$1" ;;
      *) echo "Unknown format" ;;
    esac
  else
    echo "File not found"
  fi
}
