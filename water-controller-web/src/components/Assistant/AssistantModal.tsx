import { useCallback, useEffect, useState } from "react";
import {
  AssistantModalPrimitive,
  AssistantRuntimeProvider,
  ComposerPrimitive,
  MessagePrimitive,
  ThreadPrimitive,
  useExternalStoreRuntime,
} from "@assistant-ui/react";

type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
};

type ThreadSummary = {
  id: string;
  title: string;
  updated_at?: string | null;
};

const AGENT_URL: string = import.meta.env.VITE_AGENT_URL ?? "http://100.79.125.71:8000";
const THREAD_KEY = "agent_thread_id";

// crypto.randomUUID is only exposed in secure contexts (https/localhost);
// the app is also served over plain http on the LAN/tailnet, so fall back.
function newId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  if (typeof crypto !== "undefined" && typeof crypto.getRandomValues === "function") {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
    return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
  }
  return `${Date.now().toString(16)}-${Math.random().toString(16).slice(2, 10)}`;
}

function getThreadId(): string {
  let id = sessionStorage.getItem(THREAD_KEY);
  if (!id) {
    id = newId();
    sessionStorage.setItem(THREAD_KEY, id);
  }
  return id;
}

function rememberThread(id: string): void {
  sessionStorage.setItem(THREAD_KEY, id);
}

export default function AssistantModal() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [threadId, setThreadId] = useState<string>(getThreadId);
  const [threads, setThreads] = useState<ThreadSummary[]>([]);
  const [showThreads, setShowThreads] = useState(false);

  const loadThreads = useCallback(() => {
    fetch(`${AGENT_URL}/threads`)
      .then((res) => (res.ok ? res.json() : []))
      .then((list: ThreadSummary[]) => setThreads(list))
      .catch(() => {});
  }, []);

  // Rehydrate the conversation whenever the active thread changes (and on mount).
  useEffect(() => {
    let cancelled = false;
    setMessages([]);

    fetch(`${AGENT_URL}/threads/${threadId}/messages`)
      .then((res) => (res.ok ? res.json() : []))
      .then((history: ChatMessage[]) => {
        if (!cancelled) setMessages(history);
      })
      .catch(() => {}); // agent unreachable -> start with an empty chat

    return () => {
      cancelled = true;
    };
  }, [threadId]);

  useEffect(() => {
    loadThreads();
  }, [loadThreads]);

  const runtime = useExternalStoreRuntime({
    messages,
    isRunning,
    convertMessage: (m: ChatMessage) => ({
      id: m.id,
      role: m.role,
      content: m.content,
    }),
    onNew: async (message) => {
      const text = message.content
        .map((part) => (part.type === "text" ? part.text : ""))
        .join("\n")
        .trim();

      if (!text) return;

      setMessages((prev) => [...prev, { id: newId(), role: "user", content: text }]);
      setIsRunning(true);

      try {
        const res = await fetch(`${AGENT_URL}/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text, thread_id: threadId }),
        });

        if (!res.ok) {
          throw new Error(`Agent error: ${res.status} ${await res.text()}`);
        }

        const data = (await res.json()) as { reply: string };
        setMessages((prev) => [...prev, { id: newId(), role: "assistant", content: data.reply }]);
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err);
        setMessages((prev) => [...prev, { id: newId(), role: "assistant", content: `⚠️ ${msg}` }]);
      } finally {
        setIsRunning(false);
        loadThreads();
      }
    },
  });

  const handleNewChat = () => {
    const id = newId();
    rememberThread(id);
    setThreadId(id);
    setMessages([]);
    setShowThreads(false);
  };

  const handleSelectThread = (id: string) => {
    rememberThread(id);
    setThreadId(id);
    setShowThreads(false);
  };

  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <AssistantModalPrimitive.Root>
        <AssistantModalPrimitive.Anchor style={styles.anchor}>
          <AssistantModalPrimitive.Trigger asChild>
            <button type="button" aria-label="Open assistant" style={styles.trigger}>
              💧
            </button>
          </AssistantModalPrimitive.Trigger>
        </AssistantModalPrimitive.Anchor>

        <AssistantModalPrimitive.Content side="top" align="end" sideOffset={12} style={styles.panel}>
          <div style={styles.header}>
            <span style={styles.title}>Water assistant</span>
            <div style={styles.headerActions}>
              <button type="button" onClick={() => setShowThreads((v) => !v)} style={styles.headerButton}>
                History
              </button>
              <button type="button" onClick={handleNewChat} style={styles.headerButton}>
                New chat
              </button>
            </div>
          </div>

          {showThreads ? (
            <div style={styles.threadList}>
              {threads.length === 0 && <div style={styles.emptyList}>No conversations yet.</div>}
              {threads.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => handleSelectThread(t.id)}
                  style={{
                    ...styles.threadItem,
                    ...(t.id === threadId ? styles.threadItemActive : {}),
                  }}
                >
                  <span style={styles.threadItemTitle}>{t.title}</span>
                </button>
              ))}
            </div>
          ) : (
            <ThreadPrimitive.Root style={styles.thread}>
              <ThreadPrimitive.Viewport style={styles.viewport}>
                <ThreadPrimitive.Messages>
                  {({ message }) => (
                    <MessagePrimitive.Root
                      style={{
                        ...styles.bubble,
                        ...(message.role === "user" ? styles.userBubble : styles.assistantBubble),
                      }}
                    >
                      <MessagePrimitive.Content />
                    </MessagePrimitive.Root>
                  )}
                </ThreadPrimitive.Messages>
                {isRunning && <div style={styles.thinking}>Thinking…</div>}
              </ThreadPrimitive.Viewport>

              <ComposerPrimitive.Root style={styles.composer}>
                <ComposerPrimitive.Input
                  placeholder="Ask about your water consumption…"
                  style={styles.input}
                />
                <ComposerPrimitive.Send style={styles.send}>Send</ComposerPrimitive.Send>
              </ComposerPrimitive.Root>
            </ThreadPrimitive.Root>
          )}
        </AssistantModalPrimitive.Content>
      </AssistantModalPrimitive.Root>
    </AssistantRuntimeProvider>
  );
}

const styles: Record<string, React.CSSProperties> = {
  anchor: {
    position: "fixed",
    right: 24,
    bottom: 24,
    zIndex: 50,
  },
  trigger: {
    width: 48,
    height: 48,
    borderRadius: "999px",
    border: "1px solid #d1d5db",
    background: "#fff",
    boxShadow: "0 4px 12px rgba(31, 41, 55, 0.15)",
    fontSize: 20,
    cursor: "pointer",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
  },
  panel: {
    width: 380,
    height: 540,
    maxHeight: "80vh",
    maxWidth: "calc(100vw - 32px)",
    display: "flex",
    flexDirection: "column",
    background: "#fff",
    border: "1px solid #e5e7eb",
    borderRadius: 12,
    boxShadow: "0 12px 32px rgba(31, 41, 55, 0.18)",
    overflow: "hidden",
    fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
    color: "#1f2937",
    zIndex: 50,
  },
  header: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "12px 16px",
    borderBottom: "1px solid #e5e7eb",
    background: "#f9fafb",
  },
  headerActions: {
    display: "flex",
    gap: 6,
  },
  title: {
    fontSize: 15,
    fontWeight: 700,
  },
  headerButton: {
    padding: "4px 10px",
    borderRadius: 6,
    border: "1px solid #d1d5db",
    background: "#fff",
    fontSize: 12,
    color: "#374151",
    cursor: "pointer",
  },
  threadList: {
    flex: 1,
    overflowY: "auto",
    padding: 12,
    display: "flex",
    flexDirection: "column",
    gap: 6,
  },
  emptyList: {
    fontSize: 13,
    color: "#6b7280",
    padding: "8px 4px",
  },
  threadItem: {
    textAlign: "left",
    padding: "8px 10px",
    borderRadius: 8,
    border: "1px solid #e5e7eb",
    background: "#fff",
    cursor: "pointer",
    color: "#1f2937",
    fontSize: 13,
    overflow: "hidden",
  },
  threadItemActive: {
    borderColor: "#3b82f6",
    background: "#eff6ff",
  },
  threadItemTitle: {
    display: "block",
    whiteSpace: "nowrap",
    overflow: "hidden",
    textOverflow: "ellipsis",
  },
  thread: {
    display: "flex",
    flexDirection: "column",
    flex: 1,
    minHeight: 0,
  },
  viewport: {
    flex: 1,
    overflowY: "auto",
    padding: 16,
    display: "flex",
    flexDirection: "column",
    gap: 8,
  },
  bubble: {
    maxWidth: "85%",
    padding: "8px 12px",
    borderRadius: 10,
    fontSize: 14,
    lineHeight: 1.45,
    whiteSpace: "pre-wrap",
  },
  userBubble: {
    alignSelf: "flex-end",
    background: "#3b82f6",
    color: "#fff",
  },
  assistantBubble: {
    alignSelf: "flex-start",
    background: "#f3f4f6",
    color: "#1f2937",
  },
  thinking: {
    alignSelf: "flex-start",
    fontSize: 13,
    color: "#6b7280",
    padding: "8px 12px",
  },
  composer: {
    display: "flex",
    gap: 8,
    padding: 12,
    borderTop: "1px solid #e5e7eb",
  },
  input: {
    flex: 1,
    padding: "8px 10px",
    borderRadius: 6,
    border: "1px solid #d1d5db",
    fontSize: 14,
    fontFamily: "inherit",
    resize: "none",
    outline: "none",
  },
  send: {
    padding: "8px 14px",
    borderRadius: 6,
    border: "none",
    background: "#3b82f6",
    color: "#fff",
    fontSize: 14,
    fontWeight: 600,
    cursor: "pointer",
  },
};
