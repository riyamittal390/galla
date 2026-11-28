#!/usr/bin/env bash
set -e

# 1. README
git add README.md
git commit -m "Add zero-key Docker & Railway deployment guide to README"

# 2. Offline NLU
git add backend/local_nlu.py
git commit -m "Add offline NLU fallback implementation (local_nlu.py)"

# 3. Docker compose
git add docker-compose.yml
git commit -m "Add docker-compose.yml for single-command startup"

# 4. Backend updates
git add backend/db.py backend/llm_proxy.py backend/main.py backend/prompts.py backend/tools.py
git commit -m "Update backend modules to use local NLU when OPENAI_API_KEY missing"

# 5. Test for NLU
git add scripts/test_local_nlu.py
git commit -m "Add unit tests for offline NLU"

# 6. UI component
git add web/src/components/CustomerDrawer.jsx
git commit -m "Add CustomerDrawer component for ledger view"

# 7. Register UI kinds
git add web/src/components/kinds.js
git commit -m "Register new UI kinds for CustomerDrawer"

# 8. Dashboard & ShopApp tweaks
git add web/src/pages/Dashboard.jsx web/src/pages/ShopApp.jsx
git commit -m "Update Dashboard and ShopApp UI to reflect new features"

# 9. Smoke test script
git add scripts/smoke_offline.sh
git commit -m "Update smoke test to run zero-key flow"

# 10. Dockerfile adjustments
git add Dockerfile
git commit -m "Ensure Dockerfile builds backend and frontend correctly"

# 11. Misc scripts / docs
git add scripts/fake_openai.py scripts/test_tools.py scripts/smoke_offline.sh
git commit -m "Clean up scripts and docs"

# 12. Tag release
git tag -a v1.0-zero-key -m "Zero-key Docker & Railway ready"
