// Plain-language failure messages for the sign-up and sign-in screens.
//
// The shared request helper reports transport problems in words written for
// "save this change" screens ("We couldn't confirm the result. Check whether
// your change completed..."), passes a proxy's HTML error page through as the
// message, and turns FastAPI's list-shaped 422 details into "[object Object]".
// On the two screens where a new or returning customer decides whether to stay,
// each of those reads as a broken site. This maps them to short messages in the
// visitor's language and leaves the server's own sentences (for example
// "Email already registered.") untouched.
//
// Strings live here rather than in locales/*.json so this fix does not collide
// with the open pull requests that edit those files.

export const AUTH_MESSAGES = {
  en: {
    invalidEmail: 'Enter a valid email address, like name@example.com.',
    nameTooShort: 'Enter a name with at least 2 characters.',
    unreachable: "SavoryMind isn't answering right now. Nothing was saved. Please try again in a few minutes.",
    tooMany: "Too many attempts. Wait a minute, then try again.",
    checkDetails: "Some details don't look right. Check the email address and the password (at least 6 characters).",
    forgot: "Forgot your password?",
    forgotTitle: "Reset your password",
    forgotIntro: "Enter the email you signed up with. We'll send you a link to choose a new password.",
    sendLink: "Send me a link",
    sending: "Sending…",
    linkSent: "If an account with a password exists for that email, we've sent a link to choose a new one. Check your inbox and spam folder.",
    backToSignIn: "Back to sign in",
    resetTitle: "Choose a new password",
    newPassword: "New password",
    confirmPassword: "Repeat the new password",
    savePassword: "Save the new password",
    saving: "Saving…",
    mismatch: "The two passwords are different.",
    tooShort: "Use at least 6 characters.",
    resetDone: "Your password is changed. Sign in with the new one.",
  },
  it: {
    invalidEmail: "Scrivi un'email valida, ad esempio nome@esempio.it.",
    nameTooShort: 'Scrivi un nome di almeno 2 caratteri.',
    unreachable: "SavoryMind non risponde in questo momento. Non è stato salvato nulla. Riprova tra qualche minuto.",
    tooMany: "Troppi tentativi. Aspetta un minuto e riprova.",
    checkDetails: "Alcuni dati non sembrano corretti. Controlla l'email e la password (almeno 6 caratteri).",
    forgot: "Password dimenticata?",
    forgotTitle: "Reimposta la password",
    forgotIntro: "Scrivi l'email con cui ti sei registrato. Ti mandiamo un link per scegliere una nuova password.",
    sendLink: "Mandami il link",
    sending: "Invio in corso…",
    linkSent: "Se esiste un account con password per questa email, ti abbiamo mandato un link per sceglierne una nuova. Controlla la posta in arrivo e lo spam.",
    backToSignIn: "Torna all'accesso",
    resetTitle: "Scegli una nuova password",
    newPassword: "Nuova password",
    confirmPassword: "Ripeti la nuova password",
    savePassword: "Salva la nuova password",
    saving: "Salvataggio…",
    mismatch: "Le due password sono diverse.",
    tooShort: "Usa almeno 6 caratteri.",
    resetDone: "Password cambiata. Accedi con quella nuova.",
  },
  es: {
    invalidEmail: 'Escribe un email válido, por ejemplo nombre@ejemplo.com.',
    nameTooShort: 'Escribe un nombre de al menos 2 caracteres.',
    unreachable: "SavoryMind no responde ahora mismo. No se ha guardado nada. Inténtalo de nuevo en unos minutos.",
    tooMany: "Demasiados intentos. Espera un minuto y vuelve a intentarlo.",
    checkDetails: "Algunos datos no parecen correctos. Revisa el email y la contraseña (al menos 6 caracteres).",
    forgot: "¿Olvidaste tu contraseña?",
    forgotTitle: "Restablece tu contraseña",
    forgotIntro: "Escribe el email con el que te registraste. Te enviaremos un enlace para elegir una nueva contraseña.",
    sendLink: "Enviarme el enlace",
    sending: "Enviando…",
    linkSent: "Si existe una cuenta con contraseña para ese email, te hemos enviado un enlace para elegir una nueva. Revisa la bandeja de entrada y el spam.",
    backToSignIn: "Volver a iniciar sesión",
    resetTitle: "Elige una nueva contraseña",
    newPassword: "Nueva contraseña",
    confirmPassword: "Repite la nueva contraseña",
    savePassword: "Guardar la nueva contraseña",
    saving: "Guardando…",
    mismatch: "Las dos contraseñas no coinciden.",
    tooShort: "Usa al menos 6 caracteres.",
    resetDone: "Contraseña cambiada. Inicia sesión con la nueva.",
  },
  pt: {
    invalidEmail: 'Digite um e-mail válido, por exemplo nome@exemplo.com.',
    nameTooShort: 'Digite um nome com pelo menos 2 caracteres.',
    unreachable: "O SavoryMind não está respondendo agora. Nada foi salvo. Tente de novo em alguns minutos.",
    tooMany: "Tentativas demais. Espere um minuto e tente de novo.",
    checkDetails: "Alguns dados não parecem corretos. Confira o e-mail e a senha (pelo menos 6 caracteres).",
    forgot: "Esqueceu a senha?",
    forgotTitle: "Redefina sua senha",
    forgotIntro: "Digite o e-mail com que você se cadastrou. Enviaremos um link para escolher uma nova senha.",
    sendLink: "Enviar o link",
    sending: "Enviando…",
    linkSent: "Se existir uma conta com senha para esse e-mail, enviamos um link para escolher uma nova. Confira a caixa de entrada e o spam.",
    backToSignIn: "Voltar para entrar",
    resetTitle: "Escolha uma nova senha",
    newPassword: "Nova senha",
    confirmPassword: "Repita a nova senha",
    savePassword: "Salvar a nova senha",
    saving: "Salvando…",
    mismatch: "As duas senhas são diferentes.",
    tooShort: "Use pelo menos 6 caracteres.",
    resetDone: "Senha alterada. Entre com a nova.",
  },
  fr: {
    invalidEmail: 'Saisissez un e-mail valide, par exemple nom@exemple.fr.',
    nameTooShort: "Saisissez un nom d'au moins 2 caractères.",
    unreachable: "SavoryMind ne répond pas pour le moment. Rien n'a été enregistré. Réessayez dans quelques minutes.",
    tooMany: "Trop de tentatives. Attendez une minute, puis réessayez.",
    checkDetails: "Certaines informations semblent incorrectes. Vérifiez l'e-mail et le mot de passe (au moins 6 caractères).",
    forgot: "Mot de passe oublié ?",
    forgotTitle: "Réinitialisez votre mot de passe",
    forgotIntro: "Saisissez l'e-mail utilisé à l'inscription. Nous vous enverrons un lien pour choisir un nouveau mot de passe.",
    sendLink: "Envoyer le lien",
    sending: "Envoi…",
    linkSent: "Si un compte avec mot de passe existe pour cet e-mail, nous vous avons envoyé un lien pour en choisir un nouveau. Vérifiez la boîte de réception et les spams.",
    backToSignIn: "Retour à la connexion",
    resetTitle: "Choisissez un nouveau mot de passe",
    newPassword: "Nouveau mot de passe",
    confirmPassword: "Répétez le nouveau mot de passe",
    savePassword: "Enregistrer le nouveau mot de passe",
    saving: "Enregistrement…",
    mismatch: "Les deux mots de passe sont différents.",
    tooShort: "Utilisez au moins 6 caractères.",
    resetDone: "Mot de passe modifié. Connectez-vous avec le nouveau.",
  },
};

export function authText(lang) {
  const code = String(lang || "en").toLowerCase().split("-")[0];
  return AUTH_MESSAGES[code] || AUTH_MESSAGES.en;
}

// The request helper's own transport-failure sentences (services/api.js).
const TRANSPORT_FAILURES = [
  "We couldn't confirm the result.",
  "Server is unreachable.",
];

export function friendlyAuthError(err, lang) {
  const text = authText(lang);
  const message = typeof err === "string" ? err : (err && err.message) || "";
  const trimmed = message.trim();
  if (!trimmed) return text.unreachable;
  if (TRANSPORT_FAILURES.some((s) => trimmed.startsWith(s))) return text.unreachable;
  if (/^</.test(trimmed) || /<html|<!doctype|<body/i.test(trimmed)) return text.unreachable;
  if (/^Request failed: 429\b/.test(trimmed) || /rate limit exceeded/i.test(trimmed)) return text.tooMany;
  if (/^Request failed: 5\d\d\b/.test(trimmed) || /^(Internal Server Error|Bad Gateway|Service Unavailable|Gateway Timeout)$/i.test(trimmed)) return text.unreachable;
  if (trimmed.includes("[object Object]")) return text.checkDetails;
  return trimmed;
}

// Same base-URL rule as services/api.js: the local dev server proxies
// /backend/* to the API; everywhere else the browser calls the API directly.
export function backendBaseUrl() {
  const prod = process.env.NEXT_PUBLIC_API_URL || "https://api.savorymind.net";
  if (typeof window === "undefined") return "/backend";
  const host = window.location.hostname;
  return host === "localhost" || host === "127.0.0.1" ? "/backend" : prod;
}

// POST JSON to the API without the session machinery (these calls are made
// while signed out). Returns the parsed body or throws an Error whose message
// is already safe to show.
export async function postPublic(path, body, lang) {
  let res;
  try {
    res = await fetch(`${backendBaseUrl()}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error(authText(lang).unreachable);
  }
  let data = null;
  try { data = await res.json(); } catch { data = null; }
  if (!res.ok) {
    const detail = data && data.detail;
    if (typeof detail === "string" && detail) throw new Error(detail);
    if (Array.isArray(detail)) throw new Error(authText(lang).checkDetails);
    throw new Error(friendlyAuthError(`Request failed: ${res.status}`, lang));
  }
  return data;
}
