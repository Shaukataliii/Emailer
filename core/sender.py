# ══════════════════════════════════════════════════════════════
# core/sender.py — Selenium Gmail web UI sender
# ══════════════════════════════════════════════════════════════

import os
import time
import sys
import json
import shutil

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

import config

# ── Profile Management ────────────────────────────────────────

# Where we store the dedicated emailer profile
EMAILER_PROFILE_DIR  = os.path.join(os.path.dirname(os.path.dirname(__file__)), "emailer_profile")
PROFILE_READY_FLAG   = os.path.join(EMAILER_PROFILE_DIR, ".profile_ready")


def profile_is_ready():
    """Returns True if the emailer profile has been set up before."""
    return os.path.exists(PROFILE_READY_FLAG)


def mark_profile_ready():
    """Creates the flag file that marks the profile as fully set up."""
    os.makedirs(EMAILER_PROFILE_DIR, exist_ok=True)
    with open(PROFILE_READY_FLAG, "w") as f:
        f.write("ready")


def build_options(user_data_dir, profile_name="Default"):
    """Build Chrome options for a given profile directory."""
    options = Options()
    options.add_argument(f"--user-data-dir={user_data_dir}")
    options.add_argument(f"--profile-directory={profile_name}")
    options.add_argument("--remote-debugging-port=9222")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_experimental_option("detach", True)
    return options


# ── First-Time Setup ──────────────────────────────────────────

def run_first_time_setup():
    """
    Launches a fresh Chrome window with a new dedicated profile.
    Walks the user through logging into Gmail and setting up Streak.
    Saves the profile for all future runs.
    """
    print("""
  ┌─────────────────────────────────────────────────────┐
  │  First-time setup — runs once only                  │
  └─────────────────────────────────────────────────────┘

  A fresh Chrome window will open now.
  Please complete these steps in that window:

    1. Log into heyshoket@gmail.com
    2. Install the Streak extension:
       → https://streak.com/download
    3. Complete Streak setup and enable email tracking
    4. Come back here and press Enter when done
""")

    os.makedirs(EMAILER_PROFILE_DIR, exist_ok=True)

    import chromedriver_autoinstaller
    chromedriver_autoinstaller.install()

    options = build_options(EMAILER_PROFILE_DIR)

    try:
        driver = webdriver.Chrome(options=options)
        driver.set_window_size(1280, 900)
        driver.get("https://mail.google.com")
    except Exception as e:
        print(f"\n  ✖  Could not launch Chrome: {e}")
        sys.exit(1)

    input("  Press Enter once you've logged in and set up Streak…")

    # Mark profile as ready and close
    mark_profile_ready()
    print("\n  ✔  Profile saved. Chrome will now close.")
    print("     All future runs will use this profile automatically.\n")

    try:
        driver.quit()
    except Exception:
        pass


# ── Driver Setup ──────────────────────────────────────────────

def create_driver():
    """
    Launch Chrome using the saved emailer profile.
    If profile isn't set up yet, runs first-time setup first.
    """
    if not profile_is_ready():
        run_first_time_setup()

    import chromedriver_autoinstaller
    chromedriver_autoinstaller.install()

    options = build_options(EMAILER_PROFILE_DIR)

    try:
        driver = webdriver.Chrome(options=options)
        driver.set_window_size(1280, 900)
        return driver
    except Exception as e:
        print(f"\n  ✖  Could not launch Chrome: {e}")
        print("""
  This usually means Chrome is already open using the emailer profile.
  Close all Chrome windows and try again.
  If the problem persists, delete the 'emailer_profile' folder
  and run the tool again to redo the one-time setup.
""")
        sys.exit(1)


def wait_for(driver, by, selector, timeout=None):
    t = timeout or config.GMAIL_LOAD_TIMEOUT
    return WebDriverWait(driver, t).until(
        EC.element_to_be_clickable((by, selector))
    )


def wait_for_visible(driver, by, selector, timeout=None):
    t = timeout or config.GMAIL_LOAD_TIMEOUT
    return WebDriverWait(driver, t).until(
        EC.visibility_of_element_located((by, selector))
    )


# ── Gmail Actions ─────────────────────────────────────────────

def open_gmail(driver):
    """Navigate to Gmail inbox."""
    driver.get("https://mail.google.com/mail/u/0/#inbox")
    try:
        wait_for(driver, By.CSS_SELECTOR, "[gh='cm']", timeout=30)
    except TimeoutException:
        print("\n  ✖  Gmail did not load. Check your internet or login status.")
        sys.exit(1)


def click_compose(driver):
    compose_btn = wait_for(driver, By.CSS_SELECTOR, "[gh='cm']")
    compose_btn.click()
    time.sleep(1.5)


def fill_to_field(driver, email):
    to_field = wait_for(driver, By.CSS_SELECTOR, "input[aria-label='To recipients']")
    to_field.click()
    to_field.clear()
    to_field.send_keys(email)
    time.sleep(0.5)
    to_field.send_keys(Keys.TAB)
    time.sleep(0.5)


def fill_subject(driver, subject):
    subject_field = wait_for(driver, By.CSS_SELECTOR, "input[name='subjectbox']")
    subject_field.click()
    subject_field.clear()
    subject_field.send_keys(subject)
    time.sleep(0.3)


def fill_body(driver, body):
    body_field = wait_for(
        driver,
        By.CSS_SELECTOR,
        "div[aria-label='Message Body'][contenteditable='true']"
    )
    body_field.click()
    time.sleep(0.5)

    lines = body.split("\n")
    for i, line in enumerate(lines):
        body_field.send_keys(line)
        if i < len(lines) - 1:
            body_field.send_keys(Keys.SHIFT, Keys.ENTER)
    time.sleep(0.3)


def send_email_compose(driver):
    send_btn = wait_for(
        driver,
        By.CSS_SELECTOR,
        "div[role='button'][data-tooltip*='Send']"
    )
    send_btn.click()
    time.sleep(2)


def close_compose(driver):
    try:
        discard = driver.find_element(
            By.CSS_SELECTOR,
            "div[role='button'][data-tooltip*='Discard draft']"
        )
        discard.click()
        time.sleep(0.5)
    except NoSuchElementException:
        pass


# ── Send ──────────────────────────────────────────────────────

class SendResult:
    def __init__(self, success, error=None):
        self.success = success
        self.error   = error

    def __bool__(self):
        return self.success


def send_email(driver, to_email, subject, body):
    """
    Compose and send one email via Gmail web UI.
    Returns SendResult.
    """
    try:
        click_compose(driver)
        fill_to_field(driver, to_email)
        fill_subject(driver, subject)
        fill_body(driver, body)
        time.sleep(1)
        send_email_compose(driver)
        return SendResult(success=True)

    except TimeoutException as e:
        close_compose(driver)
        return SendResult(success=False, error=f"Timeout: {e}")

    except Exception as e:
        close_compose(driver)
        return SendResult(success=False, error=str(e))


# ── Session Manager ───────────────────────────────────────────

class GmailSession:
    """
    Context manager for a Gmail Selenium session.
    Handles first-time setup automatically on first run.

    Usage:
        with GmailSession() as session:
            result = session.send(to, subject, body)
    """

    def __init__(self):
        self.driver = None

    def __enter__(self):
        print("\n  🌐 Opening Chrome with emailer profile…")
        self.driver = create_driver()
        open_gmail(self.driver)
        print("  ✔  Gmail loaded.\n")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.driver:
            time.sleep(2)
            try:
                self.driver.quit()
            except Exception:
                pass

    def send(self, to_email, subject, body):
        result = send_email(self.driver, to_email, subject, body)
        if result.success:
            time.sleep(config.SEND_DELAY_SECONDS)
        return result
