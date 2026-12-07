"""Browser automation for the demo portal. The program never types a password."""
import asyncio
import os
from contextlib import asynccontextmanager

from playwright.async_api import async_playwright

from portal.server import CATEGORIES
from tools import vault


def base_url():
    return os.environ.get("BALCAO_URL", "http://127.0.0.1:8800")


class NotLoggedIn(RuntimeError):
    pass


@asynccontextmanager
async def _browser(headless=True):
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=headless)
        try:
            yield await browser.new_context()
        finally:
            await browser.close()


async def login(user_id="default", timeout_s=180):
    """Open a visible window and wait for the person to sign in."""
    async with _browser(headless=False) as context:
        page = await context.new_page()
        await page.goto(f"{base_url()}/login")
        await page.wait_for_url("**/messages", timeout=timeout_s * 1000)
        vault.save(user_id, await context.cookies())
    return "Signed in. Session saved encrypted."


@asynccontextmanager
async def _page(user_id, path):
    cookie_list = vault.load(user_id)
    if not cookie_list:
        raise NotLoggedIn("Not signed in. Use the login tool first.")
    async with _browser() as context:
        await context.add_cookies(cookie_list)
        page = await context.new_page()
        await page.goto(f"{base_url()}{path}")
        if page.url.endswith("/login"):
            raise NotLoggedIn("Session expired. Use the login tool again.")
        yield page


async def list_messages(user_id="default"):
    async with _page(user_id, "/messages") as page:
        return [{"id": await li.get_attribute("data-id"),
                 "subject": await li.locator("b").inner_text(),
                 "body": await li.locator("span").inner_text()}
                for li in await page.locator("li").all()]


async def list_invoices(user_id="default"):
    async with _page(user_id, "/invoices") as page:
        result = []
        for row in await page.locator("tr").all():
            cells = row.locator("td")
            result.append({"id": await row.get_attribute("data-id"),
                           "issuer": await cells.nth(0).inner_text(),
                           "amount_eur": await cells.nth(1).inner_text(),
                           "category": await cells.nth(2).inner_text() or "pending"})
        return result


async def classify_invoice(invoice_id, category, user_id="default"):
    if category not in CATEGORIES:
        raise ValueError(f"category must be one of {', '.join(CATEGORIES)}")
    async with _page(user_id, "/invoices") as page:
        row = page.locator("tr", has=page.locator("form"))
        ids = [await r.get_attribute("data-id") for r in await row.all()]
        if invoice_id not in ids:
            raise ValueError(f"unknown invoice: {invoice_id}")
        target = row.nth(ids.index(invoice_id))
        await target.locator("select").select_option(category)
        async with page.expect_navigation():
            await target.locator("button").click()
        saved = await page.locator("tr").nth(ids.index(invoice_id)).locator("td").nth(2).inner_text()
        if saved != category:
            raise RuntimeError("The portal did not save the change.")
    return f"Invoice {invoice_id} saved as {category} (checked on the page)."


if __name__ == "__main__":  # python -m tools.browser
    print(asyncio.run(login()))
