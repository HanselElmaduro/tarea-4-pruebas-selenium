import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as expected
from selenium.webdriver.support.ui import WebDriverWait

from inventario import DEMO_USER


class InventarioUI:
    def __init__(self, browser, base_url, pause, demo_password):
        self.browser = browser
        self.base_url = base_url
        self.wait = WebDriverWait(browser, 5)
        self.pause = pause
        self.demo_password = demo_password

    def element(self, css):
        return self.wait.until(expected.visibility_of_element_located((By.CSS_SELECTOR, css)))

    def click(self, css):
        self.element(css).click()
        self.pause()

    def write(self, css, text):
        element = self.element(css)
        element.clear()
        if text != "":
            element.send_keys(str(text))
        self.pause()
        return element

    def open_inventory(self):
        self.browser.get(self.base_url + "/")
        self.pause()

    def sign_in(self, password=None):
        self.open_inventory()
        self.write('[name="username"]', DEMO_USER)
        password_input = self.write('[name="password"]', self.demo_password if password is None else password)
        self.click("#sign-in")
        return password_input

    def fill_product(self, **fields):
        for name, value in fields.items():
            self.write(f'#product-form [name="{name}"]', value)

    def register(self, code="REP-001", name="Cable USB", category="Accesorios", quantity=4, price="120.50"):
        self.fill_product(code=code, name=name, category=category, quantity=quantity, price=price)
        self.click("#save-product")
        self.expect_notice("Producto registrado.")

    def expect_notice(self, message):
        self.wait.until(expected.text_to_be_present_in_element((By.ID, "notice"), message))

    def codes(self):
        return [element.text for element in self.browser.find_elements(By.CSS_SELECTOR, "#products tr > td:first-child:not(.empty)")]

    def find_row(self, code):
        for row in self.browser.find_elements(By.CSS_SELECTOR, "#products tr"):
            data = row.find_elements(By.TAG_NAME, "td")
            if data and data[0].text == code:
                return row
        pytest.fail(f"No se encontró el producto {code} en la tabla.")

    def cell(self, code, index):
        return self.find_row(code).find_elements(By.TAG_NAME, "td")[index].text

    def product_action(self, code, css):
        self.find_row(code).find_element(By.CSS_SELECTOR, css).click()

    def delete(self, code, accept):
        name = self.cell(code, 1)
        self.product_action(code, "button.danger")
        dialog = self.wait.until(expected.alert_is_present())
        assert dialog.text == f"¿Eliminar «{name}» del inventario?"
        self.pause()
        if accept:
            dialog.accept()
        else:
            dialog.dismiss()
        self.pause()

    def refresh(self):
        self.browser.refresh()
        self.pause()


@pytest.fixture
def ui(browser, base_url, pause_demo, demo_password):
    return InventarioUI(browser, base_url, pause_demo, demo_password)


@pytest.fixture
def signed_in(ui):
    ui.sign_in()
    ui.element("#workspace")
    return ui


def test_hu01_feliz_iniciar_sesion(ui):
    ui.sign_in()
    assert ui.element("#workspace").is_displayed()
    ui.refresh()
    assert ui.element("#sign-out").is_displayed()


def test_hu01_negativa_contrasena_incorrecta(ui):
    ui.sign_in("ClaveErronea42")
    assert ui.element("#login-error").text == "Usuario o contraseña incorrectos."
    assert ui.browser.current_url.endswith("/login")
    assert not ui.browser.find_elements(By.ID, "workspace")


def test_hu01_limite_contrasena_de_ocho_caracteres(ui):
    password = ui.sign_in(ui.demo_password[:-1])
    assert password.get_property("validity")["tooShort"]
    assert ui.browser.current_url.endswith("/login")
    ui.write('[name="password"]', ui.demo_password)
    ui.click("#sign-in")
    assert ui.element("#workspace").is_displayed()


def test_hu02_feliz_registrar_y_conservar_al_recargar(signed_in):
    ui = signed_in
    ui.register(code="  rep-001  ")
    assert ui.codes() == ["REP-001"]
    ui.refresh()
    assert [ui.cell("REP-001", column) for column in (1, 2, 3)] == ["Cable USB", "Accesorios", "4"]
    assert "120.50" in ui.cell("REP-001", 4)


def test_hu02_negativa_rechazar_codigo_duplicado(signed_in):
    ui = signed_in
    ui.register()
    ui.fill_product(code="rep-001", name="Otro cable", category="Accesorios", quantity=2, price=90)
    ui.click("#save-product")
    ui.expect_notice("Ya existe un producto con ese código.")
    assert ui.codes() == ["REP-001"]
    assert ui.cell("REP-001", 1) == "Cable USB"


def test_hu02_limite_cantidad_maxima(signed_in):
    ui = signed_in
    ui.fill_product(code="REP-MAX", name="Caja de conectores", category="Accesorios", quantity=1000001, price=5)
    ui.click("#save-product")
    assert ui.element('[name="quantity"]').get_property("validity")["rangeOverflow"]
    assert ui.codes() == []
    ui.fill_product(quantity=1000000)
    ui.click("#save-product")
    ui.expect_notice("Producto registrado.")
    assert ui.cell("REP-MAX", 3) == "1000000"


def test_hu03_feliz_filtrar_por_nombre_normalizado(signed_in):
    ui = signed_in
    ui.register(code="ELE-001", name="Ratón óptico", category="Periféricos", quantity=5)
    ui.register(code="ELE-002", name="Teclado", category="Periféricos", quantity=6)
    ui.write("#search", "RATON")
    assert ui.codes() == ["ELE-001"]
    assert ui.element("#summary").text == "1 de 2 productos · 5 unidades"


def test_hu03_negativa_busqueda_sin_coincidencias(signed_in):
    ui = signed_in
    ui.register()
    ui.write("#search", "SIN-COINCIDENCIA")
    assert ui.codes() == []
    assert ui.element("#products .empty").text == "No hay productos que coincidan."
    assert ui.element("#summary").text == "0 de 1 productos · 0 unidades"


def test_hu03_limite_consulta_en_blanco_muestra_todo(signed_in):
    ui = signed_in
    ui.register()
    ui.register(code="REP-002", name="Adaptador", quantity=6)
    ui.write("#search", "REP-001")
    assert ui.codes() == ["REP-001"]
    ui.write("#search", "   ")
    assert ui.codes() == ["REP-001", "REP-002"]
    assert ui.element("#summary").text == "2 de 2 productos · 10 unidades"


def test_hu04_feliz_editar_y_conservar_al_recargar(signed_in):
    ui = signed_in
    ui.register()
    ui.product_action("REP-001", "button.secondary")
    assert ui.element("#form-title").text == "Editar producto"
    ui.fill_product(name="Cable USB-C", quantity=12)
    ui.click("#save-product")
    ui.expect_notice("Producto actualizado.")
    ui.refresh()
    assert ui.codes() == ["REP-001"]
    assert ui.cell("REP-001", 1) == "Cable USB-C"
    assert ui.cell("REP-001", 3) == "12"


def test_hu04_negativa_editar_con_codigo_duplicado(signed_in):
    ui = signed_in
    ui.register()
    ui.register(code="REP-002", name="Adaptador")
    ui.product_action("REP-002", "button.secondary")
    ui.fill_product(code="rep-001")
    ui.click("#save-product")
    ui.expect_notice("Ya existe un producto con ese código.")
    assert ui.codes() == ["REP-001", "REP-002"]
    assert ui.cell("REP-002", 1) == "Adaptador"


def test_hu04_limite_cantidad_en_cero(signed_in):
    ui = signed_in
    ui.register()
    ui.product_action("REP-001", "button.secondary")
    ui.fill_product(quantity=-1)
    ui.click("#save-product")
    assert ui.element('[name="quantity"]').get_property("validity")["rangeUnderflow"]
    assert ui.cell("REP-001", 3) == "4"
    ui.fill_product(quantity=0)
    ui.click("#save-product")
    ui.expect_notice("Producto actualizado.")
    assert ui.cell("REP-001", 3) == "0"


def test_hu05_feliz_confirmar_eliminacion(signed_in):
    ui = signed_in
    ui.register()
    ui.register(code="REP-002", name="Adaptador")
    ui.delete("REP-001", accept=True)
    ui.expect_notice("Producto eliminado.")
    assert ui.codes() == ["REP-002"]
    ui.refresh()
    assert ui.codes() == ["REP-002"]


def test_hu05_negativa_cancelar_eliminacion(signed_in):
    ui = signed_in
    ui.register()
    ui.delete("REP-001", accept=False)
    assert ui.codes() == ["REP-001"]
    assert ui.element("#notice").text == "Producto registrado."
    ui.refresh()
    assert ui.codes() == ["REP-001"]


def test_hu05_limite_eliminar_ultimo_producto(signed_in):
    ui = signed_in
    ui.register()
    ui.delete("REP-001", accept=True)
    ui.refresh()
    assert ui.codes() == []
    assert ui.element("#products .empty").text == "Todavía no hay productos."
    assert ui.element("#summary").text == "0 de 0 productos · 0 unidades"
