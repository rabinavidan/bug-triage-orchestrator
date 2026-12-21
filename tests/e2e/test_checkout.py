from playwright.sync_api import expect


def test_greeting_shows_user_name(page):
    page.goto("/")
    expect(page.locator("#greeting")).to_have_text("Hello, Dana")


def test_cart_lists_items(page):
    page.goto("/")
    expect(page.locator("#items li")).to_have_count(2)


def test_total_is_calculated(page):
    page.goto("/")
    expect(page.locator("#total")).to_have_text("$88.00")
    expect(page.locator("#error")).to_have_text("")
