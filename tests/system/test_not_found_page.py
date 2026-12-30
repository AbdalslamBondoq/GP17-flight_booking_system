"""System test: a wrong address shows a readable page with a way back."""


def test_unknown_address_leads_back_to_the_first_page(browser, address):
    page = browser.new_page()
    answer = page.goto(f"{address}/old/flights")
    assert answer.status == 404
    assert page.get_by_role("heading", name="Page not found").is_visible()
    # The style sheet is also found from an address with several parts.
    assert page.evaluate("document.styleSheets.length") == 1
    page.get_by_role("link", name="Go to Flight Booking").click()
    page.get_by_role("button", name="Sign up").first.wait_for()
