# scraper.py
# Vanguard Project - Web Intelligence Module (Upgraded with Selenium)

import asyncio
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By

def scrape_content_sync(url: str) -> str:
    """
    Synchronous scraping function to be run in a separate thread.
    """
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    # Automatically downloads and manages the correct chromedriver
    service = ChromeService(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    content = ""
    try:
        driver.get(url)
        # Use a simple approach to get all visible text
        content = driver.find_element(By.TAG_NAME, 'body').text
    finally:
        driver.quit()

    # Clean up the text
    lines = (line.strip() for line in content.splitlines())
    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
    text = '\n'.join(chunk for chunk in chunks if chunk)
    
    return text[:8000]

async def scrape_company_info(url: str) -> str:
    """
    Asynchronous wrapper for the synchronous scraping function.
    This prevents the scraper from blocking the FastAPI event loop.
    """
    try:
        # Run the synchronous Selenium code in a separate thread
        return await asyncio.to_thread(scrape_content_sync, url)
    except Exception as e:
        print(f"❌ Scraping Error: Could not fetch URL {url}. Details: {e}")
        raise e