import { useEffect, useRef, useState, type FormEvent } from "react";
import { Loader2, Sparkles, X } from "lucide-react";
import { api } from "./api";

interface Status {
  provider: string;
  model: string;
  has_key: boolean;
  source: string;
}

export function AISettings({ close }: { close: () => void }) {
  const [status, setStatus] = useState<Status>();
  const [provider, setProvider] = useState("openai");
  const [model, setModel] = useState("");
  const [key, setKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [models, setModels] = useState<string[]>([]);
  const [operation, setOperation] = useState("");
  const dialog = useRef<HTMLElement>(null);
  useEffect(() => {
    dialog.current?.focus();
    const controller = new AbortController();
    api<Status>("/ai/settings", { signal: controller.signal })
      .then((value) => {
        setStatus(value);
        setProvider(value.provider);
        setModel(value.model);
      })
      .catch((e: unknown) => {
        if (!controller.signal.aborted)
          setError(e instanceof Error ? e.message : "读取失败");
      });
    return () => controller.abort();
  }, []);
  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await api<Status>("/ai/settings", {
        method: "PUT",
        body: JSON.stringify({
          provider,
          model: model.trim(),
          api_key: key.trim(),
        }),
      });
      setStatus(result);
      setKey("");
      setNotice("已加密保存到当前账号，刷新、重新登录和服务重启后保留。");
    } catch (e) {
      setError(e instanceof Error ? e.message : "保存失败");
    } finally {
      setBusy(false);
    }
  }
  async function clear() {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await api("/ai/settings", { method: "DELETE" });
      const result = await api<Status>("/ai/settings");
      setStatus(result);
      setProvider(result.provider);
      setModel(result.model);
      setKey("");
      setModels([]);
      setNotice("已清除账号配置。若服务端设置了默认配置，将使用默认配置。");
    } catch (e) {
      setError(e instanceof Error ? e.message : "清除失败");
    } finally {
      setBusy(false);
    }
  }
  const preserveKey =
    status?.source === "account" &&
    status.provider === provider &&
    status.has_key;
  async function probe(action: "models" | "test") {
    setBusy(true);
    setOperation(action);
    setError("");
    setNotice("");
    try {
      if (action === "models") {
        const result = await api<{ models: string[] }>("/ai/settings/models", {
          method: "POST",
          body: JSON.stringify({ provider, api_key: key.trim() }),
        });
        setModels(result.models);
        if (!result.models.includes(model)) setModel(result.models[0] ?? "");
        setNotice(
          `已获取 ${result.models.length} 个模型，请选择文本对话模型并测试。`,
        );
      } else {
        const result = await api<{ ok: boolean; latency_ms: number }>(
          "/ai/settings/test",
          {
            method: "POST",
            body: JSON.stringify({ provider, model, api_key: key.trim() }),
          },
        );
        setNotice(
          `连接成功 · ${model} · ${result.latency_ms} ms（当前表单，保存后生效）`,
        );
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "请求失败，请重试");
    } finally {
      setBusy(false);
      setOperation("");
    }
  }
  return (
    <div
      className="modal-backdrop"
      onClick={() => {
        if (!busy) close();
      }}
    >
      <section
        ref={dialog}
        tabIndex={-1}
        className="modal ai-settings-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="ai-settings-title"
        onClick={(e) => e.stopPropagation()}
        onKeyDown={(e) => {
          if (e.key === "Escape" && !busy) close();
          if (e.key === "Tab") {
            const fields = dialog.current?.querySelectorAll<HTMLElement>(
              "button:not(:disabled), input, select",
            );
            if (!fields?.length) return;
            const first = fields[0],
              last = fields[fields.length - 1];
            if (
              e.shiftKey &&
              (document.activeElement === first ||
                document.activeElement === dialog.current)
            ) {
              e.preventDefault();
              last.focus();
            } else if (!e.shiftKey && document.activeElement === last) {
              e.preventDefault();
              first.focus();
            }
          }
        }}
      >
        <button
          className="modal-close"
          aria-label="关闭 AI 设置"
          disabled={busy}
          onClick={close}
        >
          <X size={19} />
        </button>
        <span className="modal-icon">
          <Sparkles size={23} />
        </span>
        <h2 id="ai-settings-title">AI 设置</h2>
        <p>
          填写你的模型服务配置，保存后即可生成。
          <br />
          密钥在服务端加密保存，默认按账号保留，页面不会回显。
        </p>
        <form onSubmit={save}>
          <label>
            模型服务商
            <select
              disabled={busy || !status}
              value={provider}
              onChange={(e) => {
                setProvider(e.target.value);
                setModel("");
                setModels([]);
                setKey("");
                setNotice("");
                setError("");
              }}
            >
              <option value="openai">OpenAI</option>
              <option value="deepseek">DeepSeek</option>
              <option value="moonshot">Moonshot（月之暗面）</option>
            </select>
          </label>
          <label>
            模型名称
            <select
              required
              value={model}
              onChange={(e) => {
                setModel(e.target.value);
                setNotice("");
                setError("");
              }}
              disabled={busy || !status}
            >
              <option value="">请先填写密钥并获取模型列表</option>
              {Array.from(new Set([model, ...models].filter(Boolean))).map(
                (id) => (
                  <option key={id} value={id}>
                    {id}
                  </option>
                ),
              )}
            </select>
          </label>
          <label>
            API Key
            <input
              type="password"
              required={!preserveKey}
              maxLength={4096}
              autoComplete="new-password"
              spellCheck={false}
              value={key}
              onChange={(e) => {
                setKey(e.target.value);
                setNotice("");
                setError("");
              }}
              placeholder={
                preserveKey ? "已设置；留空保留原密钥" : "填写你的 API Key"
              }
              disabled={busy || !status}
            />
          </label>
          <div className="settings-actions">
            <button
              type="button"
              disabled={busy || !status || (!key.trim() && !preserveKey)}
              onClick={() => void probe("models")}
            >
              {operation === "models" ? "获取中…" : "获取模型列表"}
            </button>
            <button
              type="button"
              disabled={
                busy || !status || !model || (!key.trim() && !preserveKey)
              }
              onClick={() => void probe("test")}
            >
              {operation === "test" ? "测试中…" : "测试连接"}
            </button>
          </div>
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          {notice && (
            <p role="status" className="settings-notice">
              {notice}
            </p>
          )}
          <button
            className="primary settings-submit"
            disabled={busy || !status || !model}
          >
            {busy ? <Loader2 size={16} className="spin" /> : null}保存配置
          </button>
        </form>
        {status?.source === "account" && (
          <button className="revoke-share" disabled={busy} onClick={clear}>
            清除已保存配置
          </button>
        )}
        <p className="settings-footnote">
          密钥不会写入浏览器存储。保存不调用模型；测试连接只发送固定短提示，可能产生少量费用，不发送文档。实际写作时才会发送文档内容。
        </p>
      </section>
    </div>
  );
}
