from playwright.sync_api import Locator, Page


class FooterComponent:
    """Component object encapsulating Toolshop footer links."""

    GITHUB_LINK = 'footer-learn-github'
    GITHUB_LINK_FALLBACK = 'a[href^="https://github.com/testsmith-io/practice-software-testing"]'
    COURSES_LINK = 'footer-learn-courses'
    SPECTOR_LINK = 'footer-learn-spector'

    def __init__(self, page: Page) -> None:
        self.page = page

    def github_link(self) -> Locator:
        return self.page.get_by_test_id(self.GITHUB_LINK).or_(
            self.page.locator(self.GITHUB_LINK_FALLBACK)
        )

    def courses_link(self) -> Locator:
        return self.page.get_by_test_id(self.COURSES_LINK)

    def spector_link(self) -> Locator:
        return self.page.get_by_test_id(self.SPECTOR_LINK)

    def open_github_in_new_tab(self) -> Page:
        """Click the GitHub footer link and return the newly opened tab."""
        with self.page.expect_popup() as popup_info:
            self.github_link().click()
        return popup_info.value
