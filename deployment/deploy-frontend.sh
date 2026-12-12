#!/bin/bash

set -euo pipefail

cd "$HOME/servicedesk-ai/frontend"

echo "Validating frontend..."
npm run lint

echo "Building frontend..."
npm run build

echo "Deploying to Apache..."
sudo rsync -a --delete dist/ /var/www/servicedesk-ai/

echo "Deployment successful!"
