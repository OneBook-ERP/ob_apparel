const { test: setup, expect } = require('@playwright/test');
const path = require('path');
const fs = require('fs');

const authFile = path.join(__dirname, '.auth/admin.json');

setup('authenticate as Administrator via API', async ({ playwright, baseURL }) => {
  const dir = path.dirname(authFile);
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }

  // Create an API request context
  const request = await playwright.request.newContext({ baseURL });
  
  // Post login credentials
  const res = await request.post('/api/method/login', {
    data: { usr: 'Administrator', pwd: 'admin' },
  });
  
  expect(res.status()).toBe(200);
  const json = await res.json();
  expect(json.message).toBe('Logged In');

  // Save the authenticated cookie state
  await request.storageState({ path: authFile });
  await request.dispose();
});
