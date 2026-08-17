import { createResource, createSignal, For, Show } from "solid-js";
import { api } from "../api";

type Provider = { id: string; display_name: string; extra_fields?: string[] };
type Engine = {
  id: string;
  provider: string;
  display_name: string;
  price_display: string;
  source_url: string;
  price_updated_at: string;
};
type Cred = { provider: string; masked_key: string; extra: Record<string, string> };

export function Services() {
  const [catalog] = createResource(() => api("/engines/"));
  const [creds, { refetch }] = createResource(() => api("/credentials/"));
  const [error, setError] = createSignal("");

  const credByProvider = () => {
    const map: Record<string, Cred> = {};
    for (const item of creds() || []) map[item.provider] = item;
    return map;
  };

  async function save(provider: Provider, form: HTMLFormElement) {
    setError("");
    const data = new FormData(form);
    const apiKey = String(data.get("api_key") || "");
    const extra: Record<string, string> = {};
    for (const field of provider.extra_fields || []) {
      extra[field] = String(data.get(field) || "");
    }
    const payload: Record<string, unknown> = { extra };
    if (apiKey) payload.api_key = apiKey;
    try {
      if (credByProvider()[provider.id]) {
        await api(`/credentials/${provider.id}/`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
      } else {
        await api("/credentials/", {
          method: "POST",
          body: JSON.stringify({ provider: provider.id, api_key: apiKey, extra }),
        });
      }
      form.reset();
      refetch();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ошибка сохранения");
    }
  }

  async function remove(providerId: string) {
    setError("");
    await api(`/credentials/${providerId}/`, { method: "DELETE" });
    refetch();
  }

  const enginesByProvider = (providerId: string): Engine[] =>
    (catalog()?.engines || []).filter((item: Engine) => item.provider === providerId);

  return (
    <section>
      <h1>STT-сервисы</h1>
      {error() && <p class="error">{error()}</p>}
      <For each={catalog()?.providers || []}>
        {(provider: Provider) => (
          <article class="card">
            <h2>{provider.display_name}</h2>
            <Show when={credByProvider()[provider.id]} fallback={<p class="muted">Ключ не подключён</p>}>
              {(cred) => <p>Ключ: {cred().masked_key}</p>}
            </Show>
            <form
              onSubmit={(event) => {
                event.preventDefault();
                save(provider, event.currentTarget);
              }}
            >
              <input name="api_key" type="password" placeholder={credByProvider()[provider.id] ? "Новый API-ключ" : "API-ключ"} />
              <For each={provider.extra_fields || []}>
                {(field) => (
                  <input
                    name={field}
                    placeholder={field}
                    value={credByProvider()[provider.id]?.extra?.[field] || ""}
                  />
                )}
              </For>
              <div class="row">
                <button type="submit">Сохранить</button>
                <Show when={credByProvider()[provider.id]}>
                  <button class="secondary" type="button" onClick={() => remove(provider.id)}>Удалить ключ</button>
                </Show>
              </div>
            </form>
            <div class="engines">
              <For each={enginesByProvider(provider.id)}>
                {(engine) => (
                  <div>
                    <strong>{engine.display_name}</strong>
                    <div class="price">{engine.price_display}</div>
                    <div class="muted">
                      <a href={engine.source_url} target="_blank" rel="noreferrer">источник</a>
                      {" · "}
                      {engine.price_updated_at}
                    </div>
                  </div>
                )}
              </For>
            </div>
          </article>
        )}
      </For>
    </section>
  );
}
