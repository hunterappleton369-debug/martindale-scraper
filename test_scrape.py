import scraper
from bs4 import BeautifulSoup
import time

scraper.HEADLESS = True
driver = scraper.create_driver()
driver.get("https://www.martindale.com/search/attorneys/?page=1&params=" + scraper.PARAMS_BLOB + "&term=Personal%20injury")
time.sleep(10)
html = driver.page_source
driver.quit()

soup = BeautifulSoup(html, "html.parser")
cards = soup.select(".card")
if cards:
    print(cards[0].prettify())
else:
    print("No cards found")
