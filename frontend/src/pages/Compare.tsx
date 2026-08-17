import { createResource, createSignal, For, Show } from "solid-js";
import { useNavigate } from "@solidjs/router";
import { api } from "../api";

type Engine = { id: string; provider: string; display_name: string };
type Cred = { provider: string };

export function Compare() {
  const navigate = useNavigate();
  const [catalog] = createResource(() => api("/engines/"));
  const [creds] = createResource(() => api("/credentials/"));
  const [file, setFile] = createSignal<File | null>(null);
  const [over, setOver] = createSignal(false);
  const [selected, setSelected] = createSignal<string[]>([]);
  const [error, setError] = createSignal("");
  const [busy, setBusy] = createSignal(false);

  const connected = () => new Set((creds() || []).map((item: Cred) => item.provider));
  const available = () =>
    (catalog()?.engines || []).filter((engine: Engine) => connected().has(engine.provider));

  function toggle(id: string) {
    setSelected((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  }

  function onDrop(event: DragEvent) {
    event.preventDefault();
    setOver(false);
    const dropped = event.dataTransfer?.files?.[0];
    if (dropped) setFile(dropped);
  }

  async function submit() {
    setError("");
    if (!file()) {
      setError("Выберите аудиофайл");
      return;
    }
    if (!selected().length) {
      setError("Выберите хотя бы один движок");
      return;
    }
    setBusy(true);
    try {
      const body = new FormData();
      body.append("file", file() as File);
      const audio = await api("/audio/", { method: "POST", body });
      const comparison = await api("/comparisons/", {
        method: "POST",
        body: JSON.stringify({ audio_id: audio.id, engine_ids: selected() }),
      });
      navigate(`/compare/${comparison.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ошибка запуска");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <h1>Расшифровать и сравнить</h1>
      <div
        class={over() ? "drop over" : "drop"}
        onDragOver={(event) => {
          event.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={onDrop}
      >
        <p>Перетащите аудиофайл или выберите через диалог</p>
        <input
          type="file"
          accept=".mp3,.wav,.flac,.ogg,.m4a,.webm,audio/*"
          onChange={(event) => setFile(event.currentTarget.files?.[0] || null)}
        />
        <Show when={file()}>
          <p>{file()?.name}</p>
        </Show>
      </div>
      <div class="card">
        <h2>Подключённые движки</h2>
        <Show when={available().length} fallback={<p>Сначала добавьте API-ключи на странице сервисов.</p>}>
          <div class="engines">
            <For each={available()}>
              {(engine: Engine) => (
                <label class="engine">
                  <input
                    type="checkbox"
                    checked={selected().includes(engine.id)}
                    onChange={() => toggle(engine.id)}
                  />
                  <span>{engine.display_name}</span>
                </label>
              )}
            </For>
          </div>
        </Show>
      </div>
      {error() && <p class="error">{error()}</p>}
      <button disabled={busy()} onClick={submit}>Расшифровать и сравнить</button>
    </section>
  );
}
