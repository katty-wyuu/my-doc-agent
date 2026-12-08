import { test, expect } from "@playwright/test";

test("select models, test connection, persist masked key and clear account config", async ({
  page,
}) => {
  const email = `settings-${crypto.randomUUID()}@example.com`;
  await page.goto("/");
  await page.getByRole("button", { name: "创建账号", exact: true }).click();
  await page.getByLabel("你的称呼").fill("设置测试");
  await page.getByLabel("邮箱地址").fill(email);
  await page.getByLabel("密码", { exact: true }).fill("test-password-123");
  await page.getByRole("button", { name: "创建账号", exact: true }).click();
  await page.getByRole("button", { name: "AI 设置", exact: true }).click();
  const dialog = page.getByRole("dialog");
  const key = page.getByLabel("API Key", { exact: true });
  await page.getByLabel("模型服务商").selectOption("deepseek");
  await expect(key).toHaveAttribute("type", "password");
  await key.fill("invalid-test-key");
  await page.getByRole("button", { name: "获取模型列表" }).click();
  await page.getByLabel("模型名称").selectOption("deepseek-chat");
  await page.getByRole("button", { name: "测试连接", exact: true }).click();
  await expect(dialog.getByRole("alert")).toContainText("API Key 无效");
  await key.fill("test-key-never-real");
  await page.getByRole("button", { name: "测试连接", exact: true }).click();
  await expect(dialog.getByRole("status")).toContainText("连接成功");
  await page.getByLabel("模型名称").selectOption("deepseek-reasoner");
  await expect(dialog.getByRole("status")).toHaveCount(0);
  await page.getByLabel("模型名称").selectOption("deepseek-chat");
  await page.route("**/api/ai/settings", async (route) => {
    if (route.request().method() === "PUT")
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({ detail: "暂时无法保存，请重试" }),
      });
    else await route.continue();
  });
  await page.getByRole("button", { name: "保存配置" }).click();
  await expect(dialog.getByRole("alert")).toContainText("暂时无法保存");
  await page.unroute("**/api/ai/settings");
  const saved = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/ai/settings") && r.request().method() === "PUT",
  );
  await page.getByRole("button", { name: "保存配置" }).click();
  expect(await (await saved).text()).not.toContain("test-key-never-real");
  await expect(dialog.getByRole("status")).toContainText("已加密保存");
  await expect(key).toHaveValue("");
  await page.reload();
  await page.getByRole("button", { name: "AI 设置", exact: true }).click();
  await expect(page.getByLabel("模型名称")).toHaveValue("deepseek-chat");
  await expect(key).toHaveAttribute("placeholder", "已设置；留空保留原密钥");
  await page.getByRole("button", { name: "测试连接", exact: true }).click();
  await expect(dialog.getByRole("status")).toContainText("连接成功");
  expect(
    await page.evaluate(() =>
      JSON.stringify({ ...localStorage, ...sessionStorage }),
    ),
  ).not.toContain("test-key-never-real");
  await page.getByRole("button", { name: "关闭 AI 设置" }).click();
  await page.getByRole("button", { name: "退出登录" }).click();
  await page.getByLabel("邮箱地址").fill(email);
  await page.getByLabel("密码", { exact: true }).fill("test-password-123");
  await page.getByRole("button", { name: "登录纸间", exact: true }).click();
  await page.getByRole("button", { name: "AI 设置", exact: true }).click();
  await expect(page.getByLabel("模型名称")).toHaveValue("deepseek-chat");
  await page.getByRole("button", { name: "清除已保存配置" }).click();
  await expect(dialog.getByRole("status")).toContainText("已清除");
  await expect(
    page.getByRole("button", { name: "测试连接", exact: true }),
  ).toBeDisabled();
});
