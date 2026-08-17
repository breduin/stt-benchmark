import { createSignal } from "solid-js";
import { A, useNavigate } from "@solidjs/router";
import { api, setTokens } from "../api";

export function Register() {
  const navigate = useNavigate();
  const [email, setEmail] = createSignal("");
  const [password, setPassword] = createSignal("");
  const [error, setError] = createSignal("");

  async function onSubmit(event: Event) {
    event.preventDefault();
    setError("");
    try {
      await api("/auth/users/", {
        method: "POST",
        body: JSON.stringify({ email: email(), password: password() }),
      });
      const data = await api("/auth/jwt/create/", {
        method: "POST",
        body: JSON.stringify({ email: email(), password: password() }),
      });
      setTokens(data.access, data.refresh);
      navigate("/services");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ошибка регистрации");
    }
  }

  return (
    <section class="card">
      <h1>Регистрация</h1>
      <form onSubmit={onSubmit}>
        <input type="email" placeholder="Email" value={email()} onInput={(e) => setEmail(e.currentTarget.value)} required />
        <input type="password" placeholder="Пароль" value={password()} onInput={(e) => setPassword(e.currentTarget.value)} required minLength={8} />
        <button type="submit">Создать аккаунт</button>
        {error() && <div class="error">{error()}</div>}
      </form>
      <p><A href="/login">Уже есть аккаунт</A></p>
    </section>
  );
}
