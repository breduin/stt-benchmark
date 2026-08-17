import { createResource } from "solid-js";
import { For } from "solid-js";
import { api } from "../api";

export function Home() {
  const [data] = createResource(() => api("/ratings/public/"));
  const [engines] = createResource(() => api("/engines/"));

  const nameById = () => {
    const map: Record<string, string> = {};
    for (const engine of engines()?.engines || []) map[engine.id] = engine.display_name;
    return map;
  };

  return (
    <section class="card">
      <h1>Средние оценки транскрайберов</h1>
      <p class="muted">Без привязки к файлам и пользователям.</p>
      <table>
        <thead>
          <tr>
            <th>Движок</th>
            <th>Средняя оценка</th>
            <th>Число оценок</th>
          </tr>
        </thead>
        <tbody>
          <For each={data()?.items || []} fallback={<tr><td colspan="3">Пока нет оценок</td></tr>}>
            {(item) => (
              <tr>
                <td>{nameById()[item.engine_id] || item.engine_id}</td>
                <td>{Number(item.avg_score).toFixed(2)}</td>
                <td>{item.ratings_count}</td>
              </tr>
            )}
          </For>
        </tbody>
      </table>
    </section>
  );
}
