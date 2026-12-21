import allure
from playwright.sync_api import expect


class WarehousePage:
    def __init__(self, page):
        self.page = page

    @allure.step("Sign in")
    def login(self, password="demo"):
        self.page.locator("#user").fill("demo")
        self.page.locator("#pwd").fill(password)
        self.page.locator("#login button").click()

    @allure.step("Run {op}")
    def run(self, op, **fields):
        p = self.page
        p.locator("#op").select_option(op)
        for key, value in fields.items():
            field = p.locator("#" + key)
            if key in ("sku", "bin", "dest"):
                field.select_option(value)
            else:
                field.fill(str(value))
        p.locator("#action button").click()

    def balances(self, sku, a, b):
        cells = self.page.locator("tbody tr").filter(has_text=sku).locator("td")
        expect(cells.nth(2)).to_have_text(str(a))
        expect(cells.nth(3)).to_have_text(str(b))
        expect(cells.nth(4)).to_have_text(str(a + b))


def test_login_logout(page):
    ui = WarehousePage(page)
    ui.login("wrong")
    expect(page.get_by_role("status")).to_contain_text("Проверьте")
    expect(page.locator("#desk")).to_be_hidden()
    ui.login()
    page.locator("#exit").click()
    expect(page.locator("#login")).to_be_visible()


def test_stock_lifecycle(page, api):
    ui = WarehousePage(page)
    ui.login()
    ui.run("create", code="DM-01", title="Пакет")
    ui.balances("DM-01", 0, 0)
    ui.run("rename", title="Пакет S")
    expect(page.locator("tbody")).to_contain_text("Пакет S")
    ui.run("receive", qty=20)
    ui.balances("DM-01", 20, 0)
    ui.run("move", qty=8)
    ui.balances("DM-01", 12, 8)
    ui.run("ship", bin="B", qty=3)
    ui.balances("DM-01", 12, 5)
    ui.run("count", bin="A", qty=0)
    ui.balances("DM-01", 0, 5)
    assert api("stock").json()["items"]["DM-01"]["B"] == 5
    allure.attach(page.screenshot(), "Inventory", allure.attachment_type.PNG)


def test_insufficient_stock(page):
    ui = WarehousePage(page)
    ui.login()
    ui.run("ship", sku="TP-04", qty=10)
    expect(page.get_by_role("status")).to_contain_text("Недостаточно")
    ui.balances("TP-04", 9, 0)


def test_refresh_after_api_receipt(page, api):
    ui = WarehousePage(page)
    ui.login()
    ui.balances("BX-01", 32, 12)
    assert api("receive", sku="BX-01", bin="A", qty=7).ok
    page.locator("#refresh").click()
    ui.balances("BX-01", 39, 12)
    expect(page.locator("#total")).to_have_text("154")
