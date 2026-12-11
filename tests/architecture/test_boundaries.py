import ast
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "src"
PACKAGE = SOURCE / "notification_service"

FRAMEWORKS = {"fastapi", "starlette", "pydantic", "aiokafka", "httpx", "psycopg", "psycopg_pool"}
WEB_FRAMEWORKS = {"fastapi", "starlette"}
APPLICATION = SOURCE / "bootstrap" / "application"
APPLICATION_LIBRARIES = {"pycraftcore.logger.port", "pycraftcore.work_queue"}


def _imports(directory: Path) -> dict[Path, set[str]]:
    found: dict[Path, set[str]] = {}
    for path in directory.rglob("*.py"):
        modules: set[str] = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
            if isinstance(node, ast.Import):
                modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                modules.add(node.module)
        found[path] = modules
    return found


def _within(module: str, prefixes: set[str]) -> bool:
    return any(module == prefix or module.startswith(f"{prefix}.") for prefix in prefixes)


def _violations(directory: Path, forbidden: set[str], allowed: set[str] | None = None) -> list[str]:
    assert directory.is_dir(), f"{directory} does not exist"
    return [
        f"{path.relative_to(SOURCE)} imports {module}"
        for path, modules in _imports(directory).items()
        for module in modules
        if _within(module, forbidden) and not _within(module, allowed or set())
    ]


def test_the_domain_is_free_of_frameworks_and_outer_layers() -> None:
    forbidden = FRAMEWORKS | {
        "pycraftcore",
        "notification_service.application",
        "notification_service.adapter",
        "bootstrap",
    }
    assert _violations(PACKAGE / "domain", forbidden) == []


def test_the_application_depends_only_on_the_domain_and_ports() -> None:
    forbidden = FRAMEWORKS | {"pycraftcore", "notification_service.adapter", "bootstrap"}
    assert _violations(PACKAGE / "application", forbidden, APPLICATION_LIBRARIES) == []


def test_the_hexagon_never_imports_the_composition_root() -> None:
    assert _violations(PACKAGE, {"bootstrap"}) == []


def test_outbound_adapters_never_import_inbound_adapters() -> None:
    forbidden = {"notification_service.adapter.inbound"}
    assert _violations(PACKAGE / "adapter" / "outbound", forbidden) == []


def test_inbound_adapters_never_import_outbound_adapters_or_each_other() -> None:
    inbound = PACKAGE / "adapter" / "inbound"
    adapters = {path.name for path in inbound.iterdir() if (path / "__init__.py").is_file()}
    violations = [
        violation
        for adapter in sorted(adapters)
        for violation in _violations(
            inbound / adapter,
            {"notification_service.adapter.outbound"}
            | {f"notification_service.adapter.inbound.{other}" for other in adapters - {adapter}},
        )
    ]
    assert violations == []


def test_the_service_imports_no_web_framework() -> None:
    assert _violations(PACKAGE, WEB_FRAMEWORKS) == []


def test_only_the_application_imports_a_web_framework_in_bootstrap() -> None:
    application = f"{APPLICATION.relative_to(SOURCE)}/"
    outside = [
        violation
        for violation in _violations(SOURCE / "bootstrap", WEB_FRAMEWORKS)
        if not violation.startswith(application)
    ]
    assert outside == []


def test_nothing_imports_the_source_folder_as_a_package() -> None:
    assert _violations(SOURCE, {"src"}) == []
