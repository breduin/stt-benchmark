import { createResource, createSignal, For, onCleanup, Show } from "solid-js";
import { useParams } from "@solidjs/router";
import { api } from "../api";

type Token = { text: string; tag: string };
type Result = {
  id: number;
  engine_id: string;
  status: string;
  text: string;
  error: string;
  score: number | null;
  tokens: Token[] | null;
  duration_ms: number | null;
};

function formatDuration(ms: number | null): string {
  if (ms == null) return "";
  const sec = ms / 1000;
  if (sec < 60) return `${sec.toFixed(1).replace(".", ",")} с`;
  const minutes = Math.floor(sec / 60);
  const seconds = Math.round(sec % 60);
  return `${minutes} мин ${seconds} с`;
}

export function ComparisonDetail() {
  const params = useParams();
  const [highlight, setHighlight] = createSignal(false);
  const [error, setError] = createSignal("");

  const [comparison, { refetch, mutate }] = createResource(
    () => [params.id, highlight()] as const,
    ([id, on]) => api(`/comparisons/${id}/${on ? "?highlight=1" : ""}`),
  );
  const [engines] = createResource(() => api("/engines/"));

  const timer = setInterval(() => {
    const status = comparison()?.status;
    if (status === "running" || status === "pending") refetch();
  }, 2500);
  onCleanup(() => clearInterval(timer));

  const names = () => {
    const map: Record<string, string> = {};
    for (const engine of engines()?.engines || []) map[engine.id] = engine.display_name;
    return map;
  };

  const results = () =>
    [...(comparison()?.results || [])].sort((a: Result, b: Result) => a.id - b.id);

  async function score(result: Result, value: number) {
    setError("");
    await api(`/comparisons/${params.id}/results/${result.id}/score/`, {
      method: "POST",
      body: JSON.stringify({ score: value }),
    });
    mutate((current) => {
      if (!current) return current;
      return {
        ...current,
        results: (current.results || []).map((item: Result) =>
          item.id === result.id ? { ...item, score: value } : item,
        ),
      };
    });
  }

  return (
    <section>
      <h1>Сравнение #{params.id}</h1>
      <p class="muted">Статус: {comparison()?.status || "загрузка"} · {comparison()?.audio?.original_name}</p>
      <div class="row">
        <button class="secondary" type="button" onClick={() => { setHighlight(!highlight()); refetch(); }}>
          {highlight() ? "Скрыть совпадения" : "Подсветить совпадения"}
        </button>
      </div>
      {error() && <p class="error">{error()}</p>}
      <div class="columns">
        <For each={results()}>
          {(result: Result) => (
            <article class="card">
              <h2>{names()[result.engine_id] || result.engine_id}</h2>
              <p class="muted">
                {result.status}
                {result.duration_ms != null ? ` · ${formatDuration(result.duration_ms)}` : ""}
              </p>
              <Show when={result.error}><p class="error">{result.error}</p></Show>
              <div class="transcript">
                <Show
                  when={highlight() && result.tokens}
                  fallback={result.text || "—"}
                >
                  <For each={result.tokens || []}>
                    {(token) => (
                      <>
                        <span class={`tok-${token.tag}`}>{token.text}</span>{" "}
                      </>
                    )}
                  </For>
                </Show>
              </div>
              <Show when={result.status === "succeeded"}>
                <div class="row">
                  <span>Оценка:</span>
                  <For each={[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]}>
                    {(value) => (
                      <button
                        class={result.score === value ? "score-selected" : "secondary"}
                        type="button"
                        onClick={() => score(result, value)}
                      >
                        {value}
                      </button>
                    )}
                  </For>
                </div>
              </Show>
            </article>
          )}
        </For>
      </div>
    </section>
  );
}
