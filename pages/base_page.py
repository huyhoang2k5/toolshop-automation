from playwright.sync_api import Page


class BasePage:
    """Base page object providing shared navigation and page metadata helpers."""

    def __init__(self, page: Page, base_url: str, route_prefix: str = '') -> None:
        self.page = page
        self.base_url = base_url.rstrip('/')
        self.route_prefix = route_prefix.rstrip('/')

    def navigate(self, path: str = '/'):
        """Navigate to a path while respecting environment route prefix."""
        normalized_path = f"/{path.lstrip('/')}" if path else '/'
        url = f'{self.base_url}{self.route_prefix}{normalized_path}'
        return self.page.goto(url)

    def get_title(self) -> str:
        """Return the current document title."""
        return self.page.title()

    def current_url(self) -> str:
        """Return the current page URL."""
        return self.page.url
