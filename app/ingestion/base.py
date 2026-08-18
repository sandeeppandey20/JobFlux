from abc import ABC, abstractmethod
from typing import List, Dict, Any
from app.models.job import NormalizedJob

class JobSource(ABC):
    """Abstract base class for all job sources (primary, fallback, mock)."""

    @abstractmethod
    def get_source_name(self) -> str:
        """Returns unique string identifier for this source adapter."""
        pass

    @abstractmethod
    def fetch_raw_data(self) -> Any:
        """Fetches raw payload (JSON/dict/string) from external source."""
        pass

    @abstractmethod
    def parse_payload(self, payload: Any) -> List[NormalizedJob]:
        """Parses raw payload into a list of NormalizedJob instances."""
        pass
