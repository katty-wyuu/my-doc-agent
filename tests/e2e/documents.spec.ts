import { test, expect, type Page } from "@playwright/test";

async function setup(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "创建账号", exact: true }).click();
  await page.getByLabel("你的称呼").fill("创作者");
  await page
    .getByLabel("邮箱地址")
    .fill(`e2e-${crypto.randomUUID()}@example.com`);
  await page.getByLabel("密码", { exact: true }).fill("e2e-password-123");
  await page.getByRole("button", { name: "创建账号", exact: true }).click();
  await expect(page.getByRole("heading", { name: "我的文档" })).toBeVisible();
  await page
    .getByRole("button", { name: "新建文档", exact: true })
    .last()
    .click();
  await expect(page.getByLabel("文档标题")).toBeVisible();
  await page.getByLabel("文档标题").fill("产品灵感手记");
  await page.getByLabel("文档正文").fill("一个值得记录的想法。");
  await expect(page.getByRole("status")).toHaveText("已保存");
}

test("create, autosave, reload, search and delete a real document", async ({
  page,
}) => {
  await setup(page);
  await page.reload();
  await page
    .getByRole("button")
    .filter({ hasText: "产品灵感手记" })
    .last()
    .click();
  await expect(page.getByLabel("文档正文")).toContainText(
    "一个值得记录的想法。",
  );
  await expect(page.getByLabel("文档标题")).toHaveValue("产品灵感手记");
  await page.getByRole("button", { name: "文档列表", exact: true }).click();
  await page.getByLabel("搜索文档").fill("不存在的关键词");
  await expect(
    page.getByRole("heading", { name: "没有找到相关文档" }),
  ).toBeVisible();
  await page.getByLabel("搜索文档").fill("产品");
  await page
    .getByRole("button")
    .filter({ hasText: "产品灵感手记" })
    .last()
    .click();
  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "删除文档", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "没有找到相关文档" }),
  ).toBeVisible();
});

test("AI preview requires acceptance and supports undo", async ({ page }) => {
  await setup(page);
  await page.getByRole("button", { name: "开始生成" }).click();
  await expect(page.locator(".ai-preview")).toContainText(
    "这是一份清晰的文档摘要。",
  );
  await expect(page.getByLabel("文档正文")).toContainText(
    "一个值得记录的想法。",
  );
  await page.getByRole("button", { name: "放弃", exact: true }).click();
  await expect(page.locator(".ai-preview")).toHaveCount(0);
  await page.getByRole("button", { name: "开始生成" }).click();
  await page.getByRole("button", { name: "接受并替换" }).click();
  await expect(page.getByLabel("文档正文")).toContainText(
    "这是一份清晰的文档摘要。",
  );
  await expect(page.getByRole("status")).toHaveText("已保存");
  await page.getByRole("button", { name: "撤销", exact: true }).click();
  await expect(page.getByLabel("文档正文")).toContainText(
    "一个值得记录的想法。",
  );
  await expect(page.getByRole("status")).toHaveText("已保存");
});

test("anonymous share is read only and revocation takes effect", async ({
  page,
  browser,
}) => {
  await setup(page);
  await page.getByRole("button", { name: "分享", exact: true }).click();
  await page.getByRole("button", { name: "创建只读链接" }).click();
  const link = await page.getByLabel("分享链接").inputValue();
  const guest = await browser.newContext();
  const view = await guest.newPage();
  await view.goto(link);
  await expect(
    view.getByRole("heading", { name: "产品灵感手记" }),
  ).toBeVisible();
  await expect(view.locator(".tiptap")).toHaveAttribute(
    "contenteditable",
    "false",
  );
  await page.getByRole("button", { name: "撤销本文档的所有分享" }).click();
  await view.reload();
  await expect(view.getByRole("alert")).toContainText("分享不存在或已撤销");
  await guest.close();
});

test("save failure retains the draft and retry persists it; conflicts do not overwrite", async ({
  page,
}) => {
  await setup(page);
  await page.route("**/api/documents/*", async (route) => {
    if (route.request().method() === "PATCH")
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: '{"detail":"测试网络不可用"}',
      });
    else await route.continue();
  });
  await page.getByLabel("文档正文").fill("离线时保留的草稿");
  await expect(page.getByRole("status")).toHaveText("保存失败");
  await expect(page.getByLabel("文档正文")).toContainText("离线时保留的草稿");
  await page.unroute("**/api/documents/*");
  await page.getByRole("button", { name: "重试保存" }).click();
  await expect(page.getByRole("status")).toHaveText("已保存");
  const docs = await (await page.request.get("/api/documents")).json();
  const detail = await (
    await page.request.get(`/api/documents/${docs[0].id}`)
  ).json();
  await page.request.patch(`/api/documents/${detail.id}`, {
    data: {
      title: detail.title,
      content: detail.content,
      version: detail.version,
    },
  });
  await page.getByLabel("文档正文").fill("冲突中的本地草稿");
  await expect(page.getByRole("status")).toHaveText("版本冲突");
  await expect(page.getByLabel("文档正文")).toContainText("冲突中的本地草稿");
  const persisted = await (
    await page.request.get(`/api/documents/${detail.id}`)
  ).json();
  expect(persisted.plain_text).toBe("离线时保留的草稿");
});

test("mobile layout keeps editor usable without horizontal overflow", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await setup(page);
  await page.getByRole("button", { name: "收起 AI 助手" }).click();
  await expect(page.getByLabel("文档正文")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
