# -----------------------------
# BASIC NAVIGATION
# -----------------------------
alias ll="eza -la --git --icons"
alias ls="eza --icons"
alias cd..="cd .."
alias cd='z'
alias zr='zoxide remove .'

# -----------------------------
# GIT
# -----------------------------
alias g="git"
alias gs="git status"
alias gl="git pull"
alias gp="git push"
alias gc="git commit -m"
alias gco="git checkout"
alias gb="git branch"
alias glog="git log --oneline --graph --decorate --all"

# -----------------------------
# DEV
# -----------------------------
alias c="clear"
alias venv="python3 -m venv .venv"
alias venvact="source .venv/bin/activate"

# -----------------------------
# DOCKER
# -----------------------------
alias dps="docker ps"
alias dcu="docker compose up"
alias dcd="docker compose down"

# -----------------------------
# SAFETY
# -----------------------------
alias rm="rm -i"

# -----------------------------
# RTK (Rust Token Killer) interceptors
# -----------------------------
if command -v rtk >/dev/null 2>&1; then
  alias git="rtk git"
  alias pytest="rtk pytest"
  alias vitest="rtk vitest"
  alias cargo="rtk cargo"
  alias tsc="rtk tsc"
fi
