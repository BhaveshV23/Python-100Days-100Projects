import csv
import json
import os
from datetime import datetime
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def build_driver(headless: bool = False) -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1280,900")
    options.add_argument("--disable-blink-features=AutomationControlled")
    return webdriver.Chrome(options=options)


def log_result(log_path: Path, title: str, status: str, detail: str) -> None:
    is_new = not log_path.exists()
    with log_path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(["timestamp", "title", "status", "detail"])
        writer.writerow([datetime.now().isoformat(timespec="seconds"), title, status, detail])


def run_automation(config_path: Path) -> None:
    cfg = json.loads(config_path.read_text(encoding="utf-8"))

    username = os.getenv(cfg["username_env"], "")
    password = os.getenv(cfg["password_env"], "")
    if not username or not password:
        raise RuntimeError(
            f"Missing credentials. Set {cfg['username_env']} and {cfg['password_env']} in your environment."
        )

    dry_run = bool(cfg.get("dry_run", True))
    log_path = Path(cfg.get("log_file", "renewal_log.csv"))
    driver = build_driver(headless=bool(cfg.get("headless", False)))
    wait = WebDriverWait(driver, 15)

    try:
        driver.get(cfg["portal_url"])

        # Adjust selectors to match your target portal
        user_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[name='username']")))
        pass_input = driver.find_element(By.CSS_SELECTOR, "input[name='password']")
        user_input.clear()
        user_input.send_keys(username)
        pass_input.clear()
        pass_input.send_keys(password)
        driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

        # Wait for checked-out items table/cards to render
        rows = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".loan-row")))
        print(f"Found {len(rows)} active loans. Dry-run={dry_run}")

        for row in rows:
            title = row.find_element(By.CSS_SELECTOR, ".loan-title").text.strip()
            renew_buttons = row.find_elements(By.CSS_SELECTOR, "button.renew-btn")

            if not renew_buttons:
                log_result(log_path, title, "skipped", "No renew button available")
                continue

            if dry_run:
                print(f"[DRY RUN] Would click renew for: {title}")
                log_result(log_path, title, "dry_run", "Eligible for renewal")
                continue

            renew_buttons[0].click()
            try:
                status_el = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".loan-status")))
                status_text = status_el.text.strip()
            except TimeoutException:
                status_text = "Clicked (status unconfirmed)"

            log_result(log_path, title, "renewed", status_text)

    finally:
        driver.quit()


if __name__ == "__main__":
    run_automation(Path(__file__).with_name("config.json"))