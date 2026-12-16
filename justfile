# list the available commands
default:
    @just --list

# build the docs into _build/html; warnings fail the build
build-docs:
    rm -rf _build/html
    uv run --project docs sphinx-build -E -W --keep-going -b dirhtml docs _build/html

# preview the docs at http://127.0.0.1:8000, rebuilding on changes
serve-docs:
    uv run --project docs sphinx-autobuild -b dirhtml docs _build/html --ignore "**/.venv/**"
