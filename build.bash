#!/bin/bash
# - Verify you are in `VENV`
which python3
read -p "Are we in our VENV? (y/n): " confirm
echo "Checking __init__.py"
cat ./gap/__init__.py | grep -e __version__ -e version_info
if [ "$confirm" = "y" ]; then
    # Generate a build based upon our pypyoject.toml
    # rm -r ./dist
    uv build
    read -p "Set Version (vX.X.X): " version
    echo "Results:" "$version"
    # The tag has to match `__version__`, or the release ships a different version than it's tagged as.
    init_version="$(grep -m 1 '^__version__' ./gap/__init__.py | cut -d '"' -f 2)"
    if [ "$version" != "v$init_version" ]; then
        echo "Version mismatch: you typed $version, but gap/__init__.py has v$init_version. Aborting..."
        exit 1
    fi
    read -p "Set Tag Notes: " notes
    echo "Results:" "$notes"
    git tag -a "$version" -m "$notes"
    git push --follow-tags
else
    echo "Aborting..."
fi
