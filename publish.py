import asyncio
import json
import subprocess
import sys
from pathlib import Path

from playwright.async_api import async_playwright

AUTH_FILE = "medium_auth.json"
ARTICLE_FILE = "article.md"


def read_article():
    path = Path(ARTICLE_FILE)
    if not path.exists():
        print(f"❌ {ARTICLE_FILE} 不存在！請先在 Claude Code 生成文章。")
        sys.exit(1)
    content = path.read_text(encoding="utf-8").strip()
    lines = content.split("\n")
    title = lines[0].lstrip("#").strip()
    body = "\n".join(lines[1:]).strip()
    return title, body


def copy_to_clipboard(text: str):
    subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=True)


async def ensure_logged_in(page, context):
    await page.goto("https://medium.com")
    await page.wait_for_load_state("networkidle")

    if await page.locator("text=Sign in").count() > 0:
        print("⚠️  尚未登入 Medium，請在瀏覽器視窗完成登入...")
        print("   登入後按 Enter 繼續")
        input()

    state = await context.storage_state()
    with open(AUTH_FILE, "w") as f:
        json.dump(state, f)
    print("✅ 登入狀態已儲存")


async def fill_title(page, title: str):
    selectors = [
        'h3[contenteditable="true"]',
        'div[data-testid="storyTitle"]',
        'div[data-contents="true"] div[data-block="true"]:first-child [contenteditable="true"]',
        'div.notranslate[contenteditable="true"]:first-of-type',
    ]
    for sel in selectors:
        try:
            el = page.locator(sel).first
            if await el.count() > 0:
                await el.click()
                copy_to_clipboard(title)
                await page.keyboard.press("Meta+v")
                await page.wait_for_timeout(300)
                return
        except Exception:
            pass
    # Fallback: just click the page and type
    await page.click("body")
    copy_to_clipboard(title)
    await page.keyboard.press("Meta+v")


async def publish(title: str, body: str):
    storage_state = AUTH_FILE if Path(AUTH_FILE).exists() else None

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=50)
        context = await browser.new_context(
            storage_state=storage_state,
            viewport={"width": 1280, "height": 800},
        )
        page = await context.new_page()

        await ensure_logged_in(page, context)

        print("📝 開啟新文章編輯器...")
        await page.goto("https://medium.com/new-story")
        await page.wait_for_load_state("networkidle")
        await page.wait_for_timeout(2500)

        print(f"✍️  填入標題...")
        await fill_title(page, title)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(500)

        print("📋 貼入文章內容...")
        copy_to_clipboard(body)
        await page.keyboard.press("Meta+v")
        await page.wait_for_timeout(1500)

        print("🚀 點擊發布按鈕...")
        for btn_text in ["Publish", "發佈"]:
            btn = page.locator(f'button:has-text("{btn_text}")').first
            if await btn.count() > 0:
                await btn.click()
                break
        await page.wait_for_timeout(1500)

        # Confirm in publish dialog
        for confirm_text in ["Publish now", "Publish story", "立即發佈"]:
            btn = page.locator(f'button:has-text("{confirm_text}")').first
            if await btn.count() > 0:
                await btn.click()
                print("✅ 文章已發布！")
                await page.wait_for_timeout(3000)
                break
        else:
            print("⚠️  找不到確認按鈕，請手動完成發布。按 Enter 結束。")
            input()

        # Save updated auth
        state = await context.storage_state()
        with open(AUTH_FILE, "w") as f:
            json.dump(state, f)

        await context.close()
        await browser.close()


async def main():
    title, body = read_article()
    print(f"📖 標題：{title}")
    print(f"📝 內容長度：{len(body)} 字元\n")
    await publish(title, body)


if __name__ == "__main__":
    asyncio.run(main())
