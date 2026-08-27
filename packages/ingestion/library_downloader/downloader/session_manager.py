import os
import time
import logging
import requests
from typing import Optional

logger = logging.getLogger(__name__)


class SessionManager:
    def __init__(self, config: dict):
        self.config = config or {}
        self.proxy_domain = self.config.get("proxy", {}).get("base_domain", "proxy.kookmin.ac.kr")
        self.verify_url = f"https://ieeexplore-ieee-org-ssl.{self.proxy_domain}/"
        self._cached_session: Optional[requests.Session] = None
        
    def get_session(self) -> requests.Session:
        """Resolves the best available HTTP session in order of reliability:
        1. Manually registered cookie file (data/library_cookie.txt or LIBRARY_COOKIE env)
        2. Selenium remote debugging port 9222
        3. browser_cookie3 Chrome extraction
        4. Standard fallback session (Open Access mode)
        """
        if self._cached_session is not None:
            return self._cached_session

        # 0. Check if Open Access only mode is requested
        if os.environ.get("USE_OPEN_ACCESS_ONLY") == "1":
            sess = requests.Session()
            sess.headers.update({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            })
            self._cached_session = sess
            return sess

        # 1. Check saved library cookie
        saved_session = self.get_session_from_saved_cookie()
        if saved_session:
            self._cached_session = saved_session
            return saved_session

        # 2. Try browser_cookie3
        cookie_session = self.get_session_via_cookies()
        if cookie_session:
            self._cached_session = cookie_session
            return cookie_session

        # 3. Try Selenium connection
        selenium_session = self.get_session_via_selenium()
        if selenium_session:
            self._cached_session = selenium_session
            return selenium_session

        # 4. Fallback standard session
        default_sess = requests.Session()
        default_sess.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        self._cached_session = default_sess
        return default_sess

    def get_session_from_saved_cookie(self) -> Optional[requests.Session]:
        """Loads cookies from data/library_cookie.txt or LIBRARY_COOKIE env var."""
        cookie_str = os.environ.get("LIBRARY_COOKIE", "").strip()
        cookie_file = "data/library_cookie.txt"
        if not cookie_str and os.path.exists(cookie_file):
            try:
                with open(cookie_file, "r", encoding="utf-8") as f:
                    cookie_str = f.read().strip()
            except Exception:
                pass

        if not cookie_str:
            return None

        session = requests.Session()
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Cookie": cookie_str,
        })
        
        # Parse individual cookies into cookiejar
        for part in cookie_str.split(";"):
            if "=" in part:
                name, val = part.strip().split("=", 1)
                session.cookies.set(name.strip(), val.strip(), domain=self.proxy_domain)
                session.cookies.set(name.strip(), val.strip())

        return session

    def get_session_via_selenium(self) -> Optional[requests.Session]:
        """Connects to Chrome on port 9222 if active."""
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
        except ImportError:
            return None

        chrome_options = Options()
        chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
        
        try:
            driver = webdriver.Chrome(options=chrome_options)
            selenium_cookies = driver.get_cookies()
            session = requests.Session()
            session.headers.update({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            })
            for cookie in selenium_cookies:
                session.cookies.set(cookie['name'], cookie['value'], domain=cookie.get('domain', ''))
            driver.quit()
            return session
        except Exception:
            return None

    def get_session_via_cookies(self) -> Optional[requests.Session]:
        """Attempts to extract cookies via browser_cookie3 without breaking execution."""
        try:
            import browser_cookie3
            cj = browser_cookie3.chrome(domain_name=self.proxy_domain)
            session = requests.Session()
            session.cookies.update(cj)
            session.headers.update({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            })
            return session
        except Exception:
            return None

    def verify_session(self, session: requests.Session) -> bool:
        """Verifies if proxy session can access IEEE Xplore proxy domain."""
        try:
            resp = session.get(self.verify_url, timeout=5, allow_redirects=False)
            if resp.status_code == 200 and "login" not in resp.url.lower():
                return True
        except Exception:
            pass
        return False
