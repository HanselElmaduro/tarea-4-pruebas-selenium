import os
import secrets
import threading
import time
from base64 import b64encode
from pathlib import Path

import pytest
import pytest_html
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from werkzeug.serving import make_server

from inventario import create_app


def pytest_addoption(parser):
    parser.addoption("--visible", action="store_true", help="Muestra Chrome durante las pruebas.")
    parser.addoption("--pausa-demo", type=float, default=0, help="Espera entre acciones para ver la ejecución.")


@pytest.fixture(scope="session")
def demo_password():
    return secrets.token_hex(4)


@pytest.fixture(scope="session")
def base_url(demo_password):
    app = create_app(demo_password)
    server = make_server("127.0.0.1", 0, app)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        worker.join()


@pytest.fixture
def browser(request):
    options = Options()
    options.add_argument("--window-size=1440,1000")
    options.add_argument("--lang=es-DO")
    if not request.config.getoption("--visible"):
        options.add_argument("--headless=new")
    binary = os.getenv("CHROME_BINARY")
    if binary:
        options.binary_location = binary
    driver_path = os.getenv("CHROMEDRIVER")
    with webdriver.Chrome(service=Service(executable_path=driver_path), options=options) as driver:
        driver.set_page_load_timeout(15)
        yield driver


@pytest.fixture
def pause_demo(request):
    seconds = max(0, request.config.getoption("--pausa-demo"))
    return lambda: time.sleep(seconds) if seconds else None


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or "browser" not in item.funcargs:
        return

    driver = item.funcargs["browser"]
    folder = item.config.rootpath / "evidencias" / "capturas"
    folder.mkdir(parents=True, exist_ok=True)
    try:
        screenshot = driver.get_screenshot_as_png()
    except WebDriverException as error:
        if report.passed:
            report.outcome = "failed"
            report.longrepr = f"No se pudo capturar evidencia de {item.name}: {error.msg}"
        else:
            report.sections.append(("Captura de pantalla", error.msg))
        return

    path = Path(folder, f"{item.name}.png")
    path.write_bytes(screenshot)
    embedded = b64encode(screenshot).decode("ascii")
    report.extras = [*getattr(report, "extras", []), pytest_html.extras.png(embedded, name=path.name)]
