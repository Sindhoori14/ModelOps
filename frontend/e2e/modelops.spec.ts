import { test, expect } from '@playwright/test'

test('dashboard shell renders navigation', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('ModelOps')).toBeVisible()
  await expect(page.getByRole('navigation')).toBeVisible()
})
