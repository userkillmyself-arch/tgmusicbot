#!/bin/bash
# Deploys the music bot: checks Docker, asks for a bot token, builds and starts the container.
set -euo pipefail

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
info() { echo -e "${GREEN}$1${NC}"; }
warn() { echo -e "${YELLOW}$1${NC}"; }
err()  { echo -e "${RED}$1${NC}"; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if ! command -v docker &> /dev/null; then
    err "Docker not found. Install Docker (Desktop or Engine) and run this script again."
    exit 1
fi

if ! docker info &> /dev/null; then
    err "Docker daemon is not running. Start Docker and try again."
    exit 1
fi

if [ ! -f .env ]; then
    warn "Enter your bot token from @BotFather:"
    read -rs BOT_TOKEN
    echo
    if [ -z "$BOT_TOKEN" ]; then
        err "Token cannot be empty."
        exit 1
    fi
    echo "BOT_TOKEN=$BOT_TOKEN" > .env
else
    info ".env already exists, using the saved token."
fi

info "Building image..."
docker compose build

info "Starting container..."
docker compose up -d

info "Done."
echo "Project folder: $SCRIPT_DIR"
echo "Logs:           docker compose logs -f"
echo "Stop:           docker compose down"
