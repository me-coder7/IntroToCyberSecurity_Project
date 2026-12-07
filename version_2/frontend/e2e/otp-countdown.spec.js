import {test, expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';

async function startSMS(page) {
  await page.clock.install({time:new Date()});
  await page.clock.pauseAt(new Date(Date.now()+1000));
  await page.goto('/register');
  await page.getByLabel('User identifier').fill('counter-'+randomUUID());
  await page.getByLabel('Master password',{exact:true}).fill('SyntheticCountdownMaster!2026');
  await page.getByLabel('Confirm master password').fill('SyntheticCountdownMaster!2026');
  await page.getByRole('button',{name:'Continue to device registration'}).click();
  await page.getByLabel('Choose Authentication Method').selectOption('sms');
  await page.getByLabel('Country Code').fill('+1');
  await page.getByLabel('Mobile Number',{exact:true}).fill('2025550190');
  await expect(page.getByRole('button',{name:'Send OTP',exact:true})).toBeEnabled();
}
const response={success:true,status:'pending',provider:'development',real_sms:false,resend_after_seconds:30,destination:'…0190',message:'Synthetic UI test; no SMS sent.'};

test('Resend counts 30→29→20→0, enables after deadline and resets after resend',async({page})=>{
  let sends=0;
  await page.route('**/api/sms/send',route=>{sends++; return route.fulfill({json:response});});
  await startSMS(page); await page.getByRole('button',{name:'Send OTP',exact:true}).click();
  await expect(page.getByRole('button',{name:'Resend OTP in 30s',exact:true})).toBeDisabled();
  await page.clock.fastForward(1000);
  await expect(page.getByRole('button',{name:'Resend OTP in 29s',exact:true})).toBeDisabled();
  await page.clock.fastForward(9000);
  await expect(page.getByRole('button',{name:'Resend OTP in 20s',exact:true})).toBeDisabled();
  await page.clock.fastForward(20000);
  await expect(page.getByRole('button',{name:'Resend OTP',exact:true})).toBeEnabled();
  expect(sends).toBe(1);
  await page.getByRole('button',{name:'Resend OTP',exact:true}).click();
  await expect(page.getByRole('button',{name:'Resend OTP in 30s',exact:true})).toBeDisabled();
  expect(sends).toBe(2);
});

test('Server Retry-After controls the countdown after a rejected send',async({page})=>{
  let sends=0;
  await page.route('**/api/sms/send',route=>{
    sends++;
    return sends===1 ? route.fulfill({status:429,headers:{'Retry-After':'7'},json:{detail:'Wait before trying again.'}}) : route.fulfill({json:response});
  });
  await startSMS(page); await page.getByRole('button',{name:'Send OTP',exact:true}).click();
  await expect(page.getByRole('alert')).toContainText('Wait before trying again');
  await expect(page.getByRole('button',{name:'Send OTP in 7s',exact:true})).toBeDisabled();
  await page.clock.fastForward(7000);
  await expect(page.getByRole('button',{name:'Send OTP',exact:true})).toBeEnabled();
  await page.getByRole('button',{name:'Send OTP',exact:true}).click();
  await expect(page.getByRole('button',{name:'Resend OTP in 30s',exact:true})).toBeDisabled();
  expect(sends).toBe(2);
});

test('Sending/verifying states block duplicate requests and approval disables OTP entry',async({page})=>{
  let releaseSend,releaseCheck,sends=0,checks=0;
  await page.route('**/api/sms/send',async route=>{ sends++; await new Promise(resolve=>{releaseSend=resolve;}); await route.fulfill({json:response}); });
  await page.route('**/api/sms/verify',async route=>{ checks++; await new Promise(resolve=>{releaseCheck=resolve;}); await route.fulfill({json:{verified:true,status:'approved',provider:'development',sms_factor:Buffer.alloc(32).toString('base64url')}}); });
  await startSMS(page); await page.getByRole('button',{name:'Send OTP',exact:true}).click();
  await expect(page.getByRole('button',{name:'Sending OTP…',exact:true})).toBeDisabled();
  await expect.poll(()=>typeof releaseSend).toBe('function'); releaseSend();
  await expect(page.getByRole('button',{name:'Resend OTP in 30s',exact:true})).toBeDisabled();
  await page.getByLabel('SMS verification code').fill('123456');
  await page.getByRole('button',{name:'Verify OTP',exact:true}).click();
  await expect(page.getByRole('button',{name:'Verifying OTP…',exact:true})).toBeDisabled();
  await expect.poll(()=>typeof releaseCheck).toBe('function'); releaseCheck();
  await expect(page.locator('.sms-challenge')).toHaveAttribute('data-state','approved');
  await expect(page.getByLabel('SMS verification code')).toBeDisabled();
  expect(sends).toBe(1); expect(checks).toBe(1);
});
