import { expect, test, type Page, type Route } from "@playwright/test";
import type { Experience, Generation, GenerationRequest, JobPosting, User } from "../../types/api";

const mockUser: User = {
  id: "user-1",
  email: "test@example.com",
  name: "테스트 사용자",
};

const mockExperience: Experience = {
  id: "exp-1",
  user_id: mockUser.id,
  title: "캠퍼스 서비스 개선 프로젝트",
  description: "학생 사용성 개선을 위해 서비스 플로우를 재정비했습니다.",
  three_c: {
    customer: "학내 서비스를 사용하는 재학생",
    company: "느린 신청 절차와 높은 이탈률",
    competitor: "타 대학 통합 포털 사례 분석",
  },
  four_p: {
    product: "신청 완료율 32% 향상",
    price: "운영팀 문의 18% 감소",
    place: "Next.js 기반 웹 서비스",
    promotion: "학내 커뮤니티 공유로 참여 확대",
  },
  tags: ["리더십", "문제해결"],
  created_at: "2026-03-10T09:00:00Z",
  updated_at: "2026-03-10T09:00:00Z",
};

const mockJob: JobPosting = {
  id: "job-1",
  user_id: mockUser.id,
  company_name: "테스트기업",
  position_title: "프론트엔드 엔지니어",
  raw_text:
    "사용자 중심 제품 개선 경험, React 및 TypeScript 활용 역량, 협업과 문제 해결 능력을 중요하게 평가합니다.",
  analyzed_requirements: {
    position_level: "주니어",
    key_responsibilities: ["UI 개발", "제품 개선"],
    required_skills: ["React", "TypeScript"],
    preferred_qualifications: ["협업 경험"],
    company_values: ["고객 집착"],
    domain_keywords: ["웹서비스", "제품지표"],
  },
  source_url: "https://example.com/jobs/1",
  created_at: "2026-03-10T10:00:00Z",
};

const mockGeneration: Generation = {
  id: "gen-history-1",
  user_id: mockUser.id,
  job_posting_id: mockJob.id,
  question_type: "지원동기",
  template_variant: "default",
  status: "completed",
  tone: "balanced",
  char_limit: 800,
  result_text: "테스트기업의 사용자 중심 문화에 공감하며 기여하고 싶습니다.",
  pipeline_metadata: {
    template_id: "default",
    experiences_used: [mockExperience.title],
    total_timing_ms: 2100,
  },
  created_at: "2026-03-10T11:00:00Z",
  completed_at: "2026-03-10T11:00:02Z",
};

type MockOptions = {
  experiences?: Experience[];
  jobs?: JobPosting[];
  generations?: Generation[];
  onExperienceCreate?: (payload: Partial<Experience>) => void;
  onJobCreate?: (payload: Partial<JobPosting>) => void;
  onGenerationCreate?: (payload: GenerationRequest) => void;
};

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

async function setupAuthenticatedMocks(page: Page, options: MockOptions = {}) {
  let experiences = [...(options.experiences ?? [mockExperience])];
  let jobs = [...(options.jobs ?? [mockJob])];
  let generations = [...(options.generations ?? [mockGeneration])];

  await page.addInitScript(() => {
    window.localStorage.setItem("access_token", "mock-token");
    window.localStorage.setItem("refresh_token", "mock-refresh");
  });

  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const pathname = new URL(request.url()).pathname;
    const method = request.method();

    if (pathname.endsWith("/auth/me")) {
      await fulfillJson(route, mockUser);
      return;
    }

    if (pathname.endsWith("/experiences/") && method === "GET") {
      await fulfillJson(route, experiences);
      return;
    }

    if (pathname.endsWith("/experiences/") && method === "POST") {
      const payload = request.postDataJSON() as Partial<Experience>;
      options.onExperienceCreate?.(payload);
      const created: Experience = {
        id: `exp-${experiences.length + 1}`,
        user_id: mockUser.id,
        title: payload.title ?? "새 경험",
        description: payload.description,
        three_c: payload.three_c,
        four_p: payload.four_p,
        tags: payload.tags ?? [],
        created_at: "2026-03-11T09:00:00Z",
        updated_at: "2026-03-11T09:00:00Z",
      };
      experiences = [created, ...experiences];
      await fulfillJson(route, created, 201);
      return;
    }

    if (pathname.endsWith("/jobs/") && method === "GET") {
      await fulfillJson(route, jobs);
      return;
    }

    if (pathname.endsWith("/jobs/") && method === "POST") {
      const payload = request.postDataJSON() as Partial<JobPosting>;
      options.onJobCreate?.(payload);
      const created: JobPosting = {
        id: `job-${jobs.length + 1}`,
        user_id: mockUser.id,
        company_name: payload.company_name ?? "새 회사",
        position_title: payload.position_title ?? "새 포지션",
        raw_text: payload.raw_text ?? "",
        analyzed_requirements: payload.analyzed_requirements,
        source_url: payload.source_url,
        created_at: "2026-03-11T10:00:00Z",
      };
      jobs = [created, ...jobs];
      await fulfillJson(route, created, 201);
      return;
    }

    const jobMatch = pathname.match(/\/api\/v1\/jobs\/([^/]+)$/);
    if (jobMatch && method === "GET") {
      const job = jobs.find((item) => item.id === jobMatch[1]);
      await fulfillJson(route, job ?? { detail: "Not found" }, job ? 200 : 404);
      return;
    }

    if (pathname.endsWith("/generations/") && method === "GET") {
      await fulfillJson(route, generations);
      return;
    }

    if (pathname.endsWith("/generations/") && method === "POST") {
      const payload = request.postDataJSON() as GenerationRequest;
      options.onGenerationCreate?.(payload);
      const created: Generation = {
        id: `gen-${generations.length + 1}`,
        user_id: mockUser.id,
        job_posting_id: payload.job_posting_id,
        question_type: payload.question_type,
        template_variant: payload.template_variant,
        status: "completed",
        tone: payload.tone ?? "balanced",
        char_limit: payload.char_limit ?? 800,
        result_text: "테스트 결과 자소서 본문입니다.",
        pipeline_metadata: {
          template_id: payload.template_variant,
          experiences_used: payload.selected_experience_ids,
          total_timing_ms: 1800,
        },
        created_at: "2026-03-11T11:00:00Z",
        completed_at: "2026-03-11T11:00:02Z",
      };
      generations = [created, ...generations];
      await fulfillJson(route, created, 201);
      return;
    }

    const generationMatch = pathname.match(/\/api\/v1\/generations\/([^/]+)$/);
    if (generationMatch && method === "GET") {
      const generation = generations.find((item) => item.id === generationMatch[1]);
      await fulfillJson(route, generation ?? { detail: "Not found" }, generation ? 200 : 404);
      return;
    }

    await fulfillJson(route, { detail: `Unhandled ${method} ${pathname}` }, 404);
  });
}

test.describe("Full User Flow", () => {
  test("login page renders with Korean labels", async ({ page }) => {
    await setupGuestMocks(page);

    await page.goto("/login");

    await expect(page.getByRole("heading", { name: "로그인" })).toBeVisible();
    await expect(page.getByText("이메일")).toBeVisible();
    await expect(page.getByText("비밀번호")).toBeVisible();
    await expect(page.getByRole("button", { name: "로그인" })).toBeVisible();
  });

  test("register page renders with Korean labels", async ({ page }) => {
    await setupGuestMocks(page);

    await page.goto("/register");

    await expect(page.getByRole("heading", { name: "회원가입" })).toBeVisible();
    await expect(page.getByText("이름")).toBeVisible();
    await expect(page.getByText("이메일")).toBeVisible();
    await expect(page.getByText("비밀번호 확인")).toBeVisible();
  });

  test("experiences page renders mocked cards and completion status", async ({ page }) => {
    await setupAuthenticatedMocks(page, { experiences: [mockExperience] });

    await page.goto("/experiences");

    await expect(page.getByRole("heading", { name: "경험 관리" })).toBeVisible();
    await expect(page.getByText(mockExperience.title)).toBeVisible();
    await expect(page.getByText("3C4P 작성 상태: 7/7")).toBeVisible();
    await expect(page.getByText("리더십")).toBeVisible();
  });

  test("new experience form submits the expected payload", async ({ page }) => {
    let submittedPayload: Partial<Experience> | undefined;

    await setupAuthenticatedMocks(page, {
      experiences: [],
      onExperienceCreate: (payload) => {
        submittedPayload = payload;
      },
    });

    await page.goto("/experiences/new");
    await page.locator('input[name="title"]').fill("신규 결제 플로우 개선");
    await page.locator('textarea[name="description"]').fill("복잡한 결제 단계를 간소화한 프로젝트입니다.");
    await page.locator('textarea[name="three_c.customer"]').fill("모바일 결제를 자주 사용하는 고객");
    await page.locator('textarea[name="three_c.company"]').fill("결제 중 이탈률 증가");
    await page.locator('textarea[name="three_c.competitor"]').fill("간편결제 선도 서비스 분석");
    await page.locator('textarea[name="four_p.product"]').fill("전환율 14% 향상");
    await page.locator('textarea[name="four_p.price"]').fill("문의 9% 감소");
    await page.locator('textarea[name="four_p.place"]').fill("모바일 웹 결제 화면 개선");
    await page.locator('textarea[name="four_p.promotion"]').fill("사내 데모데이 발표");
    await page.locator('input[name="tags"]').fill("React, 협업");

    await page.getByRole("button", { name: "저장" }).click();

    await page.waitForURL("**/experiences");
    expect(submittedPayload).toMatchObject({
      title: "신규 결제 플로우 개선",
      description: "복잡한 결제 단계를 간소화한 프로젝트입니다.",
      tags: ["React", "협업"],
      three_c: {
        customer: "모바일 결제를 자주 사용하는 고객",
        company: "결제 중 이탈률 증가",
        competitor: "간편결제 선도 서비스 분석",
      },
      four_p: {
        product: "전환율 14% 향상",
        price: "문의 9% 감소",
        place: "모바일 웹 결제 화면 개선",
        promotion: "사내 데모데이 발표",
      },
    });
    await expect(page.getByText("신규 결제 플로우 개선")).toBeVisible();
  });

  test("jobs page opens a mocked detail page", async ({ page }) => {
    await setupAuthenticatedMocks(page, { jobs: [mockJob] });

    await page.goto("/jobs");

    await expect(page.getByRole("heading", { name: "채용공고 관리" })).toBeVisible();
    await expect(page.getByText(mockJob.company_name)).toBeVisible();
    await page.getByRole("link", { name: new RegExp(mockJob.company_name) }).click();

    await page.waitForURL("**/jobs/job-1");
    await expect(page.getByRole("heading", { name: mockJob.company_name })).toBeVisible();
    await expect(page.getByText("분석된 요건")).toBeVisible();
    await expect(page.getByRole("link", { name: "자소서 생성하기" })).toBeVisible();
  });

  test("new job form submits the expected payload", async ({ page }) => {
    let submittedPayload: Partial<JobPosting> | undefined;

    await setupAuthenticatedMocks(page, {
      jobs: [],
      onJobCreate: (payload) => {
        submittedPayload = payload;
      },
    });

    await page.goto("/jobs/new");
    await page.locator('input[name="company_name"]').fill("토스");
    await page.locator('input[name="position_title"]').fill("제품 디자이너");
    await page
      .locator('textarea[name="raw_text"]')
      .fill("사용자 문제를 정의하고 여러 직군과 협업해 제품 경험을 개선할 수 있는 분을 찾습니다. 디자인 시스템 운영 경험을 우대합니다.");
    await page.locator('input[name="source_url"]').fill("https://example.com/jobs/toss");

    await page.getByRole("button", { name: "저장" }).click();

    await page.waitForURL("**/jobs");
    expect(submittedPayload).toMatchObject({
      company_name: "토스",
      position_title: "제품 디자이너",
      source_url: "https://example.com/jobs/toss",
    });
    expect(submittedPayload?.raw_text).toContain("디자인 시스템 운영 경험");
    await expect(page.getByText("토스")).toBeVisible();
  });

  test("generate wizard submits selected options and renders the mocked result", async ({ page }) => {
    let submittedPayload: GenerationRequest | undefined;

    await setupAuthenticatedMocks(page, {
      jobs: [mockJob],
      experiences: [mockExperience],
      generations: [],
      onGenerationCreate: (payload) => {
        submittedPayload = payload;
      },
    });

    await page.goto("/generate?job_id=job-1");

    await expect(page.getByRole("heading", { name: "새 자소서 생성" })).toBeVisible();
    await expect(page.locator("select")).toHaveValue("job-1");

    await page.getByRole("radio", { name: "직무역량" }).check();
    await page.getByRole("radio", { name: "합쇼체 (대기업/공기업)" }).check();
    await page.getByRole("button", { name: "1000자" }).click();
    await page.getByRole("checkbox", { name: "자동 선택 (상위 3개)" }).uncheck();
    await page.getByRole("checkbox", { name: mockExperience.title }).check();

    await page.getByRole("button", { name: "자소서 생성하기" }).click();

    await page.waitForURL("**/generate/gen-1");
    expect(submittedPayload).toEqual({
      job_posting_id: "job-1",
      question_type: "직무역량",
      template_variant: "default",
      tone: "formal",
      char_limit: 1000,
      selected_experience_ids: ["exp-1"],
    });
    await expect(page.getByRole("heading", { name: "자소서 생성 결과" })).toBeVisible();
    await expect(page.getByText("테스트 결과 자소서 본문입니다.")).toBeVisible();
  });

  test("generation history renders mocked items and opens the detail view", async ({ page }) => {
    await setupAuthenticatedMocks(page, {
      jobs: [mockJob],
      generations: [mockGeneration],
    });

    await page.goto("/generate/history");

    await expect(page.getByRole("heading", { name: "자소서 생성 내역" })).toBeVisible();
    await expect(page.getByText("완료됨")).toBeVisible();
    await expect(page.getByText(`${mockJob.company_name} - ${mockJob.position_title}`)).toBeVisible();

    await page.getByRole("link", { name: new RegExp(mockGeneration.question_type) }).click();

    await page.waitForURL("**/generate/gen-history-1");
    await expect(page.getByRole("heading", { name: "자소서 생성 결과" })).toBeVisible();
    await expect(page.getByText(mockGeneration.result_text ?? "")).toBeVisible();
  });
});
