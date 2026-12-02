const repository = 'https://github.com/xpf0000/FlyADE';
const releases = `${repository}/releases`;

const chinese = {
  skip: '跳到正文',
  navWorkspace: '工作台',
  navMemory: 'AI 记忆',
  navDownload: '下载',
  heroLine1: '多位 Agent，',
  heroLine2: '一个工作台。',
  heroBody: '在本地桌面应用中运行编程 Agent、管理终端和文件，并保存项目记忆。',
  heroDownload: '下载 FlyADE',
  tabWorkspace: '工作台',
  tabParallel: '分屏终端',
  tabMemory: 'AI 记忆',
  supportTitle: '继续使用你熟悉的 Agent。',
  workflowTitle: '从开工到验收。',
  workflowBody: '打开本地项目，从发出第一条指令，到检查 Agent 修改的文件，都能在同一个窗口里完成。',
  flowParallel: '并排推进不同任务',
  flowParallelBody: '分屏查看多个终端，为并行任务创建独立的 Git worktree 和分支。',
  flowResume: '接着上次的会话做',
  flowResumeBody: '搜索并恢复 Agent 的原生会话。需要确认、回复或回看任务结果时，从「关注」跳回对应终端。',
  flowFiles: '就地查看和修改文件',
  flowFilesBody: '在终端旁打开项目文件，编辑代码或 Markdown，也可以把标注过的截图发给 Agent。',
  memoryTitle: '换个 Agent，带上上下文。',
  memoryBody: '把项目约定、常用命令和关键决定保存在本机。交接任务时，挑选要带给下一位 Agent 的记忆。',
  memoryDetail: '账户登录和模型访问由所选的 Agent CLI 处理。',
  memoryAlt: 'FlyADE AI 记忆中心，显示项目记忆星图和记录',
  downloadTitle: '下载 FlyADE',
  downloadBody: '按操作系统和处理器选择安装包。',
  appleSilicon: 'Apple 芯片',
  appleSiliconDetail: '搭载 Apple 芯片的 Mac',
  intelDetail: '搭载 Intel 处理器的 Mac',
  winInstaller: 'Windows 安装版',
  winPortable: 'Windows 便携版',
  linuxX64Detail: 'Intel 和 AMD 处理器',
  linuxArmDetail: '64 位 ARM 处理器',
  allReleases: '在 GitHub 查看所有版本',
  footerLine: '面向编程 Agent 的开源桌面工作台。',
  license: 'MIT 许可证',
};

const screenshots = {
  workspace: {
    caption: ['Project files, native sessions, and terminals in view.', '项目文件、原生会话和终端同时可见。'],
    alt: ['FlyADE workbench showing a local project, file browser, and terminal', 'FlyADE 工作台，显示本地项目、文件浏览器和终端'],
  },
  parallel: {
    caption: ['Run two terminals side by side and keep both in view.', '分屏运行终端，同时查看两个任务。'],
    alt: ['FlyADE showing two terminal sessions side by side', 'FlyADE 工作台中的两个并排终端会话'],
  },
  memory: {
    caption: ['Review local notes, decisions, and conventions in the AI Memory Center.', '在 AI 记忆中心查看本地笔记、决定和项目约定。'],
    alt: ['FlyADE AI Memory Center with a memory map and records', 'FlyADE AI 记忆中心，显示记忆星图和记录'],
  },
};

const assets = {
  'mac-arm64-dmg': ['{brand}-{version}-mac-arm64.dmg', 'Apple Silicon DMG', 'Apple 芯片 DMG'],
  'mac-arm64-zip': ['{brand}-{version}-mac-arm64.zip', 'Apple Silicon ZIP', 'Apple 芯片 ZIP'],
  'mac-x64-dmg': ['{brand}-{version}-mac-x64.dmg', 'Intel Mac DMG', 'Intel Mac DMG'],
  'mac-x64-zip': ['{brand}-{version}-mac-x64.zip', 'Intel Mac ZIP', 'Intel Mac ZIP'],
  'win-x64-installer': ['{brand}-Setup-{version}.exe', 'Windows x64 installer EXE', 'Windows x64 安装版 EXE'],
  'win-x64-portable': ['{brand}-Portable-{version}-win-x64.exe', 'Windows x64 portable EXE', 'Windows x64 便携版 EXE'],
  'linux-x64-deb': ['{brand}-{version}-linux-amd64.deb', 'Linux x64 DEB', 'Linux x64 DEB'],
  'linux-x64-rpm': ['{brand}-{version}-linux-x86_64.rpm', 'Linux x64 RPM', 'Linux x64 RPM'],
  'linux-arm64-deb': ['{brand}-{version}-linux-arm64.deb', 'Linux ARM64 DEB', 'Linux ARM64 DEB'],
  'linux-arm64-rpm': ['{brand}-{version}-linux-aarch64.rpm', 'Linux ARM64 RPM', 'Linux ARM64 RPM'],
};

const languageButton = document.querySelector('#language');
const image = document.querySelector('#product-image');
const previewLink = document.querySelector('#preview-link');
const previewPanel = document.querySelector('#preview-panel');
const previewNote = document.querySelector('#preview-note');
const releaseVersion = document.querySelector('#release-version');
const assetLinks = [...document.querySelectorAll('[data-asset]')];
const localizedText = [...document.querySelectorAll('[data-copy]')].map(node => ({
  node, source: node.textContent, translated: chinese[node.dataset.copy],
}));

const localizedLabels = [
  ['.site-nav', 'aria-label', 'Main navigation', '主导航'],
  ['.product', 'aria-label', 'FlyADE product preview', 'FlyADE 功能预览'],
  ['.product-tabs', 'aria-label', 'Product views', '产品视图'],
  ['.agent-list', 'aria-label', 'Supported coding agents', '支持的编程 Agent'],
  ['.platform-tabs', 'aria-label', 'Operating system', '操作系统'],
  ['[data-alt="memoryAlt"]', 'alt', screenshots.memory.alt[0], chinese.memoryAlt],
];

const englishTitle = document.title;
let locale = initialLocale();
let screenshot = 'workspace';
let currentRelease = '';

function initialLocale() {
  try {
    const preference = localStorage.getItem('flyade.locale');
    if (preference === 'en' || preference === 'zh-CN') return preference;
  } catch {
    // Browser settings can disable storage without affecting language selection.
  }
  return /^zh(?:-|$)/i.test(navigator.language) ? 'zh-CN' : 'en';
}

function displayImage(view) {
  screenshot = view;
  const path = `./assets/screens/${view}.webp`;
  if (image.getAttribute('src') !== path) {
    image.src = path;
    previewPanel.classList.remove('is-changing');
    requestAnimationFrame(() => previewPanel.classList.add('is-changing'));
  }
  const language = locale === 'zh-CN' ? 1 : 0;
  image.alt = screenshots[view].alt[language];
  previewLink.href = path;
  previewLink.setAttribute('aria-label', language ? '在新标签页查看原尺寸截图' : 'Open full-size screenshot in a new tab');
  previewNote.textContent = screenshots[view].caption[language];
}

function updateReleaseLabels() {
  const isChinese = locale === 'zh-CN';
  releaseVersion.textContent = isChinese ? `最新版本 ${currentRelease}` : `Latest ${currentRelease}`;
  releaseVersion.hidden = !currentRelease;
  for (const link of assetLinks) {
    const [, en, zh] = assets[link.dataset.asset];
    const direct = link.dataset.direct === 'true';
    const label = isChinese
      ? (direct ? `下载 ${zh}` : `在 GitHub 查找 ${zh}`)
      : (direct ? `Download ${en}` : `Find ${en} on GitHub`);
    link.setAttribute('aria-label', label);
  }
}

function updateLanguage() {
  const isChinese = locale === 'zh-CN';
  document.documentElement.lang = locale;
  document.title = isChinese ? 'FlyADE | 多位 Agent，一个工作台' : englishTitle;
  for (const { node, source, translated } of localizedText) node.textContent = isChinese ? translated : source;
  for (const [selector, attribute, en, zh] of localizedLabels) {
    document.querySelector(selector).setAttribute(attribute, isChinese ? zh : en);
  }
  languageButton.textContent = isChinese ? 'English' : '简体中文';
  languageButton.lang = isChinese ? 'en' : 'zh-CN';
  languageButton.setAttribute('aria-label', isChinese ? 'Switch to English' : '切换到简体中文');
  displayImage(screenshot);
  updateReleaseLabels();
}

function setUpTabs(group, defaultTab, panelFor, onChange) {
  const buttons = [...group.querySelectorAll('button')];
  group.setAttribute('role', 'tablist');
  for (const button of buttons) {
    const panel = panelFor(button.dataset.tab);
    button.id = `${group.dataset.tabs}-tab-${button.dataset.tab}`;
    button.setAttribute('role', 'tab');
    button.setAttribute('aria-controls', panel.id);
    panel.setAttribute('role', 'tabpanel');
    panel.tabIndex = 0;
  }

  function activate(button, focus = false) {
    for (const candidate of buttons) {
      const selected = candidate === button;
      candidate.setAttribute('aria-selected', String(selected));
      candidate.tabIndex = selected ? 0 : -1;
    }
    const panel = panelFor(button.dataset.tab);
    panel.setAttribute('aria-labelledby', button.id);
    onChange(button.dataset.tab);
    if (focus) button.focus();
  }

  for (const [index, button] of buttons.entries()) {
    button.addEventListener('click', () => activate(button));
    button.addEventListener('keydown', event => {
      const directions = { ArrowLeft: -1, ArrowRight: 1 };
      let nextIndex;
      if (event.key === 'Home') nextIndex = 0;
      else if (event.key === 'End') nextIndex = buttons.length - 1;
      else if (Object.hasOwn(directions, event.key)) {
        nextIndex = (index + directions[event.key] + buttons.length) % buttons.length;
      } else return;
      event.preventDefault();
      activate(buttons[nextIndex], true);
    });
  }
  activate(buttons.find(button => button.dataset.tab === defaultTab) ?? buttons[0]);
  group.hidden = false;
}

function activePlatform() {
  const client = navigator.userAgentData?.platform || navigator.platform || navigator.userAgent;
  if (/win/i.test(client)) return 'win';
  if (/linux/i.test(client) && !/android/i.test(navigator.userAgent)) return 'linux';
  return 'mac';
}

function downloadLink(asset, releaseTag) {
  if (typeof asset?.browser_download_url !== 'string' || asset.state !== 'uploaded') return null;
  let url;
  try {
    url = new URL(asset.browser_download_url);
  } catch {
    return null;
  }
  const basePath = `/xpf0000/FlyADE/releases/download/${releaseTag}/`;
  return url.origin === 'https://github.com' && url.pathname === basePath + asset.name
    ? url.href
    : null;
}

async function loadRelease() {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 7000);
  try {
    const response = await fetch('https://api.github.com/repos/xpf0000/FlyADE/releases/latest', {
      headers: { Accept: 'application/vnd.github+json' },
      signal: controller.signal,
    });
    if (!response.ok) return;
    const release = await response.json();
    const tag = release.tag_name;
    if (typeof tag !== 'string' || !/^v\d+\.\d+\.\d+$/.test(tag) || !Array.isArray(release.assets)) return;
    const version = tag.slice(1);
    let found = false;
    for (const link of assetLinks) {
      const [pattern] = assets[link.dataset.asset];
      const names = ['FlyADE', 'FlyCode'].map(brand => pattern.replace('{brand}', brand).replace('{version}', version));
      const asset = release.assets.find(item => names.includes(item?.name));
      const url = downloadLink(asset, tag);
      if (url) {
        link.href = url;
        link.dataset.direct = 'true';
        found = true;
      }
    }
    if (found) currentRelease = tag;
  } catch {
    // The installer links already lead to the public GitHub Releases page.
  } finally {
    clearTimeout(timeout);
    updateReleaseLabels();
  }
}

previewPanel.addEventListener('animationend', () => previewPanel.classList.remove('is-changing'));
setUpTabs(document.querySelector('[data-tabs="preview"]'), 'workspace', () => previewPanel, displayImage);
const platformPanels = [...document.querySelectorAll('[data-platform]')];
setUpTabs(
  document.querySelector('[data-tabs="platform"]'),
  activePlatform(),
  platform => document.querySelector(`#platform-${platform}`),
  active => {
    for (const panel of platformPanels) panel.hidden = panel.dataset.platform !== active;
  },
);
languageButton.addEventListener('click', () => {
  locale = locale === 'en' ? 'zh-CN' : 'en';
  try { localStorage.setItem('flyade.locale', locale); } catch { /* Language still changes in this tab. */ }
  updateLanguage();
});
languageButton.hidden = false;
updateLanguage();
if (location.protocol !== 'file:') void loadRelease();
