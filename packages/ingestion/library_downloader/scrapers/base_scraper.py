import time
import logging
import urllib.parse
from abc import ABC, abstractmethod
from typing import List, Optional

try:
    from database.models import PaperMetadata
except ImportError:
    from ..database.models import PaperMetadata

class BaseScraper(ABC):
    def __init__(self, config: dict, session=None):
        self.config = config
        self.session = session
        self.logger = logging.getLogger(self.__class__.__name__)
        
    @abstractmethod
    def search(self, query: str, category: str, max_results: int = 20) -> List[PaperMetadata]:
        pass
        
    @abstractmethod
    def get_pdf_url(self, paper: PaperMetadata) -> Optional[str]:
        pass
        
    def _apply_delay(self):
        delay = self.config.get("download", {}).get("delay_between_requests", 5)
        time.sleep(delay)
        
    def _build_proxy_url(self, original_url: str) -> str:
        if not self.config.get("use_proxy", True):
            return original_url
            
        parsed_url = urllib.parse.urlparse(original_url)
        domain = parsed_url.netloc
        domain_dashed = domain.replace(".", "-")
        proxy_domain = f"{domain_dashed}-ssl.proxy.kookmin.ac.kr"
        return parsed_url._replace(netloc=proxy_domain).geturl()
