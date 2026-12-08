import { useEffect, useRef, useState, type FormEvent } from "react";
import { EditorContent, useEditor, type Editor } from "@tiptap/react";
import {
  ArrowLeft,
  ArrowRight,
  Bold,
  Check,
  ChevronDown,
  ChevronRight,
  Cloud as CloudCheck,
  FileText,
  FolderOpen,
  Heading2,
  ImagePlus,
  Italic,
  List,
  ListOrdered,
  Loader2,
  LogOut,
  Menu,
  Plus,
  Quote,
  Redo2,
  Search,
  Share2,
  Sparkles,
  Trash2,
  Undo2,
  X,
  PanelRightClose,
  Copy,
  Download,
} from "lucide-react";
import { api, ApiError } from "./api";
import { AISettings } from "./AISettings";
import { Autosave, type SaveState } from "./autosave";
import { extensions, sharedContent } from "./editor";
import { useWorkspace } from "./store";
import type { Document, Draft, Preview, Summary, User } from "./types";

const message = (error: unknown) =>
  error instanceof Error ? error.message : "操作失败，请重试";
const formatDate = (value: string) =>
  new Intl.DateTimeFormat("zh-CN", { month: "short", day: "numeric" }).format(
    new Date(value),
  );

function Brand() {
  return (
    <div className="brand">
      <span className="brand-mark">
        <FileText size={23} />
      </span>
      <span>
        纸间<span className="brand-en">PAPERPLANE</span>
      </span>
    </div>
  );
}

function Auth({ onLogin }: { onLogin: (user: User) => void }) {
  const [register, setRegister] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const data = Object.fromEntries(new FormData(event.currentTarget));
    try {
      onLogin(
        await api<User>(`/auth/${register ? "register" : "login"}`, {
          method: "POST",
          body: JSON.stringify(data),
        }),
      );
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="auth-layout">
      <section className="auth-story">
        <Brand />
        <div>
          <span className="eyebrow">A LITTLE SPACE FOR BIG IDEAS</span>
          <h1>
            让想法落在纸上，
            <br />
            让灵感自由生长。
          </h1>
          <p>
            从一页空白开始。用流畅的编辑和恰到好处的 AI，
            <br />
            把零散的思绪，变成值得分享的作品。
          </p>
          <div className="story-note">
            <span className="note-tag">灵感便笺</span>
            <h3>好的想法，需要一个开始。</h3>
            <p>
              记录、整理、表达。
              <br />
              下一篇精彩，正在你笔下。
            </p>
            <span className="note-line" />
            <span className="note-line short" />
            <Sparkles className="note-star" size={32} />
          </div>
        </div>
        <small>你的文档，你的空间。</small>
      </section>
      <main className="auth-main">
        <div className="auth-card">
          <span className="tiny-label">欢迎来到纸间</span>
          <h2>{register ? "开启你的创作空间" : "很高兴，再次见面"}</h2>
          <p>
            {register
              ? "创建账号，让每个想法都有归处。"
              : "登录账号，继续未完成的灵感。"}
          </p>
          <form onSubmit={submit}>
            {register && (
              <label>
                你的称呼
                <input
                  name="name"
                  required
                  maxLength={60}
                  autoComplete="name"
                  placeholder="怎么称呼你？"
                />
              </label>
            )}
            <label>
              邮箱地址
              <input
                name="email"
                type="email"
                required
                autoComplete="email"
                placeholder="you@example.com"
              />
            </label>
            <label>
              密码
              <input
                name="password"
                type="password"
                minLength={8}
                maxLength={128}
                required
                autoComplete={register ? "new-password" : "current-password"}
                placeholder="至少 8 位字符"
              />
            </label>
            {error && (
              <p role="alert" className="error">
                {error}
              </p>
            )}
            <button className="primary auth-submit" disabled={busy}>
              {busy ? (
                <Loader2 className="spin" size={17} />
              ) : (
                <>
                  {register ? "创建账号" : "登录纸间"}
                  <ArrowRight size={17} />
                </>
              )}
            </button>
          </form>
          <div className="auth-switch">
            {register ? "已经有账号？" : "第一次来到这里？"}
            <button
              onClick={() => {
                setRegister(!register);
                setError("");
              }}
            >
              {register ? "去登录" : "创建账号"}
            </button>
          </div>
          <div className="auth-caption">
            <Check size={14} /> 私有文档 · 自动保存 · 智能写作
          </div>
        </div>
      </main>
    </div>
  );
}

function SharedPage({ token }: { token: string }) {
  const [doc, setDoc] = useState<Document>();
  const [error, setError] = useState("");
  const editor = useEditor({ extensions, editable: false });
  useEffect(() => {
    api<Document>(`/shares/${token}`)
      .then(setDoc)
      .catch((e) => setError(message(e)));
  }, [token]);
  useEffect(() => {
    if (doc && editor)
      editor.commands.setContent(sharedContent(doc.content, token));
  }, [doc, editor, token]);
  return (
    <div className="shared-page">
      <header>
        <Brand />
        <span>
          <Share2 size={15} /> 只读分享
        </span>
      </header>
      {error ? (
        <div className="blank-state">
          <h2>暂时无法打开这份文档</h2>
          <p role="alert">{error}</p>
          <a href="/">返回纸间</a>
        </div>
      ) : doc ? (
        <article className="shared-paper">
          <span className="eyebrow">SHARED DOCUMENT</span>
          <h1>{doc.title}</h1>
          <p className="doc-meta">
            更新于 {formatDate(doc.updated_at)} · 只读文档
          </p>
          <EditorContent editor={editor} />
        </article>
      ) : (
        <div className="loading">
          <Loader2 className="spin" />
          正在打开文档…
        </div>
      )}
    </div>
  );
}

function Toolbar({
  editor,
  upload,
}: {
  editor: Editor | null;
  upload: (file: File) => void;
}) {
  const input = useRef<HTMLInputElement>(null);
  const controls = [
    {
      label: "撤销",
      icon: Undo2,
      action: () => editor?.chain().focus().undo().run(),
    },
    {
      label: "重做",
      icon: Redo2,
      action: () => editor?.chain().focus().redo().run(),
    },
    {
      label: "二级标题",
      icon: Heading2,
      active: editor?.isActive("heading"),
      action: () => editor?.chain().focus().toggleHeading({ level: 2 }).run(),
    },
    {
      label: "加粗",
      icon: Bold,
      active: editor?.isActive("bold"),
      action: () => editor?.chain().focus().toggleBold().run(),
    },
    {
      label: "斜体",
      icon: Italic,
      active: editor?.isActive("italic"),
      action: () => editor?.chain().focus().toggleItalic().run(),
    },
    {
      label: "无序列表",
      icon: List,
      active: editor?.isActive("bulletList"),
      action: () => editor?.chain().focus().toggleBulletList().run(),
    },
    {
      label: "有序列表",
      icon: ListOrdered,
      active: editor?.isActive("orderedList"),
      action: () => editor?.chain().focus().toggleOrderedList().run(),
    },
    {
      label: "引用",
      icon: Quote,
      active: editor?.isActive("blockquote"),
      action: () => editor?.chain().focus().toggleBlockquote().run(),
    },
  ];
  return (
    <div className="toolbar">
      {controls.map(({ label, icon: Icon, action, active }) => (
        <button
          key={label}
          aria-label={label}
          title={label}
          className={active ? "active" : ""}
          onClick={action}
        >
          <Icon size={17} />
        </button>
      ))}
      <span className="toolbar-divider" />
      <button
        aria-label="上传图片"
        title="上传图片"
        onClick={() => input.current?.click()}
      >
        <ImagePlus size={18} />
      </button>
      <input
        ref={input}
        hidden
        type="file"
        accept="image/png,image/jpeg,image/webp"
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) upload(file);
          e.target.value = "";
        }}
      />
      <span className="toolbar-hint">让想法，自由表达</span>
    </div>
  );
}

function Workspace({ user, onLogout }: { user: User; onLogout: () => void }) {
  const [documents, setDocuments] = useState<Summary[]>([]);
  const [doc, setDoc] = useState<Document>();
  const [title, setTitle] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saveState, setSaveState] = useState<SaveState>("saved");
  const [sharePath, setSharePath] = useState("");
  const [shareOpen, setShareOpen] = useState(false);
  const [shareBusy, setShareBusy] = useState(false);
  const [preview, setPreview] = useState<Preview>();
  const [aiBusy, setAiBusy] = useState(false);
  const [aiError, setAiError] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [aiAction, setAiAction] = useState("polish");
  const [mobileNav, setMobileNav] = useState(false);
  const [editorRevision, setEditorRevision] = useState(0);
  const saver = useRef<Autosave<Draft> | undefined>(undefined);
  const titleRef = useRef("");
  const revision = useRef(0);
  const previewRevision = useRef(-1);
  const controller = useRef<AbortController | undefined>(undefined);
  const docRef = useRef<Document | undefined>(undefined);
  const { query, setQuery, aiOpen, toggleAI } = useWorkspace();
  const editor = useEditor({
    extensions,
    editorProps: {
      attributes: {
        "aria-label": "文档正文",
        "data-placeholder": "从这里开始，写下你的第一个想法…",
      },
    },
    onUpdate: ({ editor: current }) => {
      revision.current += 1;
      setEditorRevision(revision.current);
      saver.current?.update({
        title: titleRef.current || "无标题文档",
        content: current.getJSON(),
      });
    },
  });

  async function loadList() {
    setDocuments(await api<Summary[]>("/documents"));
  }
  useEffect(() => {
    loadList()
      .catch((e) => setError(message(e)))
      .finally(() => setLoading(false));
  }, []);
  useEffect(() => {
    const unload = (event: BeforeUnloadEvent) => {
      if (saver.current?.dirty) {
        event.preventDefault();
        event.returnValue = "";
      }
    };
    window.addEventListener("beforeunload", unload);
    return () => {
      window.removeEventListener("beforeunload", unload);
      saver.current?.dispose();
      controller.current?.abort();
    };
  }, []);

  function canLeave() {
    if (!saver.current?.dirty) return true;
    setError("当前文档尚未保存。请先重试保存，或下载草稿并重新载入。");
    return false;
  }
  function openDocument(next: Document) {
    saver.current?.dispose();
    controller.current?.abort();
    docRef.current = next;
    setDoc(next);
    setTitle(next.title);
    titleRef.current = next.title;
    setPreview(undefined);
    setAiBusy(false);
    setAiError("");
    setShareOpen(false);
    setSharePath("");
    setError("");
    revision.current = 0;
    setEditorRevision(0);
    editor?.commands.setContent(next.content, { emitUpdate: false });
    setSaveState("saved");
    saver.current = new Autosave(
      next.version,
      async (draft, version) => {
        const saved = await api<Document>(`/documents/${next.id}`, {
          method: "PATCH",
          body: JSON.stringify({ ...draft, version }),
        });
        if (docRef.current?.id === next.id) {
          docRef.current = saved;
          setDocuments((items) => [
            saved,
            ...items.filter((item) => item.id !== saved.id),
          ]);
        }
        return saved.version;
      },
      (state, e) => {
        setSaveState(state);
        if (e) setError(message(e));
        else if (state === "saved") setError("");
      },
    );
    setMobileNav(false);
  }
  async function select(id: string) {
    if (!canLeave()) return;
    try {
      openDocument(await api<Document>(`/documents/${id}`));
    } catch (e) {
      setError(message(e));
    }
  }
  async function create() {
    if (!canLeave()) return;
    try {
      const created = await api<Document>("/documents", {
        method: "POST",
        body: JSON.stringify({ title: "无标题文档" }),
      });
      setDocuments((items) => [created, ...items]);
      openDocument(created);
    } catch (e) {
      setError(message(e));
    }
  }
  async function remove() {
    if (
      !doc ||
      !canLeave() ||
      !window.confirm(`删除“${title}”？此操作无法撤销。`)
    )
      return;
    try {
      await api(`/documents/${doc.id}`, { method: "DELETE" });
      saver.current?.dispose();
      saver.current = undefined;
      docRef.current = undefined;
      setDoc(undefined);
      setDocuments((items) => items.filter((item) => item.id !== doc.id));
    } catch (e) {
      setError(message(e));
    }
  }
  async function logout() {
    if (canLeave()) {
      try {
        await api("/auth/logout", { method: "POST" });
        onLogout();
      } catch (e) {
        setError(message(e));
      }
    }
  }
  async function upload(file: File) {
    if (!doc || !editor) return;
    if (file.size > 5 * 1024 * 1024) {
      setError("图片不能超过 5 MB");
      return;
    }
    const id = doc.id;
    const data = new FormData();
    data.append("file", file);
    try {
      const result = await api<{ url: string }>(`/documents/${id}/files`, {
        method: "POST",
        body: data,
      });
      if (docRef.current?.id === id)
        editor.chain().focus().setImage({ src: result.url }).run();
    } catch (e) {
      setError(message(e));
    }
  }
  async function makeShare() {
    if (!doc || saver.current?.dirty) {
      setError("请等待文档保存后再分享");
      return;
    }
    setShareBusy(true);
    try {
      const result = await api<{ path: string }>(`/documents/${doc.id}/share`, {
        method: "POST",
      });
      setSharePath(`${location.origin}${result.path}`);
    } catch (e) {
      setError(message(e));
    } finally {
      setShareBusy(false);
    }
  }
  async function revokeShare() {
    if (!doc) return;
    setShareBusy(true);
    try {
      await api(`/documents/${doc.id}/share`, { method: "DELETE" });
      setSharePath("");
      setShareOpen(false);
    } catch (e) {
      setError(message(e));
    } finally {
      setShareBusy(false);
    }
  }
  function downloadDraft() {
    const blob = new Blob(
      [
        JSON.stringify(
          { title: titleRef.current, content: editor?.getJSON() },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    );
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "纸间-本地草稿.json";
    a.click();
    URL.revokeObjectURL(url);
  }
  async function reload() {
    if (
      !doc ||
      !window.confirm("请先下载本地草稿。重新载入会丢弃未保存修改，是否继续？")
    )
      return;
    try {
      openDocument(await api<Document>(`/documents/${doc.id}`));
    } catch (e) {
      setError(message(e));
    }
  }
  async function generate() {
    if (!doc || !saver.current || saver.current.dirty) {
      setAiError("请先等待文档保存完成");
      return;
    }
    setPreview(undefined);
    setAiError("");
    setAiBusy(true);
    previewRevision.current = revision.current;
    controller.current?.abort();
    const abort = new AbortController();
    controller.current = abort;
    try {
      const response = await fetch(`/api/documents/${doc.id}/ai`, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: aiAction,
          version: saver.current.currentVersion,
        }),
        signal: abort.signal,
      });
      if (!response.ok) {
        const body = await response.json();
        throw new Error(
          typeof body.detail === "string" ? body.detail : "生成失败",
        );
      }
      if (!response.body) throw new Error("浏览器不支持流式响应");
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let received = false;
      while (true) {
        const part = await reader.read();
        buffer += decoder.decode(part.value, { stream: !part.done });
        let boundary: number;
        while ((boundary = buffer.indexOf("\n\n")) >= 0) {
          const event = buffer.slice(0, boundary);
          buffer = buffer.slice(boundary + 2);
          const data = event
            .split("\n")
            .find((line) => line.startsWith("data: "));
          if (data) {
            const payload = JSON.parse(data.slice(6));
            if (event.includes("event: error")) throw new Error(payload.detail);
            if (event.includes("event: preview")) {
              setPreview(payload as Preview);
              received = true;
            }
          }
        }
        if (part.done) break;
      }
      if (!received) throw new Error("生成中断，请重试");
    } catch (e) {
      if (!abort.signal.aborted) setAiError(message(e));
    } finally {
      if (!abort.signal.aborted) setAiBusy(false);
    }
  }
  async function acceptPreview() {
    if (!preview || !doc || !editor || !saver.current) return;
    if (
      revision.current !== previewRevision.current ||
      saver.current.dirty ||
      saver.current.currentVersion !== preview.version
    ) {
      setAiError("正文已变化，请重新生成，避免覆盖新内容");
      return;
    }
    try {
      const latest = await api<Document>(`/documents/${doc.id}`);
      if (
        latest.version !== preview.version ||
        revision.current !== previewRevision.current ||
        saver.current.dirty
      )
        throw new Error("文档已变化，请重新生成");
      // A single editor transaction preserves undo; autosave still enforces the server version.
      editor
        .chain()
        .focus()
        .selectAll()
        .insertContent(preview.content.content ?? [])
        .run();
      // Persist the accepted preview immediately. The update transaction has
      // already queued the new draft, so this bypasses only the debounce wait.
      await saver.current.flush();
      setPreview(undefined);
    } catch (e) {
      setAiError(message(e));
    }
  }
  const filtered = documents.filter((item) =>
    `${item.title} ${item.plain_text}`
      .toLowerCase()
      .includes(query.toLowerCase()),
  );
  const savedLabels: Record<SaveState, string> = {
    saved: "已保存",
    pending: "等待保存",
    saving: "保存中…",
    error: "保存失败",
    conflict: "版本冲突",
  };
  const words = editor?.getText().replace(/\s/g, "").length ?? 0;
  const stalePreview =
    preview &&
    (previewRevision.current !== editorRevision ||
      saver.current?.currentVersion !== preview.version);

  return (
    <div className="workspace">
      <aside className={`sidebar ${mobileNav ? "mobile-open" : ""}`}>
        <Brand />
        <div className="space-switch">
          <span className="space-avatar">{user.name.slice(0, 1)}</span>
          <div>
            <strong>{user.name}的空间</strong>
            <small>个人工作空间</small>
          </div>
          <ChevronDown size={15} />
        </div>
        <button className="new-document primary" onClick={create}>
          <Plus size={18} />
          新建文档<span>+</span>
        </button>
        <div className="nav-section">工作空间</div>
        <button
          className="nav-item selected"
          onClick={() => {
            setQuery("");
            if (canLeave()) {
              setDoc(undefined);
              docRef.current = undefined;
              saver.current?.dispose();
              saver.current = undefined;
            }
          }}
        >
          <FolderOpen size={18} />
          我的文档<span>{documents.length}</span>
        </button>
        <div className="nav-section recent-label">最近文档</div>
        <div className="recent-documents">
          {documents.slice(0, 6).map((item) => (
            <button
              key={item.id}
              className={`recent-item ${doc?.id === item.id ? "current" : ""}`}
              onClick={() => select(item.id)}
            >
              <FileText size={15} />
              <span>{item.title}</span>
            </button>
          ))}
          {documents.length === 0 && (
            <p className="sidebar-empty">你的第一份文档，将从这里开始。</p>
          )}
        </div>
        <div className="sidebar-bottom">
          <div className="tip-card">
            <Sparkles size={19} />
            <strong>给灵感一点助力</strong>
            <p>
              用 AI 润色表达、梳理要点，
              <br />
              把时间留给更好的想法。
            </p>
          </div>
          <div className="profile">
            <span className="profile-avatar">{user.name.slice(0, 1)}</span>
            <div>
              <strong>{user.name}</strong>
              <small>个人账号</small>
            </div>
            <button aria-label="退出登录" title="退出登录" onClick={logout}>
              <LogOut size={17} />
            </button>
          </div>
        </div>
      </aside>
      <div className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="mobile-menu"
              aria-label="打开导航"
              onClick={() => setMobileNav(!mobileNav)}
            >
              <Menu size={20} />
            </button>
            <span>工作空间</span>
            <ChevronRight size={13} />
            <strong>我的文档</strong>
            {doc && (
              <>
                <ChevronRight size={13} />
                <span className="breadcrumb-title">{title}</span>
              </>
            )}
          </div>
          <div className="topbar-right">
            <button
              className="ai-settings-trigger"
              onClick={() => setSettingsOpen(true)}
            >
              <Sparkles size={15} />
              AI 设置
            </button>
            <span className="private-indicator">
              <span />
              私有空间
            </span>
            <span className="avatar tiny">{user.name.slice(0, 1)}</span>
          </div>
        </header>
        {error && (
          <div className="error-banner" role="alert">
            <span>{error}</span>
            {(saveState === "error" || saveState === "conflict") && (
              <>
                <button onClick={downloadDraft}>
                  <Download size={14} />
                  下载草稿
                </button>
                <button onClick={reload}>重新载入</button>
                {saveState === "error" && (
                  <button onClick={() => saver.current?.retry()}>
                    重试保存
                  </button>
                )}
              </>
            )}
            <button aria-label="关闭提示" onClick={() => setError("")}>
              <X size={15} />
            </button>
          </div>
        )}
        {!doc ? (
          <main className="dashboard">
            <div className="page-heading">
              <div>
                <span className="eyebrow">YOUR CREATIVE SPACE</span>
                <h1>
                  我的文档<span className="heading-dot">.</span>
                </h1>
                <p>记录每一个想法，让灵感在这里发生。</p>
              </div>
              <button className="primary" onClick={create}>
                <Plus size={17} />
                新建文档
              </button>
            </div>
            <button className="welcome-card" onClick={create}>
              <div>
                <span className="welcome-pill">
                  <Sparkles size={13} />
                  从一个想法开始
                </span>
                <h2>下一篇精彩，由你书写。</h2>
                <p>
                  一份文档，容纳你的思考与灵感。
                  <br />
                  专注创作，其余交给纸间。
                </p>
                <span className="welcome-action">
                  创建一份新文档 <ArrowRight size={16} />
                </span>
              </div>
              <div className="paper-illustration" aria-hidden="true">
                <div className="decor-dot one" />
                <div className="decor-dot two" />
                <div className="mini-paper back" />
                <div className="mini-paper front">
                  <span className="paper-icon">
                    <FileText size={25} />
                  </span>
                  <i />
                  <i />
                  <i />
                  <i />
                  <span className="mini-ai">
                    <Sparkles size={16} />
                    一点灵感，无限可能
                  </span>
                </div>
                <Sparkles className="decor-spark" size={30} />
              </div>
            </button>
            <div className="list-controls">
              <div className="list-tabs">
                <button className="tab active">
                  全部文档 <span>{documents.length}</span>
                </button>
              </div>
              <div className="search-box">
                <Search size={16} />
                <input
                  aria-label="搜索文档"
                  placeholder="搜索标题或内容…"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
                {query && (
                  <button aria-label="清除搜索" onClick={() => setQuery("")}>
                    <X size={14} />
                  </button>
                )}
              </div>
            </div>
            <div className="document-table">
              <div className="table-header">
                <span>文档名称</span>
                <span>最后更新</span>
                <span>所有者</span>
                <span />
              </div>
              {loading ? (
                <div className="loading">
                  <Loader2 className="spin" size={20} />
                  正在整理你的文档…
                </div>
              ) : filtered.length ? (
                filtered.map((item) => (
                  <button
                    className="document-row"
                    key={item.id}
                    onClick={() => select(item.id)}
                  >
                    <span className="document-name">
                      <span className="file-badge">
                        <FileText size={20} />
                      </span>
                      <span>
                        <strong>{item.title}</strong>
                        <small>
                          {item.plain_text.slice(0, 50) ||
                            "空白文档，等待你的灵感"}
                        </small>
                      </span>
                    </span>
                    <span className="updated-at">
                      {formatDate(item.updated_at)}
                    </span>
                    <span className="owner-cell">
                      <span className="avatar">{user.name.slice(0, 1)}</span>我
                    </span>
                    <ChevronRight size={16} />
                  </button>
                ))
              ) : (
                <div className="blank-state">
                  <span className="empty-icon">
                    <FileText size={30} />
                  </span>
                  <h3>
                    {query ? "没有找到相关文档" : "这里，等待你的第一个想法"}
                  </h3>
                  <p>
                    {query
                      ? "换个关键词，再找找看。"
                      : "新建一份文档，开启你的创作。"}
                  </p>
                  {!query && (
                    <button className="text-button" onClick={create}>
                      创建第一份文档 <ArrowRight size={15} />
                    </button>
                  )}
                </div>
              )}
            </div>
            <footer className="dashboard-footer">
              <span>每一个值得记录的瞬间，都有意义。</span>
              <span>纸间 · 让创作自然发生</span>
            </footer>
          </main>
        ) : (
          <main className="editor-layout">
            <div className="document-area">
              <div className="document-top">
                <button
                  className="back-button"
                  onClick={() => {
                    if (canLeave()) {
                      setDoc(undefined);
                      docRef.current = undefined;
                      saver.current?.dispose();
                      saver.current = undefined;
                    }
                  }}
                >
                  <ArrowLeft size={16} />
                  文档列表
                </button>
                <div className="doc-actions">
                  <span className={`save-state ${saveState}`} role="status">
                    {saveState === "saved" ? (
                      <CloudCheck size={15} />
                    ) : saveState === "saving" ? (
                      <Loader2 className="spin" size={15} />
                    ) : (
                      <span className="state-dot" />
                    )}
                    {savedLabels[saveState]}
                  </span>
                  <button
                    aria-label="删除文档"
                    title="删除文档"
                    onClick={remove}
                  >
                    <Trash2 size={16} />
                  </button>
                  <button
                    className="share-button"
                    onClick={() => setShareOpen(true)}
                  >
                    <Share2 size={15} />
                    分享
                  </button>
                  <button
                    className={`ai-toggle ${aiOpen ? "active" : ""}`}
                    onClick={toggleAI}
                  >
                    <Sparkles size={16} />
                    AI 助手
                  </button>
                </div>
              </div>
              <Toolbar editor={editor} upload={upload} />
              <div className="paper-scroll">
                <article className="document-paper">
                  <div className="paper-kicker">
                    <FileText size={14} />
                    自由记录，专注表达
                  </div>
                  <input
                    className="document-title"
                    aria-label="文档标题"
                    maxLength={200}
                    value={title}
                    placeholder="无标题文档"
                    onChange={(e) => {
                      setTitle(e.target.value);
                      titleRef.current = e.target.value;
                      revision.current += 1;
                      setEditorRevision(revision.current);
                      if (editor)
                        saver.current?.update({
                          title: e.target.value || "无标题文档",
                          content: editor.getJSON(),
                        });
                    }}
                  />
                  <div className="doc-meta">
                    创建于 {formatDate(doc.created_at)}
                    <span>·</span>仅自己可编辑
                  </div>
                  <EditorContent editor={editor} />
                </article>
              </div>
              <div className="editor-footer">
                <span>{words} 字</span>
                <span>正文自动保存至你的私有空间</span>
              </div>
            </div>
            {aiOpen && (
              <aside className="ai-panel">
                <header>
                  <span>
                    <Sparkles size={18} />
                    AI 写作助手
                  </span>
                  <button aria-label="收起 AI 助手" onClick={toggleAI}>
                    <PanelRightClose size={17} />
                  </button>
                </header>
                <div className="ai-panel-body">
                  <button
                    className="text-button"
                    onClick={() => setSettingsOpen(true)}
                  >
                    配置 API Key 与模型
                  </button>
                  <div className="ai-orb">
                    <Sparkles size={25} />
                  </div>
                  <h3>好想法，值得更好的表达</h3>
                  <p className="ai-intro">
                    帮你打磨文字、提炼重点，
                    <br />
                    陪你走过每一次灵感卡壳。
                  </p>
                  <div className="ai-label">你想如何处理这份文档？</div>
                  <div className="ai-options">
                    {[
                      {
                        value: "polish",
                        icon: "✧",
                        label: "润色表达",
                        text: "让文字更流畅、更清晰",
                      },
                      {
                        value: "summary",
                        icon: "≡",
                        label: "提炼摘要",
                        text: "快速梳理文档核心要点",
                      },
                      {
                        value: "translate",
                        icon: "A",
                        label: "翻译英文",
                        text: "让想法跨越语言边界",
                      },
                    ].map((option) => (
                      <button
                        key={option.value}
                        className={aiAction === option.value ? "chosen" : ""}
                        onClick={() => setAiAction(option.value)}
                      >
                        <span className="option-icon">{option.icon}</span>
                        <span>
                          <strong>{option.label}</strong>
                          <small>{option.text}</small>
                        </span>
                        {aiAction === option.value ? (
                          <Check size={16} />
                        ) : (
                          <ChevronRight size={15} />
                        )}
                      </button>
                    ))}
                  </div>
                  <button
                    className="primary generate"
                    disabled={aiBusy || saveState !== "saved"}
                    onClick={generate}
                  >
                    {aiBusy ? (
                      <Loader2 size={16} className="spin" />
                    ) : (
                      <Sparkles size={16} />
                    )}
                    {aiBusy ? "正在整理灵感…" : "开始生成"}
                  </button>
                  {aiBusy && (
                    <button
                      className="text-button cancel-ai"
                      onClick={() => {
                        controller.current?.abort();
                        setAiBusy(false);
                      }}
                    >
                      取消生成
                    </button>
                  )}
                  {aiError && (
                    <p className="error" role="alert">
                      {aiError}
                    </p>
                  )}
                  {preview && (
                    <div className="ai-preview">
                      <div className="preview-label">
                        <Sparkles size={14} />
                        生成预览
                      </div>
                      <p>{preview.text}</p>
                      {stalePreview && (
                        <p className="error">正文已变化，请重新生成。</p>
                      )}
                      <div>
                        <button onClick={() => setPreview(undefined)}>
                          放弃
                        </button>
                        <button
                          className="primary"
                          disabled={!!stalePreview}
                          onClick={acceptPreview}
                        >
                          接受并替换
                        </button>
                      </div>
                    </div>
                  )}
                  <div className="ai-note">
                    <span>✧</span>
                    <p>
                      AI 结果会先展示预览。
                      <br />
                      只有你确认后，才会修改正文。
                    </p>
                  </div>
                </div>
                <footer>AI 是助手，创作由你做主。</footer>
              </aside>
            )}
          </main>
        )}
      </div>
      {settingsOpen && <AISettings close={() => setSettingsOpen(false)} />}
      {shareOpen && (
        <div className="modal-backdrop" onClick={() => setShareOpen(false)}>
          <section
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="share-title"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              className="modal-close"
              aria-label="关闭分享"
              onClick={() => setShareOpen(false)}
            >
              <X size={19} />
            </button>
            <span className="modal-icon">
              <Share2 size={23} />
            </span>
            <h2 id="share-title">分享你的想法</h2>
            <p>
              拥有链接的人可查看本文档，无法编辑。
              <br />
              创建新链接会使之前的链接失效。
            </p>
            {sharePath ? (
              <>
                <label>
                  只读分享链接
                  <input aria-label="分享链接" readOnly value={sharePath} />
                </label>
                <button
                  className="primary"
                  onClick={() =>
                    navigator.clipboard
                      .writeText(sharePath)
                      .catch(() => setError("复制失败，请手动复制链接"))
                  }
                >
                  <Copy size={16} />
                  复制链接
                </button>
              </>
            ) : (
              <button
                className="primary"
                disabled={shareBusy}
                onClick={makeShare}
              >
                {shareBusy ? "创建中…" : "创建只读链接"}
              </button>
            )}
            <button
              className="revoke-share"
              disabled={shareBusy}
              onClick={revokeShare}
            >
              撤销本文档的所有分享
            </button>
          </section>
        </div>
      )}
    </div>
  );
}

export function App() {
  const [user, setUser] = useState<User>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const token = location.pathname.startsWith("/share/")
    ? location.pathname.slice(7)
    : "";
  useEffect(() => {
    if (token) {
      setLoading(false);
      return;
    }
    api<User>("/auth/me")
      .then(setUser)
      .catch((e) => {
        if (!(e instanceof ApiError && e.status === 401)) setError(message(e));
      })
      .finally(() => setLoading(false));
  }, [token]);
  if (token) return <SharedPage token={token} />;
  if (loading)
    return (
      <div className="app-loading">
        <Brand />
        <Loader2 className="spin" size={24} />
      </div>
    );
  if (error)
    return (
      <div className="blank-state">
        <Brand />
        <h2>暂时无法连接服务</h2>
        <p role="alert">{error}</p>
        <button className="primary" onClick={() => location.reload()}>
          重新连接
        </button>
      </div>
    );
  return user ? (
    <Workspace user={user} onLogout={() => setUser(undefined)} />
  ) : (
    <Auth onLogin={setUser} />
  );
}
