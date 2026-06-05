from playwright.sync_api import sync_playwright

EMAIL = "super.admin@test.com"
PASSWORD = "12345678"

with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=False
    )

    context = browser.new_context()

    page = context.new_page()

    page.goto(
        "https://invopos-sbx.pakar-digital.com"
    )

    page.get_by_role(
        "textbox",
        name="Email"
    ).fill(EMAIL)

    page.get_by_role(
        "textbox",
        name="Password"
    ).fill(PASSWORD)

    page.get_by_role(
        "button",
        name="Login"
    ).click()

    page.wait_for_load_state("networkidle")

    context.storage_state(
        path="state.json"
    )

    print("Session berhasil disimpan")

    # page.pause()