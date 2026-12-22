// Optional helpers for Enhanced Chat (Messaging for Web) stories: an anonymous visitor on a start page, the agent's
// Omni-Channel, ending a chat so it frees the agent, and a manager monitoring one. Set CHAT_START_PAGES and, if needed, CHAT_FRAME_SELECTOR in
// config.ts. A flow that moves between the visitor's page and the agent's console records each as a video part
// (startVideoPart in evidence.ts), joined into one video when the run ends.
import { expect, Browser, FrameLocator, Page } from '@playwright/test';
import { CHAT_FRAME_SELECTOR, CHAT_START_PAGES } from './config';
import { escapeRegExp, query, trackContext } from './salesforce';
import { waiting } from './videoCuts';

// The start page's address. A "<site name>/<page>" entry is read from the site's domain in this org, so the same spec
// works in any sandbox.
export function startPageUrl(name: string): string {
  const entry = CHAT_START_PAGES[name];
  if (!entry) throw new Error(`No start page named ${name} in CHAT_START_PAGES (config.ts)`);
  if (/^https?:\/\//.test(entry)) return entry;
  const [site, page] = entry.split('/');
  const d = query(`SELECT Domain.Domain, PathPrefix FROM DomainSite WHERE Site.Name = '${site}'`);
  if (!d.length) throw new Error(`No domain for the ${site} site`);
  return `https://${d[0].Domain.Domain}${d[0].PathPrefix ?? ''}/${page}`;
}

// A fresh browser context with nothing signed in: an anonymous visitor.
export async function visitorPage(browser: Browser): Promise<Page> {
  const context = trackContext(await browser.newContext());
  return context.newPage();
}

export const chatFrame = (page: Page): FrameLocator => page.locator(CHAT_FRAME_SELECTOR).first().contentFrame();

// The visitor's message box in the chat window, once the conversation has opened.
export const messageBox = (page: Page) => chatFrame(page).getByRole('textbox').first();

export async function visitorSends(page: Page, text: string) {
  const box = messageBox(page);
  await expect(box, 'the chat window opens with a message box').toBeVisible({ timeout: 60_000 });
  // A message typed before the conversation opens stays "Not sent": wait for the first message in the history.
  await expect(chatFrame(page).getByRole('region', { name: 'Chat History' }).getByRole('listitem').first(),
    'the conversation has opened').toBeVisible({ timeout: 60_000 });
  await box.click();
  await box.fill(text);
  await box.press('Enter');
  await expect(chatFrame(page).getByText(text).first(), 'the message shows in the chat').toBeVisible({ timeout: 30_000 });
  await page.waitForTimeout(3_000);
  await expect(chatFrame(page).getByRole('status').filter({ hasText: 'Not sent' }), 'the message was sent').toHaveCount(0);
}

// --- The agent -----------------------------------------------------------------------------------------------------

const omniPanel = (page: Page) => page.getByRole('dialog', { name: 'Omni-Channel' });

async function openOmni(page: Page) {
  if (!(await omniPanel(page).isVisible())) {
    await page.getByRole('contentinfo', { name: 'Utility Bar' }).getByRole('button', { name: /Omni-Channel/ }).click();
  }
  await expect(omniPanel(page)).toBeVisible();
}

export async function setOmniStatus(page: Page, status: string) {
  await openOmni(page);
  const panel = omniPanel(page);
  await panel.getByRole('button', { name: 'Change your Omni-Channel status' }).click();
  await page.getByRole('menuitem', { name: status, exact: true }).or(page.getByRole('menuitemradio', { name: status, exact: true })).click();
  await expect(panel.getByText(status, { exact: true }).first()).toBeVisible();
}

export async function minimizeOmni(page: Page) {
  const panel = omniPanel(page);
  if (await panel.isVisible()) await panel.getByRole('button', { name: /^Minimize/ }).first().click().catch(() => undefined);
}

export async function acceptOffer(page: Page) {
  await openOmni(page);
  const accept = omniPanel(page).getByRole('button', { name: /^Accept/ }).first();
  await waiting(() => expect(accept, 'the chat is offered to the agent').toBeVisible({ timeout: 90_000 }));
  await accept.click();
}

// Every open chat is offered first, so a run starts with none. A chat's status can't be changed by API: an agent
// accepts and ends it.
export const openSessions = () => query("SELECT Id, Name, Status, Owner.Name FROM MessagingSession WHERE Status IN ('New', 'Waiting', 'Active') AND Origin != 'TriggeredOutbound'");
export const isoNow = (offsetMs = 0) => new Date(Date.now() + offsetMs).toISOString().replace(/\.\d+Z$/, 'Z');
export const sessionsSince = (since: string) => query(
  'SELECT Id, Name, Status, CaseId, Case.CaseNumber, Owner.Name, MessagingChannel.DeveloperName ' +
  `FROM MessagingSession WHERE CreatedDate >= ${since} AND Origin != 'TriggeredOutbound' ORDER BY CreatedDate DESC`);
export const session = (name: string) => query(`SELECT Id, Name, Status, CaseId, Owner.Name FROM MessagingSession WHERE Name = '${name}'`)[0];

export async function newSessionSince(since: string): Promise<Record<string, any>> {
  await waiting(() => expect.poll(() => sessionsSince(since).length, { message: 'a Messaging Session is created', timeout: 60_000 }).toBeGreaterThan(0));
  return sessionsSince(since)[0];
}

// The agent ends the chat from its console tab, then closes the tab: until the tab closes, the chat keeps one of the
// agent's slots.
export async function agentEndsChat(page: Page, name: string) {
  // The console keeps a disabled End Chat for other chat tabs; only the enabled one ends this chat.
  await page.getByRole('button', { name: /^End (Chat|Conversation)/, disabled: false }).first().click({ timeout: 15_000 });
  const confirm = page.getByRole('dialog').getByRole('button', { name: /^End/ });
  if (await confirm.isVisible().catch(() => false)) await confirm.click();
  await waiting(() => expect.poll(() => session(name).Status, { message: `${name} ends`, timeout: 30_000 }).toBe('Ended'));
}

export async function closeChatTab(page: Page, name: string) {
  const close = page.getByRole('button', { name: new RegExp(`^Close ${name}`) }).first();
  if (await close.isVisible().catch(() => false)) await close.click();
}

// Everyone online in Omni-Channel now, with their status. Anyone else online could be offered this run's chats.
export const onlineNow = (): string[] => query('SELECT User.Name, ServicePresenceStatus.MasterLabel FROM UserServicePresence WHERE IsCurrentState = true')
  .map((x) => `${x.User?.Name} (${x.ServicePresenceStatus?.MasterLabel})`);

// Before a chat run starts, and before its agent goes online: no chat is open and no one is online.
export function chatIsClear() {
  expect(openSessions().map((x) => `${x.Name} ${x.Status} ${x.Owner?.Name ?? ''}`), 'no chat is open or waiting: it would be offered first. End it, then rerun').toEqual([]);
  expect(onlineNow(), "no one is online in Omni-Channel: they could be offered this run's chats").toEqual([]);
}

// The agent's or manager's message box in the console.
export const composer = (page: Page) => page.getByRole('textbox', { name: /message/i }).filter({ visible: true }).first();

// --- The manager ------------------------------------------------------------------------------------------------

// Opens an agent's live chat from Command Center for Service: the agent's row on Service Reps, expanded, lists their
// chats, each with a Monitor link. Command Center has no /lightning path, so it opens from the app's navigation.
export async function monitorChat(page: Page, agent: string, name: string) {
  const nav = page.getByRole('navigation', { name: 'Global' });
  const link = nav.getByRole('link', { name: 'Command Center for Service' });
  if (await link.isVisible().catch(() => false)) await link.click();
  else {
    await nav.getByRole('button', { name: 'Show Navigation Menu' }).click();
    await page.getByRole('menuitem', { name: 'Command Center for Service' }).or(page.getByRole('option', { name: 'Command Center for Service' })).first().click();
  }
  await expect(page.getByRole('tab', { name: 'Service Reps', exact: true })).toBeVisible({ timeout: 45_000 });
  const rep = page.getByRole('row').filter({ hasText: agent }).first();
  await expect(rep, `${agent} is on Service Reps`).toBeVisible({ timeout: 45_000 });
  await rep.getByRole('link', { name: 'Expand/Collapse agent Work' }).click();
  await page.getByRole('row').filter({ hasText: name }).getByRole('link', { name: 'Monitor', exact: true }).click();
}

// Monitor opens the conversation in a small window where a manager can whisper, not the chat's page. The chat's own link
// on the same row opens the page: openMonitoredChat closes the window and follows it.
export const monitorWindow = (page: Page, name: string) => page.getByRole('dialog', { name, exact: true });
export async function openMonitoredChat(page: Page, name: string) {
  await monitorWindow(page, name).getByRole('button', { name: 'Close', exact: true }).click();
  await page.getByRole('row').filter({ hasText: name }).getByRole('link', { name: new RegExp(`^${escapeRegExp(name)}`) }).click();
}
