import { test, expect } from "@playwright/test";

test("home page redirects or loads", async ({ page }) => {
  const response = await page.goto("/");

  expect(response?.status()).toBeLessThan(500);
});
