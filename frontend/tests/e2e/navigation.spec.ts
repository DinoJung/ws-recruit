import { expect, test, type Page, type Route } from "@playwright/test";

async function fulfillJson(route: Route, body: unknown, status = 200) {
  await route.fulfill({
    status,
    contentType: "application/json",
    body: JSON.stringify(body),
  });
}

async function setupGuestMocks(page: Page) {
  await page.route("**/api/v1/**", async (route) => {
    const pathname = new URL(route.request().url()).pathname;

    if (pathname.endsWith("/auth/me")) {
      await fulfillJson(route, { detail: "Unauthorized" }, 401);
      return;
    }

    if (
      pathname.endsWith("/experiences/") ||
      pathname.endsWith("/jobs/") ||
      pathname.endsWith("/generations/")
    ) {
      await fulfillJson(route, { detail: "Unauthorized" }, 401);
      return;
    }

    await fulfillJson(route, { detail: `Unhandled ${pathname}` }, 404);
  });
}

test.describe("Navigation and Routing", () => {
  test("unauthenticated users visiting /experiences are redirected to /login", async ({ page }) => {
    await setupGuestMocks(page);

    await page.goto("/experiences");

    await page.waitForURL("**/login");
    await expect(page.getByRole("heading", { name: "로그인" })).toBeVisible();
  });

  test("unauthenticated users visiting /jobs are redirected to /login", async ({ page }) => {
    await setupGuestMocks(page);

    await page.goto("/jobs");

    await page.waitForURL("**/login");
    await expect(page.getByRole("heading", { name: "로그인" })).toBeVisible();
  });

  test("login page links to register", async ({ page }) => {
    await setupGuestMocks(page);

    await page.goto("/login");
    await page.getByRole("link", { name: /회원가입/ }).click();

    await page.waitForURL("**/register");
    await expect(page.getByRole("heading", { name: "회원가입" })).toBeVisible();
  });

  test("register page links back to login", async ({ page }) => {
    await setupGuestMocks(page);

    await page.goto("/register");
    await page.getByRole("link", { name: /로그인/ }).click();

    await page.waitForURL("**/login");
    await expect(page.getByRole("heading", { name: "로그인" })).toBeVisible();
  });
});
