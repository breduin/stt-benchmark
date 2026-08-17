import { createResource, For } from "solid-js";
import { A } from "@solidjs/router";
import { api } from "../api";

type Row = {
  comparison_id: number;
  audio_name: string;
  scores: Record<string, number | null>;
};

export function Ratings() {
  const [data] = createResource(() => api("/ratings/me/"));
  const [engines] = createResource(() => api("/engines/"));
  const engineList = () => engines()?.engines || [];

  return (
    <section class="card">
      <h1>Мои оценки</h1>
      <div class="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Файл</th>
              <For each={engineList()}>{(engine) => <th>{engine.display_name}</th>}</For>
            </tr>
          </thead>
          <tbody>
            <For each={data()?.rows || []} fallback={<tr><td>Пока нет сравнений</td></tr>}>
              {(row: Row) => (
                <tr>
                  <td>
                    <A href={`/compare/${row.comparison_id}`}>{row.audio_name}</A>
                  </td>
                  <For each={engineList()}>
                    {(engine) => <td>{row.scores[engine.id] ?? "—"}</td>}
                  </For>
                </tr>
              )}
            </For>
          </tbody>
        </table>
      </div>
    </section>
  );
}
