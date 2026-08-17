import { render } from "solid-js/web";
import { Route, Router } from "@solidjs/router";
import { Show, createSignal, onCleanup } from "solid-js";
import { A } from "@solidjs/router";
import { clearTokens, isAuthed, subscribeAuth } from "./api";
import { Home } from "./pages/Home";
import { Login } from "./pages/Login";
import { Register } from "./pages/Register";
import { Services } from "./pages/Services";
import { Compare } from "./pages/Compare";
import { ComparisonDetail } from "./pages/ComparisonDetail";
import { Ratings } from "./pages/Ratings";
import "./styles.css";

function Root(props: { children?: unknown }) {
  const [authed, setAuthed] = createSignal(isAuthed());
  const unsubscribe = subscribeAuth(setAuthed);
  onCleanup(unsubscribe);
  return (
    <div class="layout">
      <header class="nav">
        <A class="brand" href="/">STT Benchmark</A>
        <A href="/">Рейтинг</A>
        <Show when={authed()} fallback={<A href="/login">Войти</A>}>
          <A href="/services">Сервисы</A>
          <A href="/compare">Сравнить</A>
          <A href="/ratings">Мои оценки</A>
          <A href="/login" onClick={() => clearTokens()}>Выйти</A>
        </Show>
      </header>
      {props.children}
    </div>
  );
}

render(
  () => (
    <Router root={Root}>
      <Route path="/" component={Home} />
      <Route path="/login" component={Login} />
      <Route path="/register" component={Register} />
      <Route path="/services" component={Services} />
      <Route path="/compare" component={Compare} />
      <Route path="/compare/:id" component={ComparisonDetail} />
      <Route path="/ratings" component={Ratings} />
    </Router>
  ),
  document.getElementById("root") as HTMLElement,
);
