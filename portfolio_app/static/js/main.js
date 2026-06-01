const { createApp } = Vue;

const RESUME_FIELDS = [
  "name",
  "title",
  "email",
  "location",
  "availability",
  "intent_title",
  "intent_season",
  "intent_summary",
  "intent_details",
  "profile_title",
  "profile_details",
  "edu_school",
  "edu_time",
  "edu_title",
  "edu_details",
  "skill_core",
  "skill_ai"
];

const RESUME_FIELD_ALIASES = {
  intent_desc: "intent_summary",
  intent_description: "intent_summary",
  intent_subtitle: "intent_summary",
  intent_detail: "intent_details",
  intent_points: "intent_details",
  profile_summary: "profile_title",
  profile_subtitle: "profile_title",
  profile_info: "profile_details",
  personal_details: "profile_details",
  education_school: "edu_school",
  education_time: "edu_time",
  education_title: "edu_title",
  education_details: "edu_details",
  edu_major: "edu_school",
  edu_desc: "edu_details",
  core_skills: "skill_core",
  skills_core: "skill_core",
  skills: "skill_core",
  ai_skills: "skill_ai",
  skills_ai: "skill_ai",
  email_address: "email",
  city: "location",
  arrive_time: "availability",
  arrival: "availability"
};

const CHAT_WELCOME_FALLBACK = Object.freeze({
  title: "阿桦知识助手",
  meta: "个人开发者 / AIGC 架构 / 业务导向",
  text: "可以直接问我阿桦的技术栈、代表项目、业务经历、求职方向，或者让我把这些信息整理成自我介绍、项目亮点和面试回答。",
  highlights: [
    "核心方向：Python 全栈、FastAPI、LangChain、RAG、LLM 应用落地",
    "代表项目：DeepAudit_Pro、OOP 教育管理系统、个人作品集与 RAG 助手",
    "业务视角：做过高压客服闭环和校园创业，理解用户痛点、转化与交付",
    "求职定位：广州 AIGC 应用开发 / Python 后端 AI 方向"
  ],
  badges: ["Python 全栈", "FastAPI", "RAG", "广州求职"],
  suggestions: [
    "阿桦最适合什么样的 AIGC / Python 岗位？",
    "DeepAudit_Pro 的技术亮点和业务价值是什么？",
    "为什么他强调手写核心逻辑和 Code Review？",
    "帮我把阿桦整理成一段 30 秒自我介绍"
  ]
});

function createWelcomeChatMessage(overrides = {}) {
  const source = overrides && typeof overrides === "object" ? overrides : {};
  const fallback = CHAT_WELCOME_FALLBACK;

  return {
    role: "assistant",
    variant: "welcome",
    title: String(source.title || fallback.title).trim(),
    meta: String(source.meta || fallback.meta).trim(),
    text: String(source.text || fallback.text).trim(),
    highlights: Array.isArray(source.highlights) && source.highlights.length > 0
      ? source.highlights.slice(0, 4)
      : fallback.highlights.slice(),
    badges: Array.isArray(source.badges) && source.badges.length > 0
      ? source.badges.slice(0, 6)
      : fallback.badges.slice(),
    suggestions: Array.isArray(source.suggestions) && source.suggestions.length > 0
      ? source.suggestions.slice(0, 4)
      : fallback.suggestions.slice()
  };
}

function createPendingAssistantChatMessage() {
  return {
    role: "assistant",
    text: "",
    pending: true,
    meta: "正在结合阿桦的项目、技术栈与业务经历整理回答..."
  };
}

createApp({
  data() {
    return {
      navItems: [
        { id: "about", label: "关于我" },
        { id: "stack", label: "技术栈" },
        { id: "projects", label: "项目作品" },
        { id: "timeline", label: "成长轨迹" },
        { id: "contact", label: "联系我" }
      ],
      hero: {},
      heroImageFailed: false,
      resume: {},
      blocks: {},
      stackCards: [],
      projects: [],
      timeline: [],
      businessInsights: [],
      aigcNotes: [],
      connectItems: [],
      loadError: "",
      messageForm: {
        name: "",
        email: "",
        content: ""
      },
      messageSubmitting: false,
      mobileMenuOpen: false,
      navScrolled: false,
      heroEntered: false,
      revealObserver: null,
      toastMessage: "",
      toastVisible: false,
      toastTimer: null,
      isMobile: false,
      viewportWidth: 1200,
      projectLayoutMode: "carousel",
      canScrollProjectLeft: false,
      canScrollProjectRight: false,
      projectCarouselTrackEl: null,
      projectCarouselAnimationFrame: null,
      canScrollStackLeft: false,
      canScrollStackRight: false,
      stackCarouselTrackEl: null,
      stackCarouselAnimationFrame: null,
      stackCarouselViewportWidth: 0,
      chatOpen: false,
      chatInput: "",
      chatSending: false,
      chatMessages: [createWelcomeChatMessage()],
      aigcNotesExpanded: {},
      timelineExpanded: {},
      resumeOpen: false,
      pageOverflowCache: ""
    };
  },
  computed: {
    displayHero() {
      return {
        nav_brand: "Hi, I'm Howie",
        heading: "Hi, I'm Howie.",
        subtitle: "数据技术底蕴 | AIGC 实战开发者",
        intro_line_1: "深耕真实业务场景，重视用户体验与工程质量。",
        intro_line_2: "把 AI 能力做成可运行、可维护、可交付的产品。",
        avatar_text: "H",
        avatar_image_url: "",
        avatar_image_alt: "个人头像",
        quote_text: "Build what users need, then scale it.",
        ...this.hero
      };
    },
    heroAvatarSrc() {
      if (this.heroImageFailed) {
        return "/static/images/logo-3d.jpg";
      }
      const configured = String(this.displayHero.avatar_image_url || "").trim();
      if (configured) {
        return configured;
      }
      return "/static/images/logo-3d.jpg";
    },
    displayResume() {
      const defaults = {
        name: "阿桦",
        title: "AIGC 应用开发实习生 / 数据与后端开发",
        email: "hiring-contact@example.com",
        location: "广州 / 可远程协作",
        availability: "尽快到岗 / 可长期实习",
        intent_title: "AIGC 应用开发实习生",
        intent_season: "2026 春招",
        intent_summary: "聚焦 AI 应用落地、后端工程与数据系统建设",
        intent_details: "希望参与真实业务场景中的 AI 应用建设，关注稳定性、可维护性与交付效率。",
        profile_title: "兼顾工程质量与业务理解的开发者",
        profile_details: "邮箱：hiring-contact@example.com\n关注真实需求、系统稳定性与可落地的产品设计。",
        edu_school: "广东机电职业技术学院 / 大数据技术专业",
        edu_time: "2023 - 2026",
        edu_title: "在读 / 预计 2026 年实习",
        edu_details:
          "系统学习 Python、数据结构、面向对象与数据工程基础，持续将 AIGC 能力落到真实项目中。",
        skill_core: "Python, FastAPI, Prompt Engineering, Vue 3, Tailwind CSS",
        skill_ai: "LangChain, RAG, SQLite, Git, 数据工程"
      };
      const merged = this.normalizeResumePayload(this.resume, defaults);

      if (!String(merged.profile_details || "").trim()) {
        const lines = [];
        if (merged.email) {
          lines.push(`邮箱：${merged.email}`);
        }
        lines.push("关注真实需求、系统稳定性与可落地的产品设计。");
        merged.profile_details = lines.join("\n");
      }
      return merged;
    },
    displayBlocks() {
      const defaults = {
        code_title: "纯异步\n流式架构",
        code_desc:
          "在 DeepAudit_Pro 中，使用 FastAPI + SSE + RAG 组织复杂审计流程，把大模型能力稳定接入真实业务链路。",
        code_snippet:
          '@app.post("/api/v1/audit/stream")\n' +
          "async def stream_audit_report(query: str):\n" +
          "    # 1. 使用 RAG 检索补足业务上下文\n" +
          "    context = await rag_engine.asearch(query, top_k=5)\n\n" +
          "    # 2. 注入业务规则与约束\n" +
          "    prompt = inject_business_context(context)\n\n" +
          "    # 3. 通过 SSE 流式返回生成结果\n" +
          "    return EventSourceResponse(llm.astream(prompt))",
        manifesto_line1: "处理了足够多的真实用户问题后，我更相信",
        manifesto_line2: "AI 不该只是炫技演示，而要成为可靠工具。",
        manifesto_highlight: "同理心驱动的工程落地",
        manifesto_body:
          "DeepAudit_Pro 的核心不是堆砌模型名词，而是围绕真实业务痛点设计可解释、可维护、可迭代的 AI 系统。"
      };
      const source = this.blocks && typeof this.blocks === "object" ? this.blocks : {};
      return {
        ...defaults,
        ...source
      };
    },
    displayCodeTitleLines() {
      const raw = String(this.displayBlocks.code_title || "").replace(/\r/g, "").trim();
      if (!raw) {
        return {
          line1: "纯异步",
          line2: "流式架构"
        };
      }

      const lines = raw
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean);
      if (lines.length >= 2) {
        return {
          line1: lines[0],
          line2: lines.slice(1).join("\n")
        };
      }

      const sentenceIdx = raw.indexOf("閵?");
      if (sentenceIdx > 0 && sentenceIdx < raw.length - 1) {
        return {
          line1: raw.slice(0, sentenceIdx + 1).trim(),
          line2: raw.slice(sentenceIdx + 1).trim()
        };
      }

      const midpoint = Math.ceil(raw.length / 2);
      return {
        line1: raw.slice(0, midpoint).trim(),
        line2: raw.slice(midpoint).trim()
      };
    },
    resumeIntentDetails() {
      const lines = this.splitLines(this.displayResume.intent_details || "");
      return lines.length > 0 ? lines : [this.displayResume.availability || "到岗时间与实习周期可沟通。"];
    },
    resumeProfileDetails() {
      const lines = this.splitLines(this.displayResume.profile_details || "");
      return lines.length > 0 ? lines : [`闁喚顔堥敍?{this.displayResume.email || "hiring-contact@example.com"}`];
    },
    resumeEduDetails() {
      const lines = this.splitLines(this.displayResume.edu_details || "");
      return lines.length > 0 ? lines : ["教育背景与课程内容持续更新中。"];
    },
    resumeSkillCoreTags() {
      return this.normalizeTags(this.displayResume.skill_core || "");
    },
    resumeSkillAiTags() {
      return this.normalizeTags(this.displayResume.skill_ai || "");
    },
    resumeProjectsForView() {
      if (Array.isArray(this.projects) && this.projects.length > 0) {
        return this.projects.slice(0, 3).map((project, idx) => {
          const title = String(project.title || "").trim() || `项目 ${idx + 1}`;
          const description = String(project.summary || project.description || project.details || "").trim();
          const detailLines = this.splitLines(description);
          const tags = this.normalizeTags(project.tags || "");
          return {
            id: project.id || `resume-project-${idx}`,
            title,
            description: description || `${title} summary pending update`,
            details: detailLines.length > 0 ? detailLines : [`${title} details pending update`],
            tags
          };
        });
      }

      return this.projectCardsForView.slice(0, 3).map((project) => {
        const detailLines = this.splitLines(project.description || "");
        return {
          ...project,
          details: detailLines.length > 0 ? detailLines : [`${project.title} details pending update`]
        };
      });
    },
    resumeProjectsAligned() {
      const sourceProjects = Array.isArray(this.projects) && this.projects.length > 0
        ? this.projects
        : this.projectCardsForView;
      return sourceProjects.slice(0, 3).map((project, idx) => this.normalizeResumeProject(project, idx));
    },
    resumeTimelineForView() {
      return this.timelineItemsForView.slice(0, 3).map((item) => {
        const details = this.splitLines(item.extraDetail || "");
        return {
          ...item,
          details
        };
      });
    },
    stackCardsForView() {
      const defaults = [
        {
          title: "AIGC 上下文工程与数据底座",
          description: "围绕真实业务组织 Prompt、上下文和数据流，让模型能力建立在可靠输入之上。",
          tags: ["Prompt Stuffing", "Context Design", "Python", "Data Pipeline"]
        },
        {
          title: "模型编排、评估与观测",
          description: "为模型调用补齐评估、回放、指标和实验闭环，避免仅凭主观体验调整效果。",
          tags: ["LLM Orchestration", "Evaluation", "A/B Test", "Metrics"]
        },
        {
          title: "异步后端与流式交互",
          description: "使用 FastAPI、AsyncIO 和 SSE 构建低延迟、可观测的服务端交互链路。",
          tags: ["FastAPI", "AsyncIO", "REST API", "SSE"]
        },
        {
          title: "前端工程体验与界面表达",
          description: "把复杂能力包装成清晰、克制且可操作的界面，兼顾信息密度与使用体验。",
          tags: ["Vue3", "TailwindCSS", "UX", "Component Design"]
        }
      ];

      const source = this.stackCards.length > 0 ? this.stackCards : defaults;
      const cards = source
        .map((card, idx) => {
          const normalized = this.normalizeStackCard(card, defaults[idx % defaults.length]);
          const sortOrderCandidate = Number.parseInt(String(card?.sort_order ?? card?.sortOrder ?? idx), 10);
          return {
            ...normalized,
            sortOrder: Number.isFinite(sortOrderCandidate) ? sortOrderCandidate : idx,
            order: idx
          };
        })
        .slice()
        .sort((a, b) => {
          if (a.sortOrder !== b.sortOrder) {
            return a.sortOrder - b.sortOrder;
          }
          return a.order - b.order;
        })
        .map(({ sortOrder, order, ...card }) => card);
      if (cards.length < 4) {
        return cards.concat(defaults.slice(cards.length, 4));
      }
      return cards;
    },
    stackCardPages() {
      const pages = [];
      const cards = this.stackCardsForView;
      for (let i = 0; i < cards.length; i += 4) {
        pages.push(cards.slice(i, i + 4));
      }
      return pages;
    },
    stackCarouselPageStyle() {
      if (!Number.isFinite(this.stackCarouselViewportWidth) || this.stackCarouselViewportWidth <= 0) {
        return {};
      }
      const width = `${Math.round(this.stackCarouselViewportWidth)}px`;
      return {
        width,
        flex: `0 0 ${width}`
      };
    },
    isStackCarouselActive() {
      return this.stackCardPages.length > 1;
    },
    projectCardsForView() {
      const source = Array.isArray(this.projects) ? this.projects : [];
      if (source.length === 0) {
        return [];
      }
      return source
        .map((project, idx) => {
          const normalized = this.normalizeProjectCard(
            project,
            {
              title: `项目 ${idx + 1}`,
              description: "",
              tags: [],
              link: "#projects",
              previewImageUrl: this.projectPreviewFallback(idx),
              previewAlt: `项目 ${idx + 1} 预览图`,
              metric_1_label: "",
              metric_1_value: "",
              metric_2_label: "",
              metric_2_value: "",
              metric_3_label: "",
              metric_3_value: ""
            },
            idx
          );
          const sortOrderCandidate = Number.parseInt(String(project?.sort_order ?? project?.sortOrder ?? idx), 10);
          return {
            ...normalized,
            sortOrder: Number.isFinite(sortOrderCandidate) ? sortOrderCandidate : idx,
            order: idx
          };
        })
        .slice()
        .sort((a, b) => {
          if (a.sortOrder !== b.sortOrder) {
            return a.sortOrder - b.sortOrder;
          }
          return a.order - b.order;
        })
        .map(({ sortOrder, order, ...project }) => project);
    },
    activeProjectLayout() {
      const mode = String(this.projectLayoutMode || "auto").toLowerCase();
      if (mode === "grid" || mode === "carousel" || mode === "featured") {
        return mode;
      }

      const cards = this.projectCardsForView;
      const count = cards.length;
      if (count <= 2) {
        return "grid";
      }

      const hasFeatured = cards.some((card) => card.isFeatured);
      if (hasFeatured && count >= 3) {
        return "featured";
      }

      if (count === 2 || count === 4 || count === 6) {
        return "grid";
      }

      if (count >= 3) {
        return "carousel";
      }

      return "grid";
    },
    featuredProjectCard() {
      if (this.activeProjectLayout !== "featured") {
        return null;
      }
      const cards = this.projectCardsForView;
      if (cards.length === 0) {
        return null;
      }
      const preferred = cards.find((card) => card.isFeatured);
      return preferred || cards[0];
    },
    secondaryProjectCards() {
      if (this.activeProjectLayout !== "featured") {
        return [];
      }
      const featured = this.featuredProjectCard;
      if (!featured) {
        return [];
      }
      return this.projectCardsForView.filter((card) => card.previewIndex !== featured.previewIndex);
    },
    timelineItemsForView() {
      if (!Array.isArray(this.timeline) || this.timeline.length === 0) {
        return [];
      }

      const keyCounter = new Map();
      const createExpandKey = (rawItem, normalized) => {
        const rawId = rawItem && rawItem.id !== undefined && rawItem.id !== null ? String(rawItem.id).trim() : "";
        const baseKey = rawId
          ? `id:${rawId}`
          : `y:${normalized.year}|t:${normalized.title}|d:${normalized.detail.slice(0, 24)}`;
        const count = keyCounter.get(baseKey) || 0;
        keyCounter.set(baseKey, count + 1);
        const suffix = count > 0 ? `#${count + 1}` : "";
        return `timeline:${baseKey}${suffix}`;
      };

      return this.timeline
        .map((item, idx) => {
          const yearCandidate = Number.parseInt(String(item.year ?? ""), 10);
          const year = Number.isFinite(yearCandidate) ? yearCandidate : 0;
          const categoryRaw = String(item.category || item.tags || year || "").trim();
          const category = categoryRaw || (year > 0 ? String(year) : "");
          const title = String(item.title || "").trim();
          const detail = String(item.detail || item.desc || "").trim();
          if (!title && !detail) {
            return null;
          }
          const sortOrderCandidate = Number.parseInt(String(item.sort_order ?? item.sortOrder ?? idx), 10);
          const sortOrder = Number.isFinite(sortOrderCandidate) ? sortOrderCandidate : idx;
          const baseItem = {
            category,
            year,
            title,
            detail
          };
          return {
            id: item.id || null,
            ...baseItem,
            extraDetail: this.resolveTimelineExtraDetail(item),
            expandKey: createExpandKey(item, baseItem),
            sortOrder,
            order: idx
          };
        })
        .filter(Boolean)
        .slice()
        .sort((a, b) => {
          if (a.sortOrder !== b.sortOrder) {
            return a.sortOrder - b.sortOrder;
          }
          if (a.year !== b.year) {
            return b.year - a.year;
          }
          return a.order - b.order;
        })
        .map(({ order, ...item }) => item);
    },
    aigcNotesForView() {
      const defaults = [
        {
          category: "技术学习笔记",
          title: "RAG 不是“接上就能用”，检索质量决定回答上限",
          detail: "真正影响结果的往往不是模型参数，而是切片、召回、排序和业务上下文组织。",
          body:
            "在做 RAG 系统时，很多问题并不出在模型本身，而是出在知识切片过粗、召回不稳定、排序缺少业务信号。只有把检索层做好，大模型输出才会稳定。",
          sortOrder: 1
        },
        {
          category: "项目复盘",
          title: "AIGC 项目先做闭环，再做炫技展示",
          detail: "能稳定跑通上传、处理、反馈和留痕，往往比堆更多花哨能力更重要。",
          body:
            "相比做一个华丽但脆弱的 Demo，我更关注接口边界、失败回滚、日志记录和权限控制。AI 能力只有嵌进完整流程，才真正有业务价值。",
          sortOrder: 2
        },
        {
          category: "工程方法",
          title: "规则引擎、模型能力与人工校验要分层协作",
          detail: "复杂业务系统不能只押注单一模型输出，需要明确不同层级的职责边界。",
          body:
            "规则层适合承接强约束和可审计逻辑，模型层适合处理模糊语义与非结构化信息，关键节点仍应保留人工确认与回放能力。",
          sortOrder: 3
        }
      ];

      const categoryOrder = {};

      const keyCounter = new Map();
      const createExpandKey = (rawItem, normalized) => {
        const rawId = rawItem && rawItem.id !== undefined && rawItem.id !== null ? String(rawItem.id).trim() : "";
        const baseKey = rawId
          ? `id:${rawId}`
          : `c:${normalized.category}|t:${normalized.title}|d:${normalized.detail.slice(0, 24)}`;
        const count = keyCounter.get(baseKey) || 0;
        keyCounter.set(baseKey, count + 1);
        const suffix = count > 0 ? `#${count + 1}` : "";
        return `note:${baseKey}${suffix}`;
      };

      const source = this.aigcNotes.length > 0 ? this.aigcNotes : defaults;
      return source
        .map((item, idx) => {
          const fallback = defaults[idx % defaults.length];
          const category = this.normalizeAigcNoteCategory(item.category || item.type || item.kind || fallback.category);
          const title = String(item.title || item.topic || fallback.title).trim();
          const detail = String(item.detail || item.summary || fallback.detail).trim();
          const sortOrderCandidate = Number.parseInt(
            String(item.sort_order ?? item.sortOrder ?? item.priority ?? fallback.sortOrder ?? idx),
            10
          );
          const sortOrder = Number.isFinite(sortOrderCandidate) ? sortOrderCandidate : fallback.sortOrder;
          const baseItem = {
            category,
            title,
            detail
          };
          return {
            id: item.id || null,
            ...baseItem,
            body: this.resolveAigcNoteBody(item, {
              title,
              body: fallback.body
            }),
            expandKey: createExpandKey(item, baseItem),
            categoryOrder: categoryOrder[category] || 0,
            sortOrder,
            order: idx
          };
        })
        .slice()
        .sort((a, b) => {
          if (a.sortOrder !== b.sortOrder) {
            return a.sortOrder - b.sortOrder;
          }
          if (a.categoryOrder !== b.categoryOrder) {
            return a.categoryOrder - b.categoryOrder;
          }
          return a.order - b.order;
        })
        .map(({ categoryOrder: _, order: __, ...item }) => item);
    },
    businessInsightsForView() {
      const defaults = [
        {
          kicker: "USER EMPATHY",
          title: "用户洞察能决定 AI 产品是否真正可用",
          body:
            "做过大量真实用户问题处理之后，我更重视表达成本、理解偏差和反馈闭环。只有把这些问题先想清楚，AI 功能才不会停留在演示层。"
        },
        {
          kicker: "BUSINESS ROI",
          title: "AI 项目的价值必须体现在效率、质量或成本上",
          body:
            "如果一项 AI 能力不能稳定缩短处理时长、降低人工成本、提升判断质量或优化转化，它就不该长期占用产品资源。"
        }
      ];

      const source = this.businessInsights.length > 0 ? this.businessInsights : defaults;
      const normalized = source.map((item, idx) => this.normalizeBusinessInsight(item, defaults[idx % defaults.length], idx));
      if (normalized.length < 2) {
        return normalized.concat(defaults.slice(normalized.length, 2));
      }
      return normalized;
    },
    connectItemsForView() {
      if (this.connectItems.length > 0) {
        return this.connectItems;
      }
      return [
        {
          label: "Email",
          value: "hiring-contact@example.com"
        },
        {
          label: "微信 / 社媒",
          value: "欢迎通过邮箱与社交平台进一步交流。"
        }
      ];
    }
  },
  watch: {
    aigcNotesForView: {
      immediate: true,
      handler(items) {
        const validKeys = new Set(
          (Array.isArray(items) ? items : [])
            .map((item) => String(item && item.expandKey ? item.expandKey : ""))
            .filter(Boolean)
        );
        const current = this.aigcNotesExpanded || {};
        const next = {};
        for (const [key, value] of Object.entries(current)) {
          if (value && validKeys.has(key)) {
            next[key] = true;
          }
        }
        const currentKeys = Object.keys(current).sort();
        const nextKeys = Object.keys(next).sort();
        if (currentKeys.length !== nextKeys.length || currentKeys.some((key, idx) => key !== nextKeys[idx])) {
          this.aigcNotesExpanded = next;
        }
        this.$nextTick(() => {
          this.setupRevealObserver();
        });
      }
    },
    timelineItemsForView: {
      immediate: true,
      handler(items) {
        const validKeys = new Set(
          (Array.isArray(items) ? items : [])
            .map((item) => String(item && item.expandKey ? item.expandKey : ""))
            .filter(Boolean)
        );
        const current = this.timelineExpanded || {};
        const next = {};
        for (const [key, value] of Object.entries(current)) {
          if (value && validKeys.has(key)) {
            next[key] = true;
          }
        }
        const currentKeys = Object.keys(current).sort();
        const nextKeys = Object.keys(next).sort();
        if (currentKeys.length !== nextKeys.length || currentKeys.some((key, idx) => key !== nextKeys[idx])) {
          this.timelineExpanded = next;
        }
        this.$nextTick(() => {
          this.setupRevealObserver();
        });
      }
    },
    resumeOpen(isOpen) {
      this.setPageScrollLock(Boolean(isOpen));
    }
  },
  methods: {
    cleanIntro(value) {
      return String(value || "").replace(/^\s*>\s*/, "").trim();
    },
    splitLines(value) {
      return String(value || "")
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean);
    },
    displayNavLabel(item) {
      if (!item) {
        return "";
      }
      if (item.id === "projects") {
        return "项目作品";
      }
      return String(item.label || "").trim();
    },
    setPageScrollLock(locked) {
      const body = typeof document !== "undefined" ? document.body : null;
      if (!body) {
        return;
      }
      if (locked) {
        this.pageOverflowCache = body.style.overflow || "";
        body.style.overflow = "hidden";
        return;
      }
      body.style.overflow = this.pageOverflowCache || "";
    },
    normalizeTags(value) {
      if (Array.isArray(value)) {
        return value
          .map((item) => String(item || "").trim())
          .filter(Boolean)
          .slice(0, 8);
      }
      return String(value || "")
        .split(/[\n,;，、]+/g)
        .map((part) => part.trim())
        .filter(Boolean)
        .slice(0, 8);
    },
    buildChatWelcomeMessage() {
      const fallback = CHAT_WELCOME_FALLBACK;
      const resumeSource = this.resume && typeof this.resume === "object" ? this.resume : {};
      const hasResumeData = Object.keys(resumeSource).length > 0;
      const hasProjectData = Array.isArray(this.projects) && this.projects.length > 0;

      const rawSkills = hasResumeData
        ? this.normalizeTags(
            [
              resumeSource.skill_core,
              resumeSource.skill_ai,
              resumeSource.core_skills,
              resumeSource.skills_core,
              resumeSource.ai_skills,
              resumeSource.skills_ai
            ].filter(Boolean).join(",")
          )
        : [];
      const badges = Array.from(new Set(rawSkills)).slice(0, 6);

      const projectTitles = hasProjectData
        ? this.projects
            .map((item) => String(item?.title || item?.name || item?.project_title || "").trim())
            .filter(Boolean)
            .slice(0, 3)
        : [];

      const highlights = fallback.highlights.slice();
      if (projectTitles.length > 0) {
        highlights[1] = `代表项目：${projectTitles.join(" / ")}`;
      }

      if (hasResumeData) {
        const intentTitle = String(
          resumeSource.intent_title
          || resumeSource.intent_summary
          || resumeSource.intent_desc
          || ""
        ).trim();
        const location = String(resumeSource.location || resumeSource.city || "").trim();
        const intentParts = [intentTitle, location].filter(Boolean);
        if (intentParts.length > 0) {
          highlights[3] = `求职定位：${intentParts.join(" · ")}`;
        }
      }

      const primaryProject = projectTitles[0] || "DeepAudit_Pro";
      return createWelcomeChatMessage({
        highlights,
        badges: badges.length > 0 ? badges : fallback.badges,
        suggestions: [
          "阿桦最适合什么样的 AIGC / Python 岗位？",
          `${primaryProject} 的技术亮点和业务价值是什么？`,
          "客服和创业经历如何转化成产品能力？",
          "帮我把阿桦整理成一段 30 秒自我介绍"
        ]
      });
    },
    resetChatWelcomeMessage(force = false) {
      const hasConversation = Array.isArray(this.chatMessages)
        && this.chatMessages.some((message) => String(message?.role || "") === "user");
      if (!force && hasConversation) {
        return;
      }
      this.chatMessages = [this.buildChatWelcomeMessage()];
    },
    sendChatSuggestion(suggestion) {
      if (this.chatSending) {
        return;
      }
      const nextQuestion = String(suggestion || "").trim();
      if (!nextQuestion) {
        return;
      }
      this.chatInput = nextQuestion;
      this.sendChat();
    },
    normalizeResumePayload(value, defaults = {}) {
      const normalized = { ...defaults };
      const source = value && typeof value === "object" ? { ...value } : {};

      Object.entries(RESUME_FIELD_ALIASES).forEach(([alias, canonical]) => {
        if (source[canonical] !== undefined && source[canonical] !== null && String(source[canonical]).trim()) {
          return;
        }
        if (source[alias] === undefined || source[alias] === null) {
          return;
        }
        source[canonical] = source[alias];
      });

      RESUME_FIELDS.forEach((field) => {
        const fieldValue = source[field];
        if (fieldValue === undefined || fieldValue === null) {
          if (normalized[field] === undefined) {
            normalized[field] = "";
          }
          return;
        }
        normalized[field] = String(fieldValue);
      });

      return normalized;
    },
    normalizeResumeProject(project, idx = 0) {
      const source = project && typeof project === "object" ? project : {};
      const fallbackTitle = `项目 ${idx + 1}`;
      const normalizedCard = this.normalizeProjectCard(
        source,
        {
          title: fallbackTitle,
          description: "",
          tags: [],
          link: "#projects",
          previewImageUrl: "",
          metric_1_label: "",
          metric_1_value: "",
          metric_2_label: "",
          metric_2_value: "",
          metric_3_label: "",
          metric_3_value: ""
        },
        idx
      );
      const title = String(source.title || normalizedCard.title || fallbackTitle).trim() || fallbackTitle;
      const description = String(
        source.summary ??
        source.description ??
        source.details ??
        normalizedCard.description ??
        ""
      ).trim();
      const detailLines = this.splitLines(description || source.page_content || "");

      return {
        id: source.id || `resume-project-${idx}`,
        title,
        description: description || `${title} summary pending update`,
        details: detailLines.length > 0 ? detailLines : [`${title} details pending update`],
        tags: Array.isArray(normalizedCard.tags) ? normalizedCard.tags : [],
        route_slug: normalizedCard.route_slug,
        detail_route: normalizedCard.detail_route,
        detailHref: this.projectDetailHref(normalizedCard)
      };
    },
    normalizeAigcNoteCategory(value) {
      const text = String(value || "").trim();
      return text || "AIGC";
    },
    normalizeBusinessInsight(item, fallback, idx) {
      const source = item && typeof item === "object" ? item : {};
      const kicker =
        String(source.kicker || source.tags || source.category || "").trim() ||
        String(fallback.kicker || `INSIGHT ${idx + 1}`).trim();
      const title =
        String(source.title || source.heading || source.topic || "").trim() ||
        String(fallback.title || `业务洞察 ${idx + 1}`).trim();
      const body =
        String(source.body || source.desc || source.detail || source.summary || source.content || source.image_url || "").trim() ||
        String(fallback.body || "").trim();
      return {
        id: source.id || `business-insight-${idx}`,
        kicker,
        title,
        body
      };
    },
    projectPreviewFallback(idx) {
      const themes = [
        { accent: "#0071e3", title: "DeepAudit Console", subtitle: "Risk Overview" },
        { accent: "#36a35e", title: "AIGC Platform", subtitle: "Dialogue Metrics" },
        { accent: "#f56300", title: "OpsPilot Workspace", subtitle: "Workflow Status" },
        { accent: "#5d5ce6", title: "InsightBoard Panel", subtitle: "Data Snapshot" }
      ];
      const theme = themes[idx % themes.length];
      const svg = `
        <svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900" role="img" aria-label="${theme.title}">
          <rect width="1600" height="900" fill="#f5f5f7"/>
          <rect x="80" y="60" width="1440" height="840" rx="48" fill="#ffffff"/>
          <rect x="80" y="60" width="1440" height="68" rx="48" fill="#f2f2f4"/>
          <rect x="128" y="176" width="320" height="604" rx="26" fill="#f8f8fa"/>
          <rect x="480" y="176" width="960" height="280" rx="26" fill="${theme.accent}" opacity="0.12"/>
          <rect x="512" y="224" width="420" height="26" rx="13" fill="#1d1d1f" opacity="0.9"/>
          <rect x="512" y="266" width="290" height="18" rx="9" fill="#424245" opacity="0.7"/>
          <rect x="512" y="314" width="150" height="40" rx="20" fill="${theme.accent}" opacity="0.95"/>
          <rect x="480" y="488" width="300" height="292" rx="26" fill="#fbfbfd"/>
          <rect x="810" y="488" width="300" height="292" rx="26" fill="#fbfbfd"/>
          <rect x="1140" y="488" width="300" height="292" rx="26" fill="#fbfbfd"/>
          <rect x="512" y="538" width="178" height="16" rx="8" fill="#8a8a90"/>
          <rect x="842" y="538" width="178" height="16" rx="8" fill="#8a8a90"/>
          <rect x="1172" y="538" width="178" height="16" rx="8" fill="#8a8a90"/>
          <rect x="512" y="580" width="238" height="12" rx="6" fill="#b4b4bb"/>
          <rect x="842" y="580" width="238" height="12" rx="6" fill="#b4b4bb"/>
          <rect x="1172" y="580" width="238" height="12" rx="6" fill="#b4b4bb"/>
          <rect x="512" y="666" width="170" height="44" rx="22" fill="${theme.accent}" opacity="0.2"/>
          <text x="128" y="736" fill="#1d1d1f" font-size="34" font-family="SF Pro Display, Helvetica Neue, Arial, sans-serif">${theme.title}</text>
          <text x="128" y="772" fill="#6e6e73" font-size="24" font-family="SF Pro Display, Helvetica Neue, Arial, sans-serif">${theme.subtitle}</text>
        </svg>
      `.replace(/\s{2,}/g, " ").trim();
      return `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(svg)}`;
    },
    onProjectPreviewError(event, idx) {
      const imageEl = event && event.target ? event.target : null;
      if (!imageEl || imageEl.dataset.fallbackApplied === "1") {
        return;
      }
      imageEl.dataset.fallbackApplied = "1";
      imageEl.src = this.projectPreviewFallback(idx);
    },
    onHeroImageError() {
      this.heroImageFailed = true;
    },
    toBooleanFlag(value) {
      if (typeof value === "boolean") {
        return value;
      }
      if (typeof value === "number") {
        return value === 1;
      }
      const normalized = String(value || "")
        .trim()
        .toLowerCase();
      return normalized === "1" || normalized === "true" || normalized === "yes" || normalized === "y" || normalized === "on";
    },
    projectLayoutColumns(type) {
      if (type === "grid") {
        return this.viewportWidth < 768 ? 1 : 2;
      }
      if (type === "featured-secondary") {
        if (this.viewportWidth < 768) {
          return 1;
        }
        return this.viewportWidth < 1200 ? 2 : 3;
      }
      return 1;
    },
    projectRevealStyle(index, type, rowOffset) {
      const columns = this.projectLayoutColumns(type);
      const row = Math.floor(index / columns) + Number(rowOffset || 0);
      return {
        transitionDelay: `${row * 0.1}s`
      };
    },
    cubicBezierProgress(progress, p1x, p1y, p2x, p2y) {
      const clamped = Math.min(Math.max(progress, 0), 1);
      if (clamped === 0 || clamped === 1) {
        return clamped;
      }

      const ax = 1 - 3 * p2x + 3 * p1x;
      const bx = 3 * p2x - 6 * p1x;
      const cx = 3 * p1x;
      const ay = 1 - 3 * p2y + 3 * p1y;
      const by = 3 * p2y - 6 * p1y;
      const cy = 3 * p1y;

      const sampleX = (t) => ((ax * t + bx) * t + cx) * t;
      const sampleY = (t) => ((ay * t + by) * t + cy) * t;

      let low = 0;
      let high = 1;
      let t = clamped;
      for (let i = 0; i < 20; i += 1) {
        const x = sampleX(t);
        if (Math.abs(x - clamped) < 1e-5) {
          break;
        }
        if (x < clamped) {
          low = t;
        } else {
          high = t;
        }
        t = (low + high) / 2;
      }
      return sampleY(t);
    },
    cancelProjectCarouselAnimation() {
      if (this.projectCarouselAnimationFrame !== null) {
        cancelAnimationFrame(this.projectCarouselAnimationFrame);
        this.projectCarouselAnimationFrame = null;
      }
    },
    animateProjectCarouselTo(targetLeft) {
      const track = this.$refs.projectCarouselTrack;
      if (!track) {
        return;
      }

      const maxScrollLeft = Math.max(track.scrollWidth - track.clientWidth, 0);
      const clampedTarget = Math.min(Math.max(targetLeft, 0), maxScrollLeft);
      const start = track.scrollLeft;
      const delta = clampedTarget - start;

      if (Math.abs(delta) < 1) {
        track.scrollLeft = clampedTarget;
        this.updateProjectCarouselControls();
        return;
      }

      const distance = Math.abs(delta);
      const duration = Math.min(560, Math.max(320, distance * 0.55));
      const startTime = performance.now();
      this.cancelProjectCarouselAnimation();

      const step = (now) => {
        const linear = Math.min((now - startTime) / duration, 1);
        const eased = this.cubicBezierProgress(linear, 0.33, 1, 0.68, 1);
        track.scrollLeft = start + delta * eased;
        this.updateProjectCarouselControls();
        if (linear < 1) {
          this.projectCarouselAnimationFrame = requestAnimationFrame(step);
        } else {
          this.projectCarouselAnimationFrame = null;
        }
      };

      this.projectCarouselAnimationFrame = requestAnimationFrame(step);
    },
    bindProjectCarouselScroll() {
      const track = this.$refs.projectCarouselTrack;
      if (!track || this.activeProjectLayout !== "carousel") {
        this.cancelProjectCarouselAnimation();
        this.unbindProjectCarouselScroll();
        this.canScrollProjectLeft = false;
        this.canScrollProjectRight = false;
        return;
      }

      if (this.projectCarouselTrackEl !== track) {
        this.unbindProjectCarouselScroll();
        track.addEventListener("scroll", this.updateProjectCarouselControls, { passive: true });
        track.addEventListener("wheel", this.preventProjectCarouselWheel, { passive: false });
        this.projectCarouselTrackEl = track;
      }
      this.updateProjectCarouselControls();
    },
    unbindProjectCarouselScroll() {
      this.cancelProjectCarouselAnimation();
      if (this.projectCarouselTrackEl) {
        this.projectCarouselTrackEl.removeEventListener("scroll", this.updateProjectCarouselControls);
        this.projectCarouselTrackEl.removeEventListener("wheel", this.preventProjectCarouselWheel);
        this.projectCarouselTrackEl = null;
      }
    },
    updateProjectCarouselControls() {
      const track = this.$refs.projectCarouselTrack;
      if (!track || this.activeProjectLayout !== "carousel") {
        this.canScrollProjectLeft = false;
        this.canScrollProjectRight = false;
        return;
      }

      const maxScrollLeft = Math.max(track.scrollWidth - track.clientWidth, 0);
      const current = track.scrollLeft;
      this.canScrollProjectLeft = current > 2;
      this.canScrollProjectRight = current < maxScrollLeft - 2;
    },
    preventProjectCarouselWheel(event) {
      if (event.shiftKey || Math.abs(event.deltaX) > Math.abs(event.deltaY)) {
        event.preventDefault();
      }
    },
    cancelStackCarouselAnimation() {
      if (this.stackCarouselAnimationFrame !== null) {
        cancelAnimationFrame(this.stackCarouselAnimationFrame);
        this.stackCarouselAnimationFrame = null;
      }
    },
    animateStackCarouselTo(targetLeft) {
      const track = this.$refs.stackCarouselTrack;
      if (!track) {
        return;
      }

      const maxScrollLeft = Math.max(track.scrollWidth - track.clientWidth, 0);
      const clampedTarget = Math.min(Math.max(targetLeft, 0), maxScrollLeft);
      const start = track.scrollLeft;
      const delta = clampedTarget - start;

      if (Math.abs(delta) < 1) {
        track.scrollLeft = clampedTarget;
        this.updateStackCarouselControls();
        return;
      }

      const distance = Math.abs(delta);
      const duration = Math.min(560, Math.max(320, distance * 0.55));
      const startTime = performance.now();
      this.cancelStackCarouselAnimation();

      const step = (now) => {
        const linear = Math.min((now - startTime) / duration, 1);
        const eased = this.cubicBezierProgress(linear, 0.33, 1, 0.68, 1);
        track.scrollLeft = start + delta * eased;
        this.updateStackCarouselControls();
        if (linear < 1) {
          this.stackCarouselAnimationFrame = requestAnimationFrame(step);
        } else {
          this.stackCarouselAnimationFrame = null;
        }
      };

      this.stackCarouselAnimationFrame = requestAnimationFrame(step);
    },
    bindStackCarouselScroll() {
      const track = this.$refs.stackCarouselTrack;
      if (!track || !this.isStackCarouselActive) {
        this.cancelStackCarouselAnimation();
        this.unbindStackCarouselScroll();
        this.canScrollStackLeft = false;
        this.canScrollStackRight = false;
        this.stackCarouselViewportWidth = 0;
        return;
      }

      this.stackCarouselViewportWidth = track.clientWidth;

      if (this.stackCarouselTrackEl !== track) {
        this.unbindStackCarouselScroll();
        track.addEventListener("scroll", this.updateStackCarouselControls, { passive: true });
        track.addEventListener("wheel", this.preventStackCarouselWheel, { passive: false });
        this.stackCarouselTrackEl = track;
      }

      this.stackCarouselViewportWidth = track.clientWidth;
      this.updateStackCarouselControls();
    },
    unbindStackCarouselScroll() {
      this.cancelStackCarouselAnimation();
      if (this.stackCarouselTrackEl) {
        this.stackCarouselTrackEl.removeEventListener("scroll", this.updateStackCarouselControls);
        this.stackCarouselTrackEl.removeEventListener("wheel", this.preventStackCarouselWheel);
        this.stackCarouselTrackEl = null;
      }
      this.stackCarouselViewportWidth = 0;
    },
    updateStackCarouselControls() {
      const track = this.$refs.stackCarouselTrack;
      if (!track || !this.isStackCarouselActive) {
        this.canScrollStackLeft = false;
        this.canScrollStackRight = false;
        return;
      }

      const maxScrollLeft = Math.max(track.scrollWidth - track.clientWidth, 0);
      const current = track.scrollLeft;
      this.canScrollStackLeft = current > 2;
      this.canScrollStackRight = current < maxScrollLeft - 2;
    },
    preventStackCarouselWheel(event) {
      if (event.shiftKey || Math.abs(event.deltaX) > Math.abs(event.deltaY)) {
        event.preventDefault();
      }
    },
    scrollStackCarousel(direction) {
      const track = this.$refs.stackCarouselTrack;
      if (!track || !this.isStackCarouselActive) {
        return;
      }

      const row = track.querySelector(".stack-carousel-row");
      const computedRow = row ? window.getComputedStyle(row) : null;
      const gapCandidates = [computedRow ? computedRow.gap : "", computedRow ? computedRow.columnGap : ""];
      let gap = 0;
      for (const candidate of gapCandidates) {
        const parsed = Number.parseFloat(String(candidate || "").replace("px", ""));
        if (Number.isFinite(parsed)) {
          gap = parsed;
          break;
        }
      }

      this.stackCarouselViewportWidth = track.clientWidth;
      const pageDistance = Math.max((this.stackCarouselViewportWidth || track.clientWidth) + gap, 1);
      const currentPage = Math.round(track.scrollLeft / pageDistance);
      const targetPage = direction === "left" ? currentPage - 1 : currentPage + 1;
      this.animateStackCarouselTo(targetPage * pageDistance);
    },
    normalizeStackCard(card, fallback) {
      const lines = this.splitLines(card.points_text || "");
      const description = card.description || lines[0] || fallback.description;
      let tags = [];
      if (Array.isArray(card.tags)) {
        tags = card.tags;
      } else if (typeof card.tags === "string" && card.tags.trim()) {
        tags = this.normalizeTags(card.tags);
      } else if (lines.length > 1) {
        tags = this.normalizeTags(lines.slice(1).join(","));
      }
      if (tags.length === 0) {
        tags = fallback.tags;
      }
      return {
        id: card.id || fallback.title,
        title: card.title || fallback.title,
        description,
        tags
      };
    },
    normalizeProjectCard(project, fallback, idx) {
      const description = project.description || project.summary || project.details || fallback.description;
      const normalizedTags = this.normalizeTags(project.tags || "");
      const tags = normalizedTags.length > 0 ? normalizedTags : fallback.tags;
      const routeSlug = String(project.route_slug ?? project.routeSlug ?? "").trim();
      const detailRoute = String(project.detail_route ?? project.detailRoute ?? "").trim();
      const link =
        detailRoute ||
        (routeSlug ? `/projects/${encodeURIComponent(routeSlug)}` : "") ||
        project.link ||
        project.url ||
        project.href ||
        fallback.link;
      const previewImageUrl =
        project.previewImageUrl ||
        project.preview_image_url ||
        project.imageUrl ||
        project.image_url ||
        project.coverUrl ||
        project.cover_url ||
        project.thumbnailUrl ||
        project.thumbnail_url ||
        fallback.previewImageUrl;
      const previewAlt = project.previewAlt || project.preview_alt || `${project.title || fallback.title} preview image`;
      const metric1Label = String(project.metric_1_label ?? project.metric1Label ?? fallback.metric_1_label ?? fallback.metric1Label ?? "").trim();
      const metric1Value = String(project.metric_1_value ?? project.metric1Value ?? fallback.metric_1_value ?? fallback.metric1Value ?? "").trim();
      const metric2Label = String(project.metric_2_label ?? project.metric2Label ?? fallback.metric_2_label ?? fallback.metric2Label ?? "").trim();
      const metric2Value = String(project.metric_2_value ?? project.metric2Value ?? fallback.metric_2_value ?? fallback.metric2Value ?? "").trim();
      const metric3Label = String(project.metric_3_label ?? project.metric3Label ?? fallback.metric_3_label ?? fallback.metric3Label ?? "").trim();
      const metric3Value = String(project.metric_3_value ?? project.metric3Value ?? fallback.metric_3_value ?? fallback.metric3Value ?? "").trim();
      const isFeatured = this.toBooleanFlag(
        project.is_featured ?? project.isFeatured ?? project.featured ?? project.primary ?? project.is_primary
      );
      return {
        id: project.id || fallback.title,
        title: project.title || fallback.title,
        description,
        tags,
        link,
        route_slug: routeSlug,
        detail_route: detailRoute,
        previewImageUrl: previewImageUrl || this.projectPreviewFallback(idx),
        previewAlt,
        metric_1_label: metric1Label,
        metric_1_value: metric1Value,
        metric_2_label: metric2Label,
        metric_2_value: metric2Value,
        metric_3_label: metric3Label,
        metric_3_value: metric3Value,
        isFeatured,
        previewIndex: idx
      };
    },
    resolveTimelineExtraDetail(item, fallback = {}) {
      const candidates = [
        item.extraDetail,
        item.extra_detail,
        item.extra,
        item.moreDetail,
        item.more_detail,
        item.notes,
        item.highlights
      ];
      for (const candidate of candidates) {
        const text = String(candidate || "").trim();
        if (text) {
          return text;
        }
      }

      const fallbackText = String(fallback.extraDetail || "").trim();
      if (fallbackText) {
        return fallbackText;
      }
      return "";
    },
    resolveAigcNoteBody(item, fallback = {}) {
      const candidates = [
        item.body,
        item.content,
        item.fullText,
        item.full_text,
        item.detailText,
        item.detail_text,
        item.extraDetail,
        item.extra_detail
      ];
      for (const candidate of candidates) {
        const text = String(candidate || "").trim();
        if (text) {
          return text;
        }
      }

      const fallbackText = String(fallback.body || "").trim();
      if (fallbackText) {
        return fallbackText;
      }

      const title = String(fallback.title || item.title || "AIGC Project").trim();
      return `${title} details are being updated.`;
    },
    timelineRevealDelay(idx) {
      const safeIdx = Math.min(Math.max(Number(idx) || 0, 0), 8);
      return `${safeIdx * 0.1}s`;
    },
    isAigcNoteExpanded(itemKey) {
      const key = String(itemKey || "");
      if (!key) {
        return false;
      }
      return Boolean(this.aigcNotesExpanded[key]);
    },
    toggleAigcNoteExpand(itemKey) {
      const key = String(itemKey || "");
      if (!key) {
        return;
      }
      const nextState = { ...this.aigcNotesExpanded };
      if (nextState[key]) {
        delete nextState[key];
      } else {
        nextState[key] = true;
      }
      this.aigcNotesExpanded = nextState;
    },
    isTimelineExpanded(itemKey) {
      const key = String(itemKey || "");
      if (!key) {
        return false;
      }
      return Boolean(this.timelineExpanded[key]);
    },
    toggleTimelineExpand(itemKey) {
      const key = String(itemKey || "");
      if (!key) {
        return;
      }
      const nextState = { ...this.timelineExpanded };
      if (nextState[key]) {
        delete nextState[key];
      } else {
        nextState[key] = true;
      }
      this.timelineExpanded = nextState;
    },
    onTimelineExpandBeforeEnter(el) {
      el.style.height = "0px";
      el.style.opacity = "0";
    },
    onTimelineExpandEnter(el) {
      el.style.height = `${el.scrollHeight}px`;
      el.style.opacity = "1";
    },
    onTimelineExpandAfterEnter(el) {
      el.style.height = "auto";
    },
    onTimelineExpandBeforeLeave(el) {
      el.style.height = `${el.scrollHeight}px`;
      el.style.opacity = "1";
    },
    onTimelineExpandLeave(el) {
      void el.offsetHeight;
      el.style.height = "0px";
      el.style.opacity = "0";
    },
    onTimelineExpandAfterLeave(el) {
      el.style.height = "";
      el.style.opacity = "";
    },
    resolveApiUrl(base, path) {
      const rawPath = typeof path === "string" ? path.trim() : ""
      if (!rawPath) {
        return ""
      }
      if (/^https?:\/\//i.test(rawPath)) {
        return rawPath
      }

      const normalizedPath = rawPath.startsWith("/") ? rawPath.slice(1) : rawPath
      const normalizedBase = typeof base === "string" ? base.trim() : ""
      if (!normalizedBase) {
        return rawPath.startsWith("/") ? rawPath : `/${rawPath}`
      }

      try {
        const baseUrl = normalizedBase.endsWith("/") ? normalizedBase : `${normalizedBase}/`
        return new URL(normalizedPath, baseUrl).toString()
      } catch (err) {
        return rawPath.startsWith("/") ? rawPath : `/${rawPath}`
      }
    },
    getApiBaseOverride() {
      if (typeof window === "undefined") {
        return ""
      }

      const searchParams = new URLSearchParams(window.location.search || "")
      const queryValue = String(searchParams.get("apiBase") || "").trim()
      const windowValue = String(window.__PORTFOLIO_API_BASE__ || "").trim()
      const metaValue = String(
        document.querySelector('meta[name="api-base"]')?.getAttribute("content") || ""
      ).trim()
      let storageValue = ""

      try {
        storageValue = String(window.localStorage?.getItem("portfolio.apiBase") || "").trim()
      } catch (err) {
        storageValue = ""
      }

      const normalizeBase = (value) => {
        if (!value) {
          return ""
        }
        try {
          const parsed = new URL(value, window.location.href)
          return parsed.href.replace(/\/+$/, "")
        } catch (err) {
          return ""
        }
      }

      const queryBase = normalizeBase(queryValue)
      if (queryBase) {
        try {
          window.localStorage?.setItem("portfolio.apiBase", queryBase)
        } catch (err) {
          // Ignore storage failures.
        }
        return queryBase
      }

      for (const candidate of [windowValue, metaValue, storageValue]) {
        const normalized = normalizeBase(candidate)
        if (normalized) {
          return normalized
        }
      }

      return ""
    },
    buildApiRequestCandidates(url) {
      const rawUrl = typeof url === "string" ? url.trim() : ""
      if (!rawUrl) {
        return []
      }
      if (/^https?:\/\//i.test(rawUrl)) {
        return [rawUrl]
      }

      const normalizedPath = rawUrl.startsWith("/") ? rawUrl : `/${rawUrl}`
      const candidates = []
      const seen = new Set()
      const addCandidate = (base) => {
        const resolved = this.resolveApiUrl(base, normalizedPath)
        if (!resolved || seen.has(resolved)) {
          return
        }
        seen.add(resolved)
        candidates.push(resolved)
      }

      if (typeof window !== "undefined") {
        const overrideBase = this.getApiBaseOverride()
        if (overrideBase) {
          addCandidate(overrideBase)
        }

        const { protocol, origin, hostname, port } = window.location
        if (origin && origin !== "null") {
          addCandidate(origin)
        }

        // Support opening the static page from Live Server or file:// in local development.
        const isLocalHost = hostname === "localhost" || hostname === "127.0.0.1"
        const devPorts = new Set(["3000", "4173", "5173", "5500", "5501", "8080", "8081"])
        if (protocol === "file:" || isLocalHost || devPorts.has(String(port || ""))) {
          if (hostname === "127.0.0.1") {
            addCandidate("http://127.0.0.1:8000")
            addCandidate("http://localhost:8000")
          } else {
            addCandidate("http://localhost:8000")
            addCandidate("http://127.0.0.1:8000")
          }
        }
      }

      if (candidates.length === 0) {
        addCandidate("")
      }

      return candidates
    },
    async fetchApi(url, options = {}) {
      const candidates = this.buildApiRequestCandidates(url)
      let lastNetworkError = null
      let lastResponse = null

      for (let index = 0; index < candidates.length; index += 1) {
        const candidate = candidates[index]
        try {
          const res = await fetch(candidate, options)
          if (res.ok) {
            return res
          }

          lastResponse = res
          const canFallback = index < candidates.length - 1
          if (canFallback && (res.status === 404 || res.status === 405)) {
            continue
          }
          return res
        } catch (err) {
          lastNetworkError = err instanceof Error ? err : new Error(String(err || "request_failed"))
        }
      }

      if (lastResponse) {
        return lastResponse
      }

      throw lastNetworkError || new Error(`Failed to request ${String(url || "")}`)
    },
    async fetchJson(url) {
      const res = await this.fetchApi(url, {
        cache: "no-store",
        headers: {
          Accept: "application/json"
        }
      });
      if (!res.ok) {
        throw new Error(`${url} -> ${res.status}`);
      }
      return res.json();
    },
    async fetchJsonFirstAvailable(urls) {
      const list = Array.isArray(urls) ? urls : [urls];
      let lastError = new Error("No request URL provided");
      for (const url of list) {
        if (!url) {
          continue;
        }
        try {
          return await this.fetchJson(url);
        } catch (err) {
          lastError = err instanceof Error ? err : new Error(String(err || "request_failed"));
        }
      }
      throw lastError;
    },
    async refreshPublicData() {
      this.loadError = "";
      const resources = [
        ["hero", ["/api/hero", "/api/config/hero"]],
        ["resume", ["/api/resume", "/api/config/resume"]],
        ["blocks", ["/api/blocks", "/api/config/blocks"]],
        ["stack", ["/api/stack"]],
        ["projects", ["/api/projects"]],
        ["timeline", ["/api/timeline"]],
        ["businessInsights", ["/api/business-insights", "/api/business"]],
        ["connect", ["/api/connect"]],
        ["knowledge", ["/api/knowledge"]]
      ];
      const settled = await Promise.allSettled(
        resources.map(([, urls]) => this.fetchJsonFirstAvailable(urls))
      );
      const failedUrls = [];

      settled.forEach((result, index) => {
        const [key, urls] = resources[index];
        if (result.status !== "fulfilled") {
          failedUrls.push(Array.isArray(urls) ? urls[0] : String(urls || ""));
          return;
        }

        const data = result.value;
        if (key === "hero" && data && typeof data === "object") {
          this.hero = data;
          this.heroImageFailed = false;
        } else if (key === "resume" && data && typeof data === "object") {
          this.resume = data;
        } else if (key === "blocks" && data && typeof data === "object") {
          this.blocks = data;
        } else if (key === "stack") {
          this.stackCards = Array.isArray(data) ? data : [];
        } else if (key === "projects") {
          this.projects = Array.isArray(data) ? data : [];
        } else if (key === "timeline") {
          this.timeline = Array.isArray(data) ? data : [];
          this.timelineExpanded = {};
        } else if (key === "businessInsights") {
          this.businessInsights = Array.isArray(data) ? data : [];
        } else if (key === "connect") {
          this.connectItems = Array.isArray(data) ? data : [];
        } else if (key === "knowledge") {
          this.aigcNotes = Array.isArray(data) ? data : [];
          this.aigcNotesExpanded = {};
        }
      });

      this.resetChatWelcomeMessage();

      if (failedUrls.length >= resources.length) {
        this.loadError = "全部内容加载失败，请确认后端服务已启动。";
      } else if (failedUrls.length > 0) {
        this.loadError = "部分内容加载失败，页面已展示可用数据。";
      }

      this.$nextTick(() => {
        this.setupRevealObserver();
        this.bindProjectCarouselScroll();
        this.bindStackCarouselScroll();
      });
    },
    handleScroll() {
      this.navScrolled = window.scrollY > 50;
    },
    handleResize() {
      this.viewportWidth = window.innerWidth;
      const nextIsMobile = window.innerWidth < 768;
      if (nextIsMobile !== this.isMobile) {
        this.isMobile = nextIsMobile;
        this.mobileMenuOpen = false;
      }
      this.$nextTick(() => {
        this.bindProjectCarouselScroll();
        this.updateProjectCarouselControls();
        this.bindStackCarouselScroll();
        this.updateStackCarouselControls();
      });
    },
    scrollToSection(sectionId) {
      const target = document.getElementById(sectionId);
      if (!target) {
        return;
      }
      const top = target.getBoundingClientRect().top + window.scrollY - 72;
      window.scrollTo({ top: Math.max(top, 0), behavior: "smooth" });
      this.mobileMenuOpen = false;
    },
    openResumeFromMobileMenu() {
      this.mobileMenuOpen = false;
      this.resumeOpen = true;
    },
    projectDetailHref(project) {
      const source = project && typeof project === "object" ? project : {};
      const routeSlug = String(source.route_slug ?? source.routeSlug ?? "").trim();
      if (routeSlug) {
        return `/projects/${encodeURIComponent(routeSlug)}`;
      }

      const detailRoute = String(source.detail_route ?? source.detailRoute ?? source.link ?? "").trim();
      if (detailRoute) {
        return detailRoute;
      }

      const rawId = source.id;
      if (rawId !== undefined && rawId !== null) {
        const normalizedId = String(rawId).trim();
        if (normalizedId) {
          return `/project.html?id=${encodeURIComponent(normalizedId)}`;
        }
      }

      return "#projects";
    },
    openProjectLink(link) {
      if (!link || link.startsWith("#")) {
        return;
      }
      window.open(link, "_blank", "noopener,noreferrer");
    },
    scrollProjectCarousel(direction) {
      const track = this.$refs.projectCarouselTrack;
      if (!track || this.activeProjectLayout !== "carousel") {
        return;
      }
      const row = track.querySelector(".project-carousel-row");
      const card = row ? row.querySelector("a, article") : null;
      const computedRow = row ? window.getComputedStyle(row) : null;
      const gapCandidates = [computedRow ? computedRow.gap : "", computedRow ? computedRow.columnGap : ""];
      let gap = 0;
      for (const candidate of gapCandidates) {
        const parsed = Number.parseFloat(String(candidate || "").replace("px", ""));
        if (Number.isFinite(parsed)) {
          gap = parsed;
          break;
        }
      }
      const cardWidth = card ? card.getBoundingClientRect().width : track.clientWidth;
      const stepDistance = Math.max(cardWidth + gap, 1);
      const cardsPerPage = this.viewportWidth < 768 ? 1 : 2;
      const pageDistance = Math.max(stepDistance * cardsPerPage, 1);
      const currentPage = Math.round(track.scrollLeft / pageDistance);
      const targetPage = direction === "left" ? currentPage - 1 : currentPage + 1;
      this.animateProjectCarouselTo(targetPage * pageDistance);
    },
    showToast(message) {
      this.toastMessage = message;
      this.toastVisible = true;
      if (this.toastTimer) {
        clearTimeout(this.toastTimer);
      }
      this.toastTimer = setTimeout(() => {
        this.toastVisible = false;
      }, 3000);
    },
    setupRevealObserver() {
      if (this.revealObserver) {
        this.revealObserver.disconnect();
      }

      const elements = document.querySelectorAll(".reveal-item");
      if (elements.length === 0) {
        return;
      }

      this.revealObserver = new IntersectionObserver(
        (entries, observer) => {
          for (const entry of entries) {
            if (entry.isIntersecting) {
              entry.target.classList.remove("opacity-0", "translate-y-5");
              entry.target.classList.add("opacity-100", "translate-y-0");
              observer.unobserve(entry.target);
            }
          }
        },
        {
          threshold: 0.15,
          rootMargin: "0px 0px -10% 0px"
        }
      );

      for (const element of elements) {
        this.revealObserver.observe(element);
      }
    },
    async submitMessage() {
      if (this.messageSubmitting) {
        return;
      }
      this.messageSubmitting = true;
      try {
        const payload = {
          name: String(this.messageForm.name || "").trim(),
          email: String(this.messageForm.email || "").trim(),
          content: String(this.messageForm.content || "").trim()
        };

        const res = await this.fetchApi("/api/messages", {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify(payload)
        });

        if (res.status === 429) {
          this.showToast("提交过于频繁，请稍后再试。");
          return;
        }

        if (!res.ok) {
          let message = "留言发送失败，请稍后重试。";
          try {
            const data = await res.json();
            if (data && data.detail) {
              message = String(data.detail);
            }
          } catch (parseErr) {
            // Keep default message.
          }
          this.showToast(message);
          return;
        }

        this.showToast("留言已发送，我会尽快回复。");
        try {
          const data = await res.clone().json();
          if (data && typeof data.message === "string" && data.message.trim()) {
            this.showToast(data.message.trim());
          }
        } catch (parseErr) {
          // Keep default success message.
        }

        this.messageForm = { name: "", email: "", content: "" };
      } catch (err) {
        this.showToast("网络异常，请检查连接后重试。");
      } finally {
        this.messageSubmitting = false;
      }
    },
    toggleChat() {
      this.chatOpen = !this.chatOpen;
      if (this.chatOpen) {
        this.$nextTick(() => this.scrollChatToBottom());
      }
    },
    async sendChat() {
      if (this.chatSending) {
        return;
      }
      const message = String(this.chatInput || "").trim();
      if (!message) {
        return;
      }

      this.chatMessages.push({ role: "user", text: message });
      this.chatInput = "";

      const assistantMsg = createPendingAssistantChatMessage();
      this.chatMessages.push(assistantMsg);
      this.chatSending = true;
      this.$nextTick(() => this.scrollChatToBottom());

      try {
        const res = await this.fetchApi("/api/chat/stream", {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({ message })
        });

        if (!res.ok || !res.body) {
          throw new Error("chat_stream_unavailable");
        }

        const reader = res.body.getReader();
        const decoder = new TextDecoder("utf-8");
        let buffer = "";

        while (true) {
          const { value, done } = await reader.read();
          if (done) {
            break;
          }

          buffer += decoder.decode(value, { stream: true });
          let index = buffer.indexOf("\n\n");
          while (index !== -1) {
            const block = buffer.slice(0, index).trim();
            buffer = buffer.slice(index + 2);
            this.consumeSseBlock(block, assistantMsg);
            index = buffer.indexOf("\n\n");
          }
        }

        if (buffer.trim()) {
          this.consumeSseBlock(buffer.trim(), assistantMsg);
        }
        assistantMsg.pending = false;
        assistantMsg.meta = "";
        if (!assistantMsg.text.trim()) {
          assistantMsg.text = "我暂时没有拿到有效回复。你可以换个问法，或者直接点上面的推荐问题。";
        }
      } catch (err) {
        assistantMsg.pending = false;
        assistantMsg.meta = "";
        assistantMsg.text = "当前无法连接到知识库回答服务。稍后再试，或先问我项目、技术栈、求职方向这类问题。";
      } finally {
        assistantMsg.pending = false;
        this.chatSending = false;
        this.$nextTick(() => this.scrollChatToBottom());
      }
    },
    consumeSseBlock(block, assistantMsg) {
      if (!block) {
        return;
      }

      let eventName = "message";
      const dataLines = [];
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) {
          eventName = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice(5).trim());
        }
      }

      const dataText = dataLines.join("\n");
      if (eventName === "end" && dataText === "[DONE]") {
        return;
      }

      if (!dataText) {
        return;
      }

      try {
        const payload = JSON.parse(dataText);
        if (payload && payload.delta) {
          assistantMsg.pending = false;
          assistantMsg.meta = "";
          assistantMsg.text += String(payload.delta);
          this.$nextTick(() => this.scrollChatToBottom());
        }
      } catch (err) {
        // Ignore non-json events.
      }
    },
    scrollChatToBottom() {
      const panel = this.$refs.chatScroll;
      if (panel) {
        panel.scrollTop = panel.scrollHeight;
      }
    }
  },
  async mounted() {
    this.viewportWidth = window.innerWidth;
    this.isMobile = window.innerWidth < 768;

    window.addEventListener("scroll", this.handleScroll, { passive: true });
    window.addEventListener("resize", this.handleResize);
    this.handleScroll();

    await this.refreshPublicData();
    this.$nextTick(() => {
      requestAnimationFrame(() => {
        this.heroEntered = true;
      });
      this.setupRevealObserver();
      this.bindProjectCarouselScroll();
      this.bindStackCarouselScroll();
    });
  },
  beforeUnmount() {
    window.removeEventListener("scroll", this.handleScroll);
    window.removeEventListener("resize", this.handleResize);
    this.setPageScrollLock(false);
    this.unbindProjectCarouselScroll();
    this.unbindStackCarouselScroll();
    if (this.revealObserver) {
      this.revealObserver.disconnect();
    }
    if (this.toastTimer) {
      clearTimeout(this.toastTimer);
    }
  }
}).mount("#app");
