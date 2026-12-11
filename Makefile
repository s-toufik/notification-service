venv: ## Create the virtual environment
	uv venv

install: ## Install the runtime dependencies
	uv sync

install_dev: ## Install the runtime and development dependencies
	uv sync --group dev

update_dependency: ## Upgrade the lock file (PACKAGE=name for one package)
ifdef PACKAGE
	uv lock --upgrade-package $(PACKAGE)
else
	uv lock --upgrade
endif
	uv sync

test: ## Run the tests
	uv run pytest --disable-warnings

lint: ## Run the linter
	uv run ruff check .

imports: ## Check the import contracts
	uv run lint-imports .importlinter

fix: ## Fix what the linter can
	uv run ruff check --fix .

format: ## Format the code
	uv run ruff format .

typecheck: ## Run the type checker
	uv run ty check

check: ## Format check, lint, type check and test
	uv run ruff format --check .
	$(MAKE) lint
	$(MAKE) imports
	$(MAKE) typecheck
	$(MAKE) test

run: ## Serve the API, the Kafka intake and the delivery workers on port 8004
	uv run granian --interface asgi --factory --host 0.0.0.0 --port 8004 --access-log --access-log-fmt '%(addr)s %(method)s %(path)s %(status)d %(dt_ms).1fms' bootstrap.application.notification_application:create_notification_application

build: ## Build the wheel
	rm -rf dist src/*.egg-info
	uv build

docker_build: ## Build the image
	docker build -f devops/docker/Dockerfile -t notification-service:local .

help: ## List the targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-20s %s\n", $$1, $$2}'
