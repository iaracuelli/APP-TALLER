// Acceso con contraseña: estado de sesión, pantalla de ingreso, espera y cierre.

import {
  authStatus,
  login as apiLogin,
  logout as apiLogout,
  onUnauthorized,
} from "./api.js";
import { invalidateAll } from "./data.js";

const TEXT_INVALID_PASSWORD = "Contraseña incorrecta";
const TEXT_LOGIN = "Ingresar";
const TEXT_NO_CONNECTION = "No se pudo conectar con el servidor.";
const TEXT_LOGOUT = "Cerrar sesión";

let passwordRequired = false;
let authenticated = false;
let authenticatedHandler = null;
let sessionEndedHandler = null;
let waitTimer = null;
let waitSeconds = 0;
let submitting = false;
let bound = false;

function nodes() {
  return {
    screen: document.getElementById("login-screen"),
    form: document.getElementById("login-form"),
    input: document.getElementById("login-password"),
    button: document.getElementById("login-submit"),
    error: document.getElementById("login-error"),
  };
}

export function isPasswordMode() {
  return passwordRequired;
}

export function isAuthenticated() {
  return authenticated;
}

export function isLocked() {
  return passwordRequired && !authenticated;
}

export function logoutText() {
  return TEXT_LOGOUT;
}

export function onAuthenticated(handler) {
  authenticatedHandler = handler;
}

export function onSessionEnded(handler) {
  sessionEndedHandler = handler;
}

function showLoginError(message) {
  const { error } = nodes();
  if (!error) {
    return;
  }
  error.textContent = message;
  error.hidden = false;
}

function clearLoginError() {
  const { error } = nodes();
  if (!error) {
    return;
  }
  error.textContent = "";
  error.hidden = true;
}

function waitText(seconds) {
  return seconds === 1 ? "Esperá 1 segundo." : `Esperá ${seconds} segundos.`;
}

function setLoginLocked(locked) {
  const { input, button } = nodes();
  if (input) {
    input.disabled = locked;
  }
  if (button) {
    button.disabled = locked;
    if (locked) {
      button.removeAttribute("aria-busy");
    }
  }
}

function stopWait() {
  if (waitTimer) {
    clearInterval(waitTimer);
    waitTimer = null;
  }
  waitSeconds = 0;
}

function startWait(seconds, message) {
  stopWait();
  const total = Math.max(0, Math.ceil(Number(seconds) || 0));
  if (total <= 0) {
    setLoginLocked(false);
    showLoginError(message || waitText(5));
    return;
  }

  waitSeconds = total;
  setLoginLocked(true);
  showLoginError(message || waitText(waitSeconds));

  waitTimer = setInterval(() => {
    waitSeconds -= 1;
    if (waitSeconds <= 0) {
      stopWait();
      setLoginLocked(false);
      clearLoginError();
      const { input } = nodes();
      if (input) {
        input.focus();
      }
    } else {
      showLoginError(waitText(waitSeconds));
    }
  }, 1000);
}

function resetLoginForm() {
  stopWait();
  submitting = false;
  const { form, input, button, error } = nodes();
  if (!form) {
    return;
  }
  form.reset();
  if (input) {
    input.value = "";
    input.disabled = false;
  }
  if (button) {
    button.disabled = false;
    button.removeAttribute("aria-busy");
  }
  if (error) {
    error.textContent = "";
    error.hidden = true;
  }
}

export function showLoginScreen({ focus = true } = {}) {
  document.body.classList.add("auth-locked");
  const { screen, input } = nodes();
  if (!screen) {
    return;
  }
  resetLoginForm();
  screen.hidden = false;

  const app = document.getElementById("app");
  if (app) {
    app.replaceChildren();
  }
  for (const dialog of document.querySelectorAll("dialog[open]")) {
    dialog.close();
  }
  const toast = document.getElementById("toast");
  if (toast) {
    toast.hidden = true;
  }
  window.scrollTo(0, 0);

  if (focus && input) {
    input.focus();
  }
}

function hideLoginScreen() {
  document.body.classList.remove("auth-locked");
  const { screen, input } = nodes();
  if (screen) {
    screen.hidden = true;
  }
  if (input) {
    input.value = "";
  }
  stopWait();
  clearLoginError();
  setLoginLocked(false);
}

export async function loadAuthStatus() {
  try {
    const data = await authStatus();
    passwordRequired = Boolean(data?.password_required);
    authenticated = Boolean(data?.authenticated);
  } catch (error) {
    // Sin respuesta del servidor no se muestran datos: se pide la contraseña.
    passwordRequired = true;
    authenticated = false;
  }
  document.body.classList.toggle("auth-locked", isLocked());
  if (!isLocked()) {
    const { screen } = nodes();
    if (screen) {
      screen.hidden = true;
    }
  }
  return { passwordRequired, authenticated };
}

async function handleSubmit(event) {
  event.preventDefault();

  if (submitting) {
    return;
  }
  if (waitSeconds > 0) {
    showLoginError(waitText(waitSeconds));
    return;
  }

  const { input, button } = nodes();
  const password = input.value;

  submitting = true;
  if (button) {
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
  }
  clearLoginError();

  try {
    await apiLogin(password);
    // Relee el estado para no confundir el modo sin contraseña tras un corte de red.
    const state = await authStatus().catch(() => null);
    passwordRequired = state ? Boolean(state.password_required) : true;
    authenticated = state ? Boolean(state.authenticated) : true;
    input.value = "";
    hideLoginScreen();
    invalidateAll();
    if (authenticatedHandler) {
      authenticatedHandler();
    }
  } catch (error) {
    if (error?.code === "INVALID_PASSWORD") {
      showLoginError(TEXT_INVALID_PASSWORD);
    } else if (error?.code === "LOGIN_WAIT") {
      startWait(error.seconds, error.message);
    } else if (error instanceof TypeError) {
      showLoginError(TEXT_NO_CONNECTION);
    } else {
      showLoginError(error?.message || "No se pudo completar la operación.");
    }
  } finally {
    submitting = false;
    if (waitSeconds <= 0 && button) {
      button.disabled = false;
      button.removeAttribute("aria-busy");
    }
  }
}

function endSession() {
  const wasActive = authenticated;
  authenticated = false;
  stopWait();
  invalidateAll();
  showLoginScreen();
  if (wasActive && sessionEndedHandler) {
    sessionEndedHandler();
  }
}

function handleUnauthorized() {
  if (!passwordRequired) {
    return;
  }
  if (!authenticated) {
    showLoginScreen();
    return;
  }
  endSession();
}

export function setupAuth() {
  if (bound) {
    return;
  }
  bound = true;

  const { form, button } = nodes();
  if (button) {
    button.textContent = TEXT_LOGIN;
  }
  if (form) {
    form.addEventListener("submit", handleSubmit);
  }
  onUnauthorized(handleUnauthorized);
}

export async function logout() {
  try {
    await apiLogout();
  } catch (error) {
    if (error?.code !== "UNAUTHORIZED") {
      throw error;
    }
  }
  if (authenticated) {
    endSession();
  }
}
