import { createSignal } from "solid-js";
import { A, useNavigate } from "@solidjs/router";
import { api, setTokens } from "../api";

export function Login() {
  const navigate = useNavigate();
  const [email, setEmail] = createSignal("");
  const [password, setPassword] = createSignal("");
  const [error, setError] = createSignal("");

  async function onSubmit(event: Event) {
    event.preventDefault();
    setError("");
    try {
      const data = await api("/auth/jwt/create/", {
        method: "POST",
        body: JSON.stringify({ email: email(), password: password() }),
      });
      setTokens(data.access, data.refresh);
      navigate("/compare");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ошибка входа");
    }
  }

  return (
    <section class="card">
      <h1>Вход</h1>
      <form onSubmit={onSubmit}>
        <input type="email" placeholder="Email" value={email()} onInput={(e) => setEmail(e.currentTarget.value)} required />
        <input type="password" placeholder="Пароль" value={password()} onInput={(e) => setPassword(e.currentTarget.value)} required />
        <button type="submit">Войти</button>
        {error() && <div class="error">{error()}</div>}
      </form>
      <p><A href="/register">Регистрация</A></p>
    </section>
  );
}
