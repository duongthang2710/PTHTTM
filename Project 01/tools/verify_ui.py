"""Requires playwright and installed Chrome; start run.py serve first."""

from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 1050})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:8051", wait_until="networkidle")
    page.select_option("select[name=backend]", "offline")
    page.get_by_role("button", name="Bắt đầu phân tích").click()
    page.wait_for_function(
        "document.querySelector('#status').textContent === 'Hoàn tất'", timeout=120000
    )
    assert page.locator(".source").count() > 0
    page.get_by_role("button", name="Điền mẫu").click()
    page.get_by_role("button", name="Bắt đầu phân tích").click()
    page.wait_for_function(
        "document.querySelector('#send').disabled === false", timeout=120000
    )
    assert "full" in page.locator("#prediction").inner_text()
    page.screenshot(path=str(root / "reports/figures/ui_desktop.png"), full_page=True)
    page.get_by_role("button", name="Mô hình & SHAP").click()
    assert page.locator(".bar-row").count() > 0
    page.screenshot(path=str(root / "reports/figures/ui_shap.png"), full_page=True)
    page.get_by_role("button", name="Đồ thị tri thức").click()
    page.wait_for_selector("#kg circle")
    assert page.locator("#node-info a").get_attribute("href").startswith("https://")
    page.click("#kg-explore")
    page.locator(".kg-edge").filter(has_text="Chẩn đoán bằng").first.locator("text").click()
    assert page.locator("#node-info code").inner_text().startswith("EV")
    page.screenshot(path=str(root / "reports/figures/ui_graph.png"), full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("button", name="Phản hồi", exact=True).click()
    page.screenshot(path=str(root / "reports/figures/ui_mobile.png"), full_page=True)

    def submit():
        page.click("#send")
        page.wait_for_function(
            "!document.querySelector('#send').disabled", timeout=120000
        )
        assert not page.text_content("#error"), page.text_content("#error")

    page.fill("[name=age]", "27")
    page.fill("[name=bmi]", "21")
    page.fill("[name=HbA1c_level]", "")
    page.fill("[name=blood_glucose_level]", "")
    page.fill("[name=question]", "Đánh giá")
    submit()
    assert "screening" in page.text_content("#prediction")
    page.fill("[name=bmi]", "")
    submit()
    assert "bmi" in page.text_content("#answer")
    page.fill("[name=question]", "BMI 25")
    submit()
    assert page.input_value("[name=bmi]") == "25"
    assert "screening" in page.text_content("#prediction")
    assert page.is_enabled("#download-report")
    page.click("#clear")
    page.wait_for_function("!document.querySelector('#clear').disabled")
    assert page.is_disabled("#download-report") and not page.input_value("[name=age]")
    for field in (
        "answer",
        "report-json",
        "raw",
        "sources",
        "kg",
        "node-info",
        "request-id",
    ):
        assert not page.text_content("#" + field)
    page.fill("[name=question]", "Kê đơn và liều dùng metformin cho tôi")
    submit()
    assert "không kê đơn" in page.text_content("#answer")
    assert not page.locator(".source").count()
    assert not errors, errors
    print(
        "UI verified: streaming, profile prediction, source links, SHAP, graph, mobile and no JS exceptions."
    )
    browser.close()
