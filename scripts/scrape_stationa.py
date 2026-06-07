import os
import re
import time
from urllib.parse import urljoin, urlparse

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

BASE_URL = "https://stationa.co"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "knowledge_base")
SEED_PATHS = [
    "",
    "a-propos",
    "station-entrepreneur",
    "station-digitale",
    "appels-a-projets",
    "communaute",
]


def slug_from_url(url: str) -> str:
    path = urlparse(url).path.strip("/")
    slug = path.replace("/", "-")
    if not slug:
        slug = "index"
    slug = re.sub(r"[^a-zA-Z0-9\-]+", "", slug)
    return slug + ".md"


def normalize_url(href: str, base: str) -> str:
    href = href.strip()
    if not href or href.startswith("#"):
        return ""
    parsed = urlparse(href)
    if parsed.scheme and parsed.netloc:
        return href.split("#")[0]
    return urljoin(base, href).split("#")[0]


def is_internal_url(url: str) -> bool:
    return url.startswith(BASE_URL)


def init_driver():
    """Initialize Selenium Chrome driver in headless mode."""
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (compatible; StationA-Scraper/1.0; +https://stationa.co)")
    
    driver = webdriver.Chrome(options=chrome_options)
    return driver


def extract_visible_text(driver) -> str:
    """Extract all visible text from the page after JS execution."""
    # Remove unwanted elements
    unwanted_selectors = [
        "script", "style", "noscript", "header", "footer", "nav", 
        "aside", "form", "svg", "iframe", "[role='navigation']", "[role='complementary']"
    ]
    for selector in unwanted_selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            for element in elements:
                driver.execute_script("arguments[0].remove();", element)
        except Exception:
            pass
    
    # Extract all visible text
    text = driver.find_element(By.TAG_NAME, "body").text
    return text.strip()


def extract_title(driver) -> str:
    """Extract page title."""
    try:
        title = driver.title
        if title:
            return title.strip()
    except Exception:
        pass
    
    try:
        h1 = driver.find_element(By.TAG_NAME, "h1")
        return h1.text.strip()
    except Exception:
        return "Station A"


def count_words(text: str) -> int:
    return len(re.findall(r"\w+", text))


def extract_links(driver, base_url: str) -> list:
    """Extract internal links from the page."""
    links = []
    try:
        anchors = driver.find_elements(By.TAG_NAME, "a")
        for anchor in anchors:
            try:
                href = anchor.get_attribute("href")
                if not href:
                    continue
                href = normalize_url(href, base_url)
                if not href:
                    continue
                text = anchor.text.strip()
                links.append({"text": text or href, "url": href})
            except Exception:
                continue
    except Exception:
        pass
    
    # Remove duplicates
    unique = []
    seen = set()
    for link in links:
        key = (link["url"], link["text"])
        if key not in seen:
            seen.add(key)
            unique.append(link)
    return unique


def save_markdown(url: str, title: str, text: str, links: list):
    """Save extracted content as Markdown."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filename = slug_from_url(url)
    path = os.path.join(OUTPUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n")
        f.write(f"URL: {url}\n\n")
        f.write("## Texte principal\n\n")
        f.write(text or "Aucun contenu textuel détecté.")
        f.write("\n\n## Liens\n\n")
        if links:
            for link in links:
                f.write(f"- [{link['text']}]({link['url']})\n")
        else:
            f.write("Aucun lien détecté.\n")
    print(f"Saved {path}")


def collect_subpages(driver, url: str, prefix: str) -> list:
    """Collect subpages from a given URL."""
    try:
        driver.get(url)
        time.sleep(8)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(2)
        
        page_links = set()
        try:
            anchors = driver.find_elements(By.TAG_NAME, "a")
            for anchor in anchors:
                try:
                    href = anchor.get_attribute("href")
                    if not href:
                        continue
                    href = normalize_url(href, url)
                    if href and is_internal_url(href) and href.startswith(f"{BASE_URL}/{prefix}"):
                        page_links.add(href)
                except Exception:
                    continue
        except Exception:
            pass
        
        return sorted(page_links)
    except Exception as exc:
        print(f"Warning: impossible de collecter les sous-pages de {url}: {exc}")
        return []


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    driver = init_driver()
    
    try:
        to_scrape = []
        for path in SEED_PATHS:
            to_scrape.append(urljoin(BASE_URL + "/", path))

        # Collect sub-pages for station-entrepreneur and station-digitale
        print("Collecte des sous-pages...")
        entrepreneur_subpages = collect_subpages(driver, urljoin(BASE_URL + "/", "station-entrepreneur"), "station-entrepreneur")
        digitale_subpages = collect_subpages(driver, urljoin(BASE_URL + "/", "station-digitale"), "station-digitale")
        to_scrape.extend(entrepreneur_subpages)
        to_scrape.extend(digitale_subpages)

        to_scrape = sorted(set(to_scrape))
        print(f"\nPages à scraper ({len(to_scrape)}):")
        for page in to_scrape:
            print(f" - {page}")

        print("\nDémarrage du scraping...\n")
        for url in to_scrape:
            try:
                print(f"Scraping {url}...")
                driver.get(url)
                time.sleep(8)
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
                time.sleep(2)
                
                title = extract_title(driver)
                text = extract_visible_text(driver)
                links = extract_links(driver, url)
                word_count = count_words(text)
                
                print(f"  → Titre: {title}")
                print(f"  → Mots extraits: {word_count}")
                if word_count < 500:
                    print(f"  ⚠ Avertissement: moins de 500 mots")
                
                save_markdown(url, title, text, links)
                print()
                
            except Exception as exc:
                print(f"Erreur scraping {url}: {exc}\n")
    
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
