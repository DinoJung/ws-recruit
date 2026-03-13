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

    await fulfillJson(route, { detail: `Unhandled ${pathname}` }, 404);
  });
}

async function setupProtectedFormMocks(page: Page) {
  await page.addInitScript(() => {
    window.localStorage.setItem("access_token", "mock-token");
    window.localStorage.setItem("refresh_token", "mock-refresh");
  });

  await page.route("**/api/v1/**", async (route) => {
    const pathname = new URL(route.request().url()).pathname;

    if (pathname.endsWith("/auth/me")) {
      await fulfillJson(route, { id: "user-1", email: "test@example.com", name: "테스트" });
      return;
    }

    if (pathname.endsWith("/experiences/") || pathname.endsWith("/jobs/")) {
      await fulfillJson(route, []);
      return;
    }

    await fulfillJson(route, { detail: `Unhandled ${pathname}` }, 404);
  });
}

test.describe("Form Validation", () => {
  test("login rejects an empty email", async ({ page }) => {
    await setupGuestMocks(page);

    await page.goto("/login");
    await page.locator('input[name="password"]').fill("password123");
    await page.getByRole("button", { name: "로그인" }).click();

    await expect(page.getByText("유효한 이메일을 입력해주세요")).toBeVisible();
  });

  test("register rejects an invalid email format", async ({ page }) => {
    await setupGuestMocks(page);

    await page.goto("/register");
    await page.locator('input[name="name"]').fill("테스트");
    await page.locator('input[name="email"]').fill("invalid-email");
    await page.locator('input[name="password"]').fill("password123");
    await page.locator('input[name="passwordConfirm"]').fill("password123");
    await page.getByRole("button", { name: "회원가입" }).click();

    await expect(page.getByText("유효한 이메일을 입력해주세요")).toBeVisible();
  });

  test("register rejects a short password", async ({ page }) => {
    await setupGuestMocks(page);

    await page.goto("/register");
    await page.locator('input[name="name"]').fill("테스트");
    await page.locator('input[name="email"]').fill("test@example.com");
    await page.locator('input[name="password"]').fill("short1");
    await page.locator('input[name="passwordConfirm"]').fill("short1");
    await page.getByRole("button", { name: "회원가입" }).click();

    await expect(page.getByText("비밀번호는 최소 8자 이상이어야 합니다")).toBeVisible();
  });

  test("experience form requires a title", async ({ page }) => {
    await setupProtectedFormMocks(page);

    await page.goto("/experiences/new");
    await page.getByRole("button", { name: "저장" }).click();

    await expect(page.getByText("경험 제목을 입력해주세요.")).toBeVisible();
  });

  test("job posting form requires a company name", async ({ page }) => {
    await setupProtectedFormMocks(page);

    await page.goto("/jobs/new");
    await page.locator('input[name="position_title"]').fill("프론트엔드 엔지니어");
    await page
      .locator('textarea[name="raw_text"]')
      .fill("사용자 문제를 해결하고 협업을 통해 제품 완성도를 높일 수 있는 분을 찾습니다. React 경험을 우대합니다.");
    await page.getByRole("button", { name: "저장" }).click();

    await expect(page.getByText("회사명을 입력해주세요")).toBeVisible();
  });
});
