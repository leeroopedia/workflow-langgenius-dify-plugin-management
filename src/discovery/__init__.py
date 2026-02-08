"""Plugin discovery — marketplace browsing, search, and manifest fetching."""

from src.discovery.marketplace import MarketplaceDiscovery
from src.discovery.github_source import GitHubSource

__all__ = ["MarketplaceDiscovery", "GitHubSource"]
