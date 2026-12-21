import { expect, test } from '@playwright/test';

test.describe('Web-am-thuc Smoke & Auth Guards', () => {
  test('home page loads without console errors', async ({ page }) => {
    const errors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') errors.push(msg.text());
    });
    await page.goto('/');
    await expect(page).toHaveTitle(/Web/i);
    expect(errors).toEqual([]);
  });

  test('/recommend prompts login when unauthenticated', async ({ page }) => {
    await page.goto('/recommend');
    await page.getByRole('button', { name: /gợi ý/i }).click();
    await expect(page.getByText(/Vui lòng đăng nhập/i)).toBeVisible();
  });

  test('/login page does not expose seed credentials', async ({ page }) => {
    await page.goto('/login');
    const bodyText = await page.locator('body').innerText();
    expect(bodyText).not.toContain('Admin123456');
    expect(bodyText).not.toContain('User123456');
    expect(bodyText).not.toContain('tuan@bepviet.local');
  });
});
