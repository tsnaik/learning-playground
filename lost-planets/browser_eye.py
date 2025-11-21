from playwright.sync_api import sync_playwright

def take_screenshot():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        print("Navigating to page...")
        page.goto("https://thankyou.wikipedia.org/wiki/Thank_You") # to hide donation banners
        page.goto("https://en.wikipedia.org/wiki/Lost_minor_planet")

        table_locator = page.locator('table.wikitable', has_text='Designation Year of')

        table_locator.screenshot(path="test_table_automated.png") 
        
        print("📸 Screenshot saved!")
        browser.close()

if __name__ == "__main__":
    take_screenshot()
