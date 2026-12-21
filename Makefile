.PHONY: clean translations-update translations-release translations-check test

-include variables.mk

RUFF ?= poetry run ruff

PACKAGE_NAME=nitrokeyapp

PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring

ALL: init build

# setup environment
init: update-venv

update-venv:
	poetry sync --without=deploy

# clean environment
semi-clean:
	rm -rf **/__pycache__
	rm -rf build/
	rm -rf dist/

clean: semi-clean
	poetry env remove --all
	rm -rf .mypy_cache

# translations
translations-update:
	poetry run python ci-scripts/update-translations.py update

translations-release:
	poetry run python ci-scripts/update-translations.py release

translations-check:
	poetry run python ci-scripts/update-translations.py check

test: translations-check
	QT_QPA_PLATFORM=offscreen poetry run python -m unittest discover -s tests -v

# build
build: translations-release
	poetry build

build-pyinstaller-onefile: translations-release
	poetry run pyinstaller ci-scripts/linux/pyinstaller/nitrokey-app-onefile.spec

build-pyinstaller-onedir: translations-release
	poetry run pyinstaller ci-scripts/linux/pyinstaller/nitrokey-app-onedir.spec

# code checks
check-format:
	$(RUFF) format --check $(PACKAGE_NAME)/

check-style:
	$(RUFF) check $(PACKAGE_NAME)/

check-typing:
	poetry run mypy $(PACKAGE_NAME)/

check: check-format check-style check-typing translations-check

fix:
	$(RUFF) format $(PACKAGE_NAME)/
	$(RUFF) check --fix $(PACKAGE_NAME)/
