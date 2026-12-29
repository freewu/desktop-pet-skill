# Local preview of the official website in docs/.
# Usage: just website [port]
website port="8000":
    @echo "Serving docs/ at http://localhost:{{port}}/"
    @cd docs && if command -v python3 >/dev/null 2>&1; then exec python3 -m http.server {{port}}; else exec python -m http.server {{port}}; fi
