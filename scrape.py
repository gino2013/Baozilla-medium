import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def scrape_github_trending():
    resp = requests.get("https://github.com/trending", headers=HEADERS, timeout=15)
    soup = BeautifulSoup(resp.text, "html.parser")

    repos = []
    for article in soup.select("article.Box-row")[:10]:
        name_tag = article.select_one("h2 a")
        if not name_tag:
            continue
        parts = [p.strip() for p in name_tag.get_text().split() if p.strip() and p.strip() != "/"]
        name = "/".join(parts)
        desc_tag = article.select_one("p")
        desc = desc_tag.get_text(strip=True) if desc_tag else ""
        stars_tag = article.select_one("a[href$='/stargazers']")
        stars = stars_tag.get_text(strip=True) if stars_tag else "?"
        lang_tag = article.select_one("[itemprop='programmingLanguage']")
        lang = lang_tag.get_text(strip=True) if lang_tag else ""
        today_tag = article.select_one("span.d-inline-block.float-sm-right")
        today = today_tag.get_text(strip=True) if today_tag else ""

        repos.append({
            "name": name,
            "description": desc,
            "stars": stars,
            "today_stars": today,
            "language": lang,
            "url": f"https://github.com/{name}",
        })
    return repos


def scrape_llm_news():
    resp = requests.get("https://llm-explorer.com/static/llm-news/", headers=HEADERS, timeout=15)
    soup = BeautifulSoup(resp.text, "html.parser")

    news = []
    block = soup.select_one("div.news_list_block")
    if not block:
        return news

    for row in block.select("tr"):
        link_tag = row.select_one("a[data-link]")
        if not link_tag:
            continue
        title = link_tag.get_text(strip=True)
        url_tag = row.select_one("div.rss_link")
        url = url_tag.get_text(strip=True) if url_tag else ""
        tds = row.select("td")
        time_str = tds[0].get_text(strip=True) if tds else ""

        if title:
            news.append({"title": title, "url": url, "time": time_str})
        if len(news) >= 10:
            break

    return news


def main():
    print("🔍 爬取 GitHub Trending...")
    github_repos = scrape_github_trending()
    print(f"   ✅ {len(github_repos)} 個 repo")

    print("🔍 爬取 LLM News...")
    llm_news = scrape_llm_news()
    print(f"   ✅ {len(llm_news)} 則新聞")

    data = {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "github_trending": github_repos,
        "llm_news": llm_news,
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("\n✅ 資料已存到 data.json，請在 Claude Code 說「幫我生成今天的文章」")


if __name__ == "__main__":
    main()
