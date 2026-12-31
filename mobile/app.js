/* DeskBoost 手机伴侣 —— 纯原生 JavaScript，无第三方依赖，所有数据仅保存在本机 localStorage。 */
(() => {
  "use strict";

  // ------------------------------------------------------------------ 常量
  const STORAGE_KEYS = {
    checkup: "deskboost.phone.checkup.v1",
    checklist: "deskboost.phone.checklist.v1",
    history: "deskboost.phone.history.v1",
    platform: "deskboost.phone.platform.v1",
    installedHint: "deskboost.phone.installhint.v1",
  };

  const TABS = ["checkup", "checklist", "guide"];
  const PLATFORM_LABEL = { android: "Android", ios: "iPhone" };

  const CHECKLIST = {
    android: [
      { id: "wechat", title: "微信：清理存储空间里的缓存", tip: "我 → 设置 → 通用 → 存储空间 → 缓存清理。只清缓存，不会删除聊天记录。" },
      { id: "qq", title: "QQ：清理聊天缓存与临时文件", tip: "设置 → 通用 → 存储空间 → 清理缓存；聊天中的大视频可单独管理。" },
      { id: "gallery", title: "相册：删除截图、连拍和重复视频", tip: "先把重要照片备份到云端或电脑，再清理「截图」「最近删除」和重复项。" },
      { id: "appcache", title: "应用缓存：逐个清除大应用的缓存", tip: "设置 → 应用管理 → 选择占空间大的 App → 存储 → 清除缓存（不要点“清除数据”）。" },
      { id: "downloads", title: "下载目录：清理旧安装包和压缩包", tip: "文件管理 → 下载 / Download，删除已经装过的 APK、旧压缩包与过期文档。" },
      { id: "bigfiles", title: "大文件：按大小排查 500MB 以上的文件", tip: "文件管理 → 按大小排序，确认哪些视频、录屏或安装包已不再需要。" },
      { id: "uninstall", title: "卸载长期不用的 App 与快应用", tip: "长按不常用的 App 卸载；在应用商店/快应用中心清理不再使用的小程序。" },
      { id: "autostart", title: "后台自启：关掉不必要的自启动", tip: "设置 → 应用启动管理，保留微信、闹钟、输入法等必要应用即可。" },
      { id: "system", title: "运行系统自带的清理建议", tip: "设置 → 存储 → 清理建议，或使用厂商手机管家（华为/小米/OPPO/vivo 等）。" },
      { id: "restart", title: "重启手机，确认剩余空间 ≥ 10%", tip: "清理后重启一次，再回到设置查看存储占用是否下降。" },
    ],
    ios: [
      { id: "storage", title: "iPhone 储存空间：先看系统建议", tip: "设置 → 通用 → iPhone 储存空间，等待分析完成后逐条查看“建议”。" },
      { id: "offload", title: "开启「卸载未使用的 App」", tip: "设置 → App Store → 卸载未使用的 App。会保留文稿和数据，需要时重新下载即可。" },
      { id: "wechat", title: "微信：清理缓存与聊天大文件", tip: "微信 → 我 → 设置 → 通用 → 存储空间 → 缓存清理；聊天记录删除前请先备份。" },
      { id: "icloud", title: "开启「优化 iPhone 储存空间」", tip: "设置 → 照片 → 优化 iPhone 储存空间（iCloud 用户），原片存云端，本地保留压缩版本。" },
      { id: "duplicates", title: "删除重复照片、截图与连拍", tip: "照片 App → 相簿 → 重复项目/截图，合并重复项并删除不需要的截图。" },
      { id: "recent", title: "清空「最近删除」相簿", tip: "照片 → 最近删除 → 全部删除。否则删除的照片仍会占用空间最长 30 天。" },
      { id: "safari", title: "清理 Safari 历史记录与网站数据", tip: "设置 → Safari 浏览器 → 清除历史记录与网站数据。" },
      { id: "messages", title: "检查「信息」里的大型附件", tip: "设置 → 通用 → iPhone 储存空间 → 信息，查看并删除占空间大的视频和附件。" },
      { id: "offline", title: "删除离线视频、播客与旧游戏", tip: "设置 → 通用 → iPhone 储存空间，按大小排序逐个处理，卸载游戏前确认存档已同步。" },
      { id: "restart", title: "重启 iPhone，确认剩余空间 ≥ 10%", tip: "重启后回到 设置 → 通用 → iPhone 储存空间 复查。" },
    ],
  };

  const GUIDES = [
    {
      id: "wechat",
      icon: "💬",
      title: "微信 / QQ 专清",
      platforms: ["all"],
      summary: "只清缓存不删聊天记录，通常能腾出几个 GB。",
      steps: [
        "微信：我 → 设置 → 通用 → 存储空间，等待计算完成。",
        "点击「缓存」右侧的「去清理」——缓存只是缩略图和临时数据，不会删除聊天记录。",
        "下方「聊天记录管理」可按聊天对象、时间筛选大文件（视频、文件），删除前确认已备份。",
        "QQ：设置 → 通用 → 存储空间 → 清理缓存；「聊天文件」里可批量管理已接收的大文件。",
        "清理后回到微信存储空间页面，确认占用是否下降。",
      ],
      note: "不要使用第三方“一键清理微信”工具；删除聊天记录前请先备份到电脑。",
    },
    {
      id: "photos",
      icon: "🖼️",
      title: "相册与视频",
      platforms: ["all"],
      summary: "相册通常是手机最大的占用来源，先备份再清理。",
      steps: [
        "相册里查看「截图」「录屏」「连拍」相簿：这些最容易清理。",
        "Android 手机管家/相册一般提供「重复照片」「模糊照片」清理建议。",
        "iPhone：照片 → 相簿 → 重复项目 → 合并重复项。",
        "把重要照片备份到 iCloud / 品牌云 / 电脑后，再删除本地不再需要的大视频（4K 视频最占空间）。",
        "别忘了清空「最近删除 / 回收站」，否则空间不会立刻释放。",
      ],
      note: "清除相册前务必确认已备份！删除的个人照片无法通过 DeskBoost 恢复。",
    },
    {
      id: "cache",
      icon: "🧹",
      title: "应用缓存逐个清",
      platforms: ["all"],
      summary: "清除缓存 ≠ 清除数据，操作时看清按钮名称。",
      steps: [
        "Android：设置 → 应用管理 → 按“存储占用”排序，进入最大的几个 App（抖音、淘宝、浏览器、小红书等）。",
        "点击「存储」→「清除缓存」；不要误点「清除数据 / 清除存储空间」，否则会被退出登录。",
        "iPhone：iOS 没有统一的清缓存入口，通常在 App 内部设置里（如浏览器、短视频 App 的“清理缓存”）。",
        "浏览器：清理历史记录、站点数据与离线网页缓存。",
        "对长期不用的 App 直接卸载，比清缓存更彻底。",
      ],
      note: "正在使用的 App 缓存清理后首次打开会变慢，这是正常现象。",
    },
    {
      id: "downloads",
      icon: "📦",
      title: "下载目录与旧安装包",
      platforms: ["android"],
      summary: "APK、压缩包、重复下载的文件常被遗忘在下载目录。",
      steps: [
        "打开「文件管理」→「下载 / Download」。",
        "按大小排序，删除已经安装过的 APK 安装包。",
        "检查微信/QQ 自动保存的图片、视频文件夹（如 Tencent / MicroMsg 目录）——优先在 App 内清理，避免误删数据。",
        "删除已经解压或不再需要的 zip / rar / 7z 压缩包。",
      ],
      note: "不认识的 .db、.bak、.xml 等文件不要删除，可能是 App 数据或系统文件。",
    },
    {
      id: "background",
      icon: "🔋",
      title: "后台自启与通知",
      platforms: ["android"],
      summary: "减少无谓的自启动，省电也减少后台缓存。",
      steps: [
        "设置 → 应用启动管理（不同品牌名称略有差异：自启动管理 / 后台运行管理）。",
        "只保留微信、输入法、闹钟等必要应用的自启动权限。",
        "关闭购物、资讯、短视频类应用的后台自启与关联启动。",
        "在通知管理中关闭营销类通知，减少后台唤醒。",
      ],
      note: "不要关闭微信、闹钟、家人守护类应用，以免漏接消息或闹钟不响。",
    },
    {
      id: "ios-storage",
      icon: "🍎",
      title: "iPhone 储存空间与建议",
      platforms: ["ios"],
      summary: "先看系统自带的储存建议，再针对性清理。",
      steps: [
        "设置 → 通用 → iPhone 储存空间，查看顶部的占用条与「建议」。",
        "开启「卸载未使用的 App」：释放 App 本体但保留个人数据。",
        "「查看所有 App」按大小排序，优先处理占用最大的前 3 个。",
        "检查「信息」中的大型附件、「播客」中的离线内容、「电视/视频」中的已下载视频。",
        "清理完成后重启 iPhone。",
      ],
      note: "如果储存空间已满到无法打开App，可先删除几个大视频或卸载未用App应急。",
    },
    {
      id: "icloud",
      icon: "☁️",
      title: "iCloud 照片优化",
      platforms: ["ios"],
      summary: "把原片放云端，本地只留缩略图。",
      steps: [
        "设置 → 照片，开启「iCloud 照片」。",
        "勾选「优化 iPhone 储存空间」：本地保留适合屏幕尺寸的版本，原片存 iCloud。",
        "注意 iCloud 免费空间仅 5GB，空间不足时会停止同步，需要清理 iCloud 备份或升级方案。",
        "确认照片已完整上传后，再删除本地的大视频。",
      ],
      note: "关闭 iCloud 照片同步前，请先选择“下载原件并保留”以免丢失照片。",
    },
    {
      id: "safari",
      icon: "🧭",
      title: "Safari 与网站数据",
      platforms: ["ios"],
      summary: "清除浏览器缓存、历史记录与离线网站数据。",
      steps: [
        "设置 → Safari 浏览器 → 清除历史记录与网站数据。",
        "设置 → Safari 浏览器 → 高级 → 网站数据，查看占用较大的网站并移除。",
        "如果有离线阅读列表或下载的文件，在「下载」中删除不需要的项目。",
      ],
      note: "清除网站数据后，网站登录状态会退出，请确保记得重要账号密码。",
    },
    {
      id: "restart",
      icon: "🔄",
      title: "收尾：重启并复查",
      platforms: ["all"],
      summary: "让系统重新统计空间，确认清理效果。",
      steps: [
        "完成各项清理后重启手机。",
        "回到系统存储设置，确认剩余空间是否 ≥ 10%，目标建议 ≥ 15%。",
        "回到 DeskBoost 手机伴侣，把新的数字填进「体检」并保存记录。",
        "把剩余的待办加入「清理清单」，下次继续。",
      ],
      note: "如果剩余空间仍低于 5%，优先删除大视频或卸载不常用的游戏。",
    },
  ];

  // ------------------------------------------------------------------ 工具函数
  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

  function round1(n) {
    return Math.round(n * 10) / 10;
  }

  function fmtGb(n) {
    if (!Number.isFinite(n)) return "0 GB";
    const rounded = round1(n);
    return `${Number.isInteger(rounded) ? rounded : rounded.toFixed(1)} GB`;
  }

  function fmtReclaim(n) {
    if (n >= 100) return String(Math.round(n));
    return n.toFixed(1);
  }

  function readJSON(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      if (!raw) return fallback;
      const parsed = JSON.parse(raw);
      return parsed == null ? fallback : parsed;
    } catch (err) {
      return fallback;
    }
  }

  function writeJSON(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch (err) {
      return false;
    }
  }

  function readString(key, fallback) {
    try {
      return localStorage.getItem(key) || fallback;
    } catch (err) {
      return fallback;
    }
  }

  function writeString(key, value) {
    try {
      localStorage.setItem(key, value);
    } catch (err) {
      /* 隐私模式下可能不可用，忽略 */
    }
  }

  function detectPlatform() {
    const saved = readString(STORAGE_KEYS.platform, "");
    if (saved === "android" || saved === "ios") return saved;
    const ua = navigator.userAgent || "";
    const isIOS = /iPhone|iPad|iPod/i.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    return isIOS ? "ios" : "android";
  }

  function isStandalone() {
    return window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
  }

  let toastTimer = null;
  function showToast(message) {
    const el = $("#toast");
    if (!el) return;
    el.textContent = message;
    el.classList.add("is-show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("is-show"), 2600);
  }

  // ------------------------------------------------------------------ 状态
  const state = {
    platform: detectPlatform(),
    total: 128,
    free: 24,
    cats: { photos: 42, social: 20, apps: 16 },
    checks: readJSON(STORAGE_KEYS.checklist, {}),
    history: readJSON(STORAGE_KEYS.history, []),
    activeTab: "checkup",
  };

  if (!state.checks || typeof state.checks !== "object") state.checks = {};
  for (const p of ["android", "ios"]) {
    if (!state.checks[p] || typeof state.checks[p] !== "object") state.checks[p] = {};
  }
  if (!Array.isArray(state.history)) state.history = [];

  // 恢复上次体检输入
  const savedCheckup = readJSON(STORAGE_KEYS.checkup, null);
  if (savedCheckup && Number.isFinite(savedCheckup.total) && Number.isFinite(savedCheckup.free)) {
    state.total = clamp(savedCheckup.total, 8, 4096);
    state.free = clamp(savedCheckup.free, 0, state.total);
    if (savedCheckup.cats && typeof savedCheckup.cats === "object") {
      for (const key of ["photos", "social", "apps"]) {
        const value = Number(savedCheckup.cats[key]);
        if (Number.isFinite(value) && value >= 0) state.cats[key] = value;
      }
    }
  }

  function saveCheckup() {
    writeJSON(STORAGE_KEYS.checkup, {
      total: state.total,
      free: state.free,
      cats: state.cats,
    });
  }

  // ------------------------------------------------------------------ 计算
  function calc() {
    const total = Math.max(8, Number.isFinite(state.total) ? state.total : 0);
    const free = clamp(Number.isFinite(state.free) ? state.free : 0, 0, total);
    const used = Math.max(0, total - free);
    const photos = clamp(state.cats.photos, 0, used);
    const social = clamp(state.cats.social, 0, used);
    const apps = clamp(state.cats.apps, 0, used);
    const other = Math.max(0, used - photos - social - apps);
    const usedPercent = clamp((used / total) * 100, 0, 100);
    const freePercent = clamp((free / total) * 100, 0, 100);
    const reclaimRaw = photos * 0.06 + social * 0.15 + apps * 0.35;
    const reclaim = round1(clamp(reclaimRaw, 0, used));
    return { total, free, used, photos, social, apps, other, usedPercent, freePercent, reclaim };
  }

  /** 保证三类占用之和不超过已用空间 */
  function clampCats() {
    const c = calc();
    state.cats.photos = Math.round(c.photos);
    state.cats.social = Math.round(c.social);
    state.cats.apps = Math.round(c.apps);
    const usedFloor = Math.floor(c.used + 1e-9);
    let sum = state.cats.photos + state.cats.social + state.cats.apps;
    if (sum > usedFloor) {
      const scale = usedFloor / sum;
      state.cats.photos = Math.floor(state.cats.photos * scale);
      state.cats.social = Math.floor(state.cats.social * scale);
      state.cats.apps = Math.floor(state.cats.apps * scale);
      sum = state.cats.photos + state.cats.social + state.cats.apps;
      // 把取整剩下的零头还给最大的类别
      let remainder = usedFloor - sum;
      if (remainder > 0) {
        const entries = ["photos", "social", "apps"].sort((a, b) => state.cats[b] - state.cats[a]);
        let i = 0;
        while (remainder > 0) {
          state.cats[entries[i % 3]] += 1;
          remainder -= 1;
          i += 1;
        }
      }
    }
  }

  // ------------------------------------------------------------------ 渲染：体检
  function updateCapacityInputs() {
    const totalInput = $("#totalInput");
    const freeInput = $("#freeInput");
    const c = calc();
    if (document.activeElement !== totalInput) totalInput.value = String(c.total);
    if (document.activeElement !== freeInput) freeInput.value = String(c.free);
    totalInput.max = "4096";
    freeInput.max = String(c.total);
  }

  function updateSliders(c) {
    const max = Math.max(0, Math.floor(c.used));
    const ids = { photos: "#rangePhotos", social: "#rangeSocial", apps: "#rangeApps" };
    for (const key of Object.keys(ids)) {
      const el = $(ids[key]);
      el.max = String(max);
      el.value = String(Math.min(state.cats[key], max));
    }
    $("#valPhotos").textContent = fmtGb(c.photos);
    $("#valSocial").textContent = fmtGb(c.social);
    $("#valApps").textContent = fmtGb(c.apps);
  }

  function buildRecommendations(c) {
    const recs = [];
    if (c.used <= 0) {
      return [{ level: "low", label: "提示", text: "已用空间为 0，请检查总容量与剩余空间是否填写正确。", guide: "restart" }];
    }
    const socialThreshold = Math.max(5, c.used * 0.12);
    const otherThreshold = Math.max(15, c.used * 0.3);

    if (c.freePercent < 10) {
      recs.push({
        level: "high",
        label: "优先",
        text: `剩余空间仅 ${c.freePercent.toFixed(0)}%（${fmtGb(c.free)}），已经偏紧张：先清微信/QQ 缓存和相册重复视频，通常最快见效。`,
        guide: "wechat",
      });
    }
    if (c.photos >= 10) {
      recs.push({
        level: "mid",
        label: "建议",
        text: `相册与视频占用 ${fmtGb(c.photos)}：清理截图、连拍与重复视频；备份后可删除不需要的本地原片。`,
        guide: "photos",
      });
    }
    if (c.social >= socialThreshold) {
      recs.push({
        level: "mid",
        label: "建议",
        text: `社交应用占用 ${fmtGb(c.social)}：微信「存储空间 → 缓存」可以安全清理，不会删除聊天记录。`,
        guide: "wechat",
      });
    }
    if (c.apps >= 8) {
      recs.push({
        level: "mid",
        label: "建议",
        text: `应用与缓存占用 ${fmtGb(c.apps)}：逐个清除缓存（别点“清除数据”），大约能回收 ${fmtGb(c.apps * 0.35)}。`,
        guide: "cache",
      });
    }
    if (c.other >= otherThreshold) {
      recs.push({
        level: "low",
        label: "可选",
        text: `系统与其他占用 ${fmtGb(c.other)}：检查「下载」目录里的旧安装包、压缩包和超大视频。`,
        guide: state.platform === "ios" ? "ios-storage" : "downloads",
      });
    }
    if (recs.length < 2) {
      recs.push({
        level: "low",
        label: "日常",
        text: "按清理清单逐项检查一遍；清理后重启手机，让系统重新统计空间。",
        guide: "restart",
      });
    }
    return recs.slice(0, 4);
  }

  function renderRecommendations(c) {
    const box = $("#recList");
    box.innerHTML = buildRecommendations(c)
      .map(
        (rec) => `
        <div class="rec-item">
          <span class="rec-badge ${rec.level}">${rec.label}</span>
          <div class="rec-body"><p>${rec.text}</p></div>
          <button type="button" class="rec-link" data-guide="${rec.guide}">看攻略</button>
        </div>`
      )
      .join("");
  }

  function renderCheckup() {
    const c = calc();
    updateCapacityInputs();
    updateSliders(c);

    // 环形图
    const ring = $("#usageRing");
    const usedPct = Math.round(c.usedPercent);
    ring.style.setProperty("--used", `${c.usedPercent.toFixed(1)}%`);
    ring.classList.toggle("is-tight", c.freePercent < 10);
    $("#ringPercent").textContent = `${usedPct}%`;
    ring.setAttribute("aria-label", `已使用 ${usedPct}%`);

    // 堆叠条
    const pct = (v) => `${((v / c.total) * 100).toFixed(2)}%`;
    $("#segPhotos").style.width = pct(c.photos);
    $("#segSocial").style.width = pct(c.social);
    $("#segApps").style.width = pct(c.apps);
    $("#segOther").style.width = pct(c.other);
    $("#segFree").style.width = pct(c.free);

    // 图例
    $("#legendPhotos").textContent = fmtGb(c.photos);
    $("#legendSocial").textContent = fmtGb(c.social);
    $("#legendApps").textContent = fmtGb(c.apps);
    $("#legendOther").textContent = fmtGb(c.other);
    $("#legendFree").textContent = fmtGb(c.free);

    // 结果
    $("#reclaimNumber").textContent = fmtReclaim(c.reclaim);
    const shareOfUsed = c.used > 0 ? Math.round((c.reclaim / c.used) * 100) : 0;
    $("#reclaimNote").textContent =
      c.used > 0
        ? `按「相册 6% + 社交 15% + 应用缓存 35%」的经验比例估算，约占已用空间的 ${shareOfUsed}%。实际可清理量取决于各 App 的真实缓存，请以手机系统显示为准。`
        : "请先填写有效的总容量与剩余空间。";

    // 顶部提示
    const alertEl = $("#inputAlert");
    alertEl.className = "inline-alert";
    if (c.used <= 0) {
      alertEl.textContent = "已用空间为 0：请确认总容量与剩余空间是否填写正确。";
      alertEl.hidden = false;
    } else if (c.freePercent < 10) {
      alertEl.classList.add("is-warn");
      alertEl.textContent = `注意：剩余空间仅 ${c.freePercent.toFixed(0)}%，建议优先完成下方的高优先级建议。`;
      alertEl.hidden = false;
    } else {
      alertEl.hidden = true;
    }

    renderRecommendations(c);
    renderPlatformLabels();
  }

  function renderPlatformLabels() {
    const isIOS = state.platform === "ios";
    const name = PLATFORM_LABEL[state.platform];
    $("#platformHint").textContent = isIOS ? "iPhone 模式 · 以系统储存空间为准" : "Android 模式 · 以系统设置与手机管家为准";
    $("#checklistPlatformChip").textContent = name;
    $("#guidePlatformChip").textContent = name;
    $$(".platform-btn").forEach((btn) => {
      btn.setAttribute("aria-pressed", String(btn.dataset.platform === state.platform));
    });
    const guideText =
      state.platform === "ios"
        ? "iPhone Safari：点底部「分享」按钮 →「添加到主屏幕」。安装后全屏显示、离线可用。"
        : "Android Chrome：点右上角菜单 →「安装应用 / 添加到主屏幕」。安装后可离线使用，像普通 App 一样打开。";
    const el = $("#installGuideText");
    if (el) el.textContent = guideText;
  }

  // ------------------------------------------------------------------ 渲染：清单
  function renderChecklist() {
    const tasks = CHECKLIST[state.platform];
    const checks = state.checks[state.platform];
    const box = $("#checklist");
    box.innerHTML = tasks
      .map((task) => {
        const checked = Boolean(checks[task.id]);
        return `
        <label class="check-item" for="task-${state.platform}-${task.id}">
          <input type="checkbox" id="task-${state.platform}-${task.id}" data-task="${task.id}" ${checked ? "checked" : ""}>
          <span class="check-box" aria-hidden="true">
            <svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>
          </span>
          <span class="check-content">
            <span class="check-title">${task.title}</span>
            <span class="check-tip">${task.tip}</span>
          </span>
        </label>`;
      })
      .join("");
    updateProgress();
  }

  function updateProgress() {
    const tasks = CHECKLIST[state.platform];
    const checks = state.checks[state.platform];
    const done = tasks.filter((task) => checks[task.id]).length;
    const percent = tasks.length ? Math.round((done / tasks.length) * 100) : 0;
    $("#progressText").textContent = `${done} / ${tasks.length}`;
    $("#progressFill").style.width = `${percent}%`;
    $("#progressBar").setAttribute("aria-valuenow", String(percent));
  }

  function onChecklistChange(event) {
    const input = event.target.closest("input[data-task]");
    if (!input) return;
    const id = input.dataset.task;
    const checks = state.checks[state.platform];
    if (input.checked) checks[id] = true;
    else delete checks[id];
    writeJSON(STORAGE_KEYS.checklist, state.checks);
    updateProgress();
    if (input.checked) {
      const tasks = CHECKLIST[state.platform];
      const checksNow = state.checks[state.platform];
      if (tasks.every((task) => checksNow[task.id])) showToast("本平台清单全部完成，记得重启手机复查空间 🎉");
    }
  }

  // ------------------------------------------------------------------ 渲染：攻略
  function renderGuides() {
    const list = GUIDES.filter((g) => g.platforms.includes("all") || g.platforms.includes(state.platform));
    const box = $("#guideList");
    box.innerHTML = list
      .map((g) => {
        const tag = g.platforms.includes("all") ? "通用" : g.platforms.includes("ios") ? "iPhone" : "Android";
        return `
        <details class="guide-item" id="guide-${g.id}">
          <summary>
            <span class="guide-icon" aria-hidden="true">${g.icon}</span>
            <span class="guide-title-wrap">
              <span class="guide-title">${g.title}<span class="guide-tag">${tag}</span></span>
              <span class="guide-summary-text">${g.summary}</span>
            </span>
            <svg class="guide-chevron" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
          </summary>
          <div class="guide-body">
            <ol>${g.steps.map((step) => `<li>${step}</li>`).join("")}</ol>
            ${g.note ? `<p class="guide-note">⚠️ ${g.note}</p>` : ""}
          </div>
        </details>`;
      })
      .join("");
  }

  function openGuide(id) {
    switchTab("guide");
    const item = document.getElementById(`guide-${id}`);
    if (item) {
      item.open = true;
      setTimeout(() => item.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
    } else {
      // 兜底：如果该攻略不在当前平台，切到通用回归条目
      showToast("请在攻略页查看对应平台的清理方法");
    }
  }

  // ------------------------------------------------------------------ 渲染：历史记录
  function renderHistory() {
    const listEl = $("#historyList");
    const emptyEl = $("#historyEmpty");
    if (!state.history.length) {
      listEl.innerHTML = "";
      emptyEl.hidden = false;
      return;
    }
    emptyEl.hidden = true;
    listEl.innerHTML = state.history
      .slice(0, 8)
      .map((item) => {
        const date = new Date(item.date);
        const dateText = Number.isNaN(date.getTime())
          ? ""
          : `${date.getMonth() + 1}月${date.getDate()}日 ${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`;
        const platform = item.platform === "ios" ? "iPhone" : "Android";
        return `<li class="history-item">
          <span class="hist-date">${dateText}</span>
          <span class="hist-tag">${platform}</span>
          <span>已用 ${Math.round(item.usedPercent)}%</span>
          <span class="hist-num">≈${item.reclaim} GB</span>
        </li>`;
      })
      .join("");
  }

  function saveHistoryRecord() {
    const c = calc();
    if (c.used <= 0) {
      showToast("请先填写有效的容量与剩余空间");
      return;
    }
    const record = {
      date: new Date().toISOString(),
      platform: state.platform,
      total: round1(c.total),
      free: round1(c.free),
      used: round1(c.used),
      usedPercent: Math.round(c.usedPercent),
      reclaim: round1(c.reclaim),
    };
    state.history.unshift(record);
    state.history = state.history.slice(0, 12);
    if (writeJSON(STORAGE_KEYS.history, state.history)) {
      renderHistory();
      showToast("已保存本次体检记录");
    } else {
      showToast("当前浏览器禁用了本地存储，无法保存");
    }
  }

  function buildReportText() {
    const c = calc();
    const tasks = CHECKLIST[state.platform];
    const checks = state.checks[state.platform];
    const done = tasks.filter((task) => checks[task.id]).length;
    const now = new Date();
    const time = `${now.getFullYear()}/${now.getMonth() + 1}/${now.getDate()} ${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
    return [
      "DeskBoost 手机存储体检报告",
      `时间：${time}`,
      `设备：${PLATFORM_LABEL[state.platform]}`,
      `总容量 ${fmtGb(c.total)}｜已用 ${fmtGb(c.used)}（${Math.round(c.usedPercent)}%）｜剩余 ${fmtGb(c.free)}`,
      `占用拆分：相册与视频 ${fmtGb(c.photos)}｜社交应用 ${fmtGb(c.social)}｜应用与缓存 ${fmtGb(c.apps)}｜系统与其他 ${fmtGb(c.other)}`,
      `预计可优化：约 ${fmtReclaim(c.reclaim)} GB（经验估算，以手机系统显示为准）`,
      `清理清单进度：${done}/${tasks.length}`,
      "由 DeskBoost 手机伴侣生成（本机计算，未上传任何数据）",
    ].join("\n");
  }

  async function copyReport() {
    const text = buildReportText();
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
        showToast("体检报告已复制到剪贴板");
        return;
      }
    } catch (err) {
      /* 继续使用降级方案 */
    }
    try {
      const area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.top = "-1000px";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      const ok = document.execCommand("copy");
      document.body.removeChild(area);
      showToast(ok ? "体检报告已复制到剪贴板" : "复制失败，请手动记录数字");
    } catch (err) {
      showToast("复制失败，请手动记录数字");
    }
  }

  // ------------------------------------------------------------------ Tab 切换
  function switchTab(tab, options = {}) {
    if (!TABS.includes(tab)) tab = "checkup";
    state.activeTab = tab;
    TABS.forEach((name) => {
      const panel = document.getElementById(`panel-${name}`);
      if (panel) panel.hidden = name !== tab;
    });
    $$(".tab-btn").forEach((btn) => {
      const active = btn.dataset.tab === tab;
      btn.classList.toggle("is-active", active);
      if (active) btn.setAttribute("aria-current", "page");
      else btn.removeAttribute("aria-current");
    });
    if (options.updateHash !== false) {
      try {
        history.replaceState(null, "", `#${tab}`);
      } catch (err) {
        /* file:// 等环境忽略 */
      }
    }
    if (options.scroll !== false) window.scrollTo({ top: 0, behavior: "smooth" });
  }

  // ------------------------------------------------------------------ 事件绑定
  function bindEvents() {
    // 底部 Tab
    $$(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    // 推荐里的“看攻略”
    $("#recList").addEventListener("click", (event) => {
      const btn = event.target.closest("[data-guide]");
      if (btn) openGuide(btn.dataset.guide);
    });

    // 平台切换
    $$(".platform-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const next = btn.dataset.platform;
        if (next === state.platform) return;
        state.platform = next;
        writeString(STORAGE_KEYS.platform, next);
        renderPlatformLabels();
        renderChecklist();
        renderGuides();
        renderCheckup();
      });
    });

    // 容量输入
    const onCapacityInput = () => {
      const totalRaw = parseFloat($("#totalInput").value);
      const freeRaw = parseFloat($("#freeInput").value);
      if (Number.isFinite(totalRaw)) state.total = clamp(totalRaw, 8, 4096);
      if (Number.isFinite(freeRaw)) state.free = clamp(freeRaw, 0, state.total);
      if (state.free > state.total) state.free = state.total;
      clampCats();
      saveCheckup();
      renderCheckup();
    };
    $("#totalInput").addEventListener("input", onCapacityInput);
    $("#freeInput").addEventListener("input", onCapacityInput);
    $("#totalInput").addEventListener("blur", () => {
      if (!Number.isFinite(parseFloat($("#totalInput").value))) state.total = 128;
      clampCats();
      saveCheckup();
      renderCheckup();
    });
    $("#freeInput").addEventListener("blur", () => {
      if (!Number.isFinite(parseFloat($("#freeInput").value))) state.free = 0;
      state.free = clamp(state.free, 0, state.total);
      clampCats();
      saveCheckup();
      renderCheckup();
    });

    // 滑块
    const sliderMap = { rangePhotos: "photos", rangeSocial: "social", rangeApps: "apps" };
    for (const [id, key] of Object.entries(sliderMap)) {
      $(`#${id}`).addEventListener("input", (event) => {
        const c = calc();
        const usedFloor = Math.max(0, Math.floor(c.used));
        const value = clamp(parseFloat(event.target.value) || 0, 0, usedFloor);
        const others = ["photos", "social", "apps"].filter((k) => k !== key).reduce((sum, k) => sum + state.cats[k], 0);
        state.cats[key] = clamp(value, 0, Math.max(0, usedFloor - others));
        saveCheckup();
        renderCheckup();
      });
    }

    // 体检操作
    $("#saveRecordBtn").addEventListener("click", saveHistoryRecord);
    $("#copyReportBtn").addEventListener("click", copyReport);
    $("#clearHistoryBtn").addEventListener("click", () => {
      if (!state.history.length) {
        showToast("还没有历史记录");
        return;
      }
      if (window.confirm("确定清空所有体检历史记录吗？此操作不可恢复。")) {
        state.history = [];
        writeJSON(STORAGE_KEYS.history, state.history);
        renderHistory();
        showToast("历史记录已清空");
      }
    });

    // 清单
    $("#checklist").addEventListener("change", onChecklistChange);
    $("#resetChecklistBtn").addEventListener("click", () => {
      if (window.confirm(`确定重置「${PLATFORM_LABEL[state.platform]}」清理清单的勾选状态吗？`)) {
        state.checks[state.platform] = {};
        writeJSON(STORAGE_KEYS.checklist, state.checks);
        renderChecklist();
        showToast("清单已重置");
      }
    });
    $("#goGuideBtn").addEventListener("click", () => switchTab("guide"));

    // Hash 导航
    window.addEventListener("hashchange", () => {
      const tab = location.hash.replace("#", "");
      if (TABS.includes(tab) && tab !== state.activeTab) switchTab(tab, { updateHash: false });
    });
  }

  // ------------------------------------------------------------------ PWA 安装 & Service Worker
  function setupPWA() {
    let deferredPrompt = null;
    const installBtn = $("#installBtn");
    window.addEventListener("beforeinstallprompt", (event) => {
      event.preventDefault();
      deferredPrompt = event;
      if (installBtn) installBtn.hidden = false;
    });
    if (installBtn) {
      installBtn.addEventListener("click", async () => {
        if (!deferredPrompt) {
          showToast("请使用浏览器菜单「安装应用 / 添加到主屏幕」");
          return;
        }
        deferredPrompt.prompt();
        try {
          const choice = await deferredPrompt.userChoice;
          showToast(choice.outcome === "accepted" ? "正在安装 DeskBoost…" : "已取消安装");
        } catch (err) {
          /* ignore */
        }
        deferredPrompt = null;
        installBtn.hidden = true;
      });
    }
    window.addEventListener("appinstalled", () => {
      if (installBtn) installBtn.hidden = true;
      showToast("DeskBoost 已安装到主屏幕");
    });

    const canRegister =
      "serviceWorker" in navigator &&
      (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1" || location.hostname === "[::1]");
    if (canRegister) {
      window.addEventListener("load", () => {
        navigator.serviceWorker.register("./sw.js").catch(() => {
          /* 离线缓存注册失败不影响核心功能 */
        });
      });
    }
  }

  // ------------------------------------------------------------------ 启动
  function init() {
    bindEvents();
    clampCats();
    renderPlatformLabels();
    renderCheckup();
    renderChecklist();
    renderGuides();
    renderHistory();
    setupPWA();

    const initialTab = location.hash.replace("#", "");
    switchTab(TABS.includes(initialTab) ? initialTab : "checkup", { updateHash: false, scroll: false });

    if (isStandalone()) {
      const card = $("#installCard");
      if (card) card.hidden = true;
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
