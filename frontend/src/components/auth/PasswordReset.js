import { useState } from "react";
import { authText, postPublic } from "../../utils/authErrors";

const inputClass =
  "w-full border border-gray-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-consumer-400";
const buttonClass =
  "w-full bg-gray-900 text-white font-semibold py-2.5 rounded-lg hover:bg-gray-800 disabled:opacity-60 transition-colors";

function Banner({ tone, children }) {
  const styles = tone === "ok"
    ? "bg-green-50 border-green-200 text-green-800"
    : "bg-red-50 border-red-200 text-red-700";
  return (
    <div role={tone === "ok" ? "status" : "alert"} className={`mb-4 p-3 border rounded-lg text-sm ${styles}`}>
      {children}
    </div>
  );
}

// Step 1: ask for the email and send a reset link. The answer is the same
// whether or not the address has an account.
export function ForgotPasswordForm({ lang, initialEmail = "", onBack }) {
  const text = authText(lang);
  const [email, setEmail] = useState(initialEmail);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [sent, setSent] = useState(null);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await postPublic("/api/account/password-reset/request", { email: email.trim(), language: lang }, lang);
      setSent(text.linkSent);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <h1 className="text-xl font-bold text-gray-900 mb-2">{text.forgotTitle}</h1>
      <p className="text-sm text-gray-500 mb-5">{text.forgotIntro}</p>
      {error && <Banner>{error}</Banner>}
      {sent ? (
        <Banner tone="ok">{sent}</Banner>
      ) : (
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label htmlFor="reset-email" className="block text-sm font-medium text-gray-700 mb-1">Email</label>
            <input
              id="reset-email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => { setEmail(e.target.value); setError(null); }}
              className={inputClass}
            />
          </div>
          <button type="submit" disabled={busy} className={buttonClass}>
            {busy ? text.sending : text.sendLink}
          </button>
        </form>
      )}
      <p className="text-center text-sm mt-6">
        <button type="button" onClick={onBack} className="text-gray-900 font-medium hover:underline">
          {text.backToSignIn}
        </button>
      </p>
    </div>
  );
}

// Step 2: the link from the email opens /login#reset=<token>; the customer
// picks a new password, then signs in with it.
export function ResetPasswordForm({ lang, token, onDone, onBack }) {
  const text = authText(lang);
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const submit = async (e) => {
    e.preventDefault();
    if (password.length < 6) { setError(text.tooShort); return; }
    if (password !== repeat) { setError(text.mismatch); return; }
    setBusy(true);
    setError(null);
    try {
      await postPublic("/api/account/password-reset/confirm", { token, password }, lang);
      onDone(text.resetDone);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <div>
      <h1 className="text-xl font-bold text-gray-900 mb-5">{text.resetTitle}</h1>
      {error && <Banner>{error}</Banner>}
      <form onSubmit={submit} className="space-y-4">
        <div>
          <label htmlFor="new-password" className="block text-sm font-medium text-gray-700 mb-1">{text.newPassword}</label>
          <input id="new-password" type="password" autoComplete="new-password" required minLength={6}
            value={password} onChange={(e) => { setPassword(e.target.value); setError(null); }} className={inputClass} />
        </div>
        <div>
          <label htmlFor="repeat-password" className="block text-sm font-medium text-gray-700 mb-1">{text.confirmPassword}</label>
          <input id="repeat-password" type="password" autoComplete="new-password" required minLength={6}
            value={repeat} onChange={(e) => { setRepeat(e.target.value); setError(null); }} className={inputClass} />
        </div>
        <button type="submit" disabled={busy} className={buttonClass}>
          {busy ? text.saving : text.savePassword}
        </button>
      </form>
      <p className="text-center text-sm mt-6">
        <button type="button" onClick={onBack} className="text-gray-900 font-medium hover:underline">
          {text.backToSignIn}
        </button>
      </p>
    </div>
  );
}
