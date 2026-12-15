const API_KEY = document.body.dataset.apiKey || "";
const TOKEN_KEY = "turnofacil_jwt";
const USER_KEY = "turnofacil_user";

function getToken() {
    return localStorage.getItem(TOKEN_KEY);
}

function getCurrentUser() {
    const raw = localStorage.getItem(USER_KEY);
    if (!raw) return null;
    try {
        return JSON.parse(raw);
    } catch {
        return null;
    }
}

function saveSession(token, user) {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
}

function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
}

function showAlert(message, type = "success") {
    const box = document.getElementById("alert-box");
    if (!box) return;
    box.textContent = message;
    box.className = `alert alert-${type}`;
}

function hideAlert() {
    const box = document.getElementById("alert-box");
    if (!box) return;
    box.className = "alert hidden";
    box.textContent = "";
}

async function apiRequest(endpoint, options = {}) {
    const headers = {
        "Content-Type": "application/json",
        "X-API-KEY": API_KEY,
        ...(options.headers || {}),
    };

    const token = getToken();
    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(endpoint, {
        ...options,
        headers,
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        if (response.status === 401 && window.location.pathname !== "/") {
            clearSession();
            window.location.href = "/";
        }
        throw new Error(data.error || `Error HTTP ${response.status}`);
    }

    return data;
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text ?? "";
    return div.innerHTML;
}

function initLoginPage() {
    if (getToken() && getCurrentUser()) {
        window.location.href = "/dashboard";
        return;
    }

    const loginForm = document.getElementById("login-form");
    const registerForm = document.getElementById("register-form");

    loginForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        hideAlert();

        const payload = {
            email: document.getElementById("login-email").value.trim(),
            password: document.getElementById("login-password").value,
        };

        try {
            const data = await apiRequest("/api/auth/login", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            saveSession(data.token, data.usuario);
            window.location.href = "/dashboard";
        } catch (err) {
            showAlert(err.message, "error");
        }
    });

    registerForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        hideAlert();

        const payload = {
            nombre: document.getElementById("reg-nombre").value.trim(),
            email: document.getElementById("reg-email").value.trim(),
            password: document.getElementById("reg-password").value,
            rol: document.getElementById("reg-rol").value,
        };

        try {
            const data = await apiRequest("/api/auth/register", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            saveSession(data.token, data.usuario);
            window.location.href = "/dashboard";
        } catch (err) {
            showAlert(err.message, "error");
        }
    });
}

async function cargarServicios() {
    const select = document.getElementById("turno-servicio");
    if (!select) return;

    const data = await apiRequest("/api/servicios");
    const servicios = data.servicios || [];

    if (servicios.length === 0) {
        select.innerHTML = `<option value="">Sin servicios disponibles</option>`;
        return;
    }

    select.innerHTML = servicios
        .map(
            (s) =>
                `<option value="${s.id}">${escapeHtml(s.nombre)} (${s.duracion_min} min)</option>`
        )
        .join("");
}

function renderAccionesTurno(turno, user) {
    if (user.rol === "admin") {
        const estados = ["pendiente", "confirmado", "atendido", "cancelado"];
        const optionsHtml = estados
            .map(
                (st) =>
                    `<option value="${st}" ${turno.estado === st ? "selected" : ""}>${st}</option>`
            )
            .join("");

        return `
            <div class="action-group">
                <select class="estado-select" data-turno-id="${turno.id}">
                    ${optionsHtml}
                </select>
                <button type="button" class="btn btn-sm btn-secondary btn-guardar-estado" data-turno-id="${turno.id}">
                    Guardar
                </button>
            </div>
        `;
    }

    if (turno.estado !== "cancelado") {
        return `
            <button type="button" class="btn btn-sm btn-outline btn-cancelar-turno" data-turno-id="${turno.id}">
                Cancelar
            </button>
        `;
    }

    return `<span class="muted">Cancelado</span>`;
}

async function cargarTurnos(user) {
    const tbody = document.getElementById("turnos-tbody");
    if (!tbody) return;

    const data = await apiRequest("/api/turnos");

    const turnos = (data.turnos || []).filter(t =>
        user.rol !== "admin" ||
        t.estado === "pendiente" ||
        t.estado === "confirmado"
    );

    if (turnos.length === 0) {
        tbody.innerHTML = `<tr><td colspan="8" class="text-center muted">No hay turnos disponibles.</td></tr>`;
        return;
    }

    tbody.innerHTML = turnos
        .map(
            (t) => `
            <tr>
                <td>${t.id}</td>
                <td>${escapeHtml(t.cliente_nombre)}</td>
                <td>${escapeHtml(t.servicio_nombre)}</td>
                <td>${escapeHtml(t.fecha_turno)}</td>
                <td>${escapeHtml(t.hora_turno)}</td>
                <td><span class="status-badge status-${escapeHtml(t.estado)}">${escapeHtml(t.estado)}</span></td>
                <td>${escapeHtml(t.notas || "-")}</td>
                <td>${renderAccionesTurno(t, user)}</td>
            </tr>
        `
        )
        .join("");
}

async function cargarReportes() {
    const tbody = document.getElementById("reportes-tbody");
    if (!tbody) return;

    const user = getCurrentUser();

    if (!getToken() || !user) {
        window.location.href = "/";
        return;
    }

    if (user.rol !== "admin") {
        window.location.href = "/dashboard";
        return;
    }

    try {
        const data = await apiRequest("/api/turnos");
        const turnos = data.turnos || [];

        if (turnos.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="7" class="text-center muted">
                        No hay turnos registrados.
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = turnos
            .map(
                (t) => `
                <tr>
                    <td>${t.id}</td>
                    <td>${escapeHtml(t.cliente_nombre)}</td>
                    <td>${escapeHtml(t.servicio_nombre)}</td>
                    <td>${escapeHtml(t.fecha_turno)}</td>
                    <td>${escapeHtml(t.hora_turno)}</td>
                    <td>
                        <span class="status-badge status-${escapeHtml(t.estado)}">
                            ${escapeHtml(t.estado)}
                        </span>
                    </td>
                    <td>${escapeHtml(t.notas || "-")}</td>
                </tr>
                `
            )
            .join("");

    } catch (err) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="text-center muted">
                    No se pudo cargar el historial.
                </td>
            </tr>
        `;
        showAlert(err.message, "error");
    }
}

async function actualizarEstadoTurno(turnoId, nuevoEstado, user) {
    hideAlert();
    try {
        await apiRequest(`/api/turnos/${turnoId}/estado`, {
            method: "PATCH",
            body: JSON.stringify({ estado: nuevoEstado }),
        });
        showAlert("Estado del turno actualizado.", "success");
        await cargarTurnos(user);
    } catch (err) {
        showAlert(err.message, "error");
    }
}

async function initDashboardPage() {
    const user = getCurrentUser();
    if (!getToken() || !user) {
        window.location.href = "/";
        return;
    }

    const badge = document.getElementById("user-badge");
    if (badge) {
        badge.textContent = `${user.nombre} (${user.rol.toUpperCase()})`;
    }

    if (user.rol === "admin") {
        document.getElementById("admin-service-panel")?.classList.remove("hidden");
        document.getElementById("reportes-btn")?.classList.remove("hidden");
    }

    document.getElementById("logout-btn")?.addEventListener("click", () => {
        clearSession();
        window.location.href = "/";
    });

    document.getElementById("refresh-turnos-btn")?.addEventListener("click", async () => {
        hideAlert();
        try {
            await cargarTurnos(user);
            showAlert("Lista de turnos actualizada.", "success");
        } catch (err) {
            showAlert(err.message, "error");
        }
    });

    document.getElementById("turno-form")?.addEventListener("submit", async (event) => {
        event.preventDefault();
        hideAlert();

        const payload = {
            servicio_id: document.getElementById("turno-servicio").value,
            fecha_turno: document.getElementById("turno-fecha").value,
            hora_turno: document.getElementById("turno-hora").value,
            notas: document.getElementById("turno-notas").value.trim(),
        };

        try {
            await apiRequest("/api/turnos", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            event.target.reset();
            showAlert("Turno reservado con exito.", "success");
            await cargarTurnos(user);
        } catch (err) {
            showAlert(err.message, "error");
        }
    });

    document.getElementById("servicio-form")?.addEventListener("submit", async (event) => {
        event.preventDefault();
        hideAlert();

        const payload = {
            nombre: document.getElementById("servicio-nombre").value.trim(),
            duracion_min: document.getElementById("servicio-duracion").value,
        };

        try {
            await apiRequest("/api/servicios", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            event.target.reset();
            showAlert("Nuevo servicio agregado.", "success");
            await cargarServicios();
        } catch (err) {
            showAlert(err.message, "error");
        }
    });

    document.getElementById("turnos-tbody")?.addEventListener("click", async (event) => {
        const target = event.target;
        if (!(target instanceof HTMLElement)) return;

        if (target.classList.contains("btn-guardar-estado")) {
            const turnoId = target.dataset.turnoId;
            const select = document.querySelector(`.estado-select[data-turno-id="${turnoId}"]`);
            if (select) {
                await actualizarEstadoTurno(turnoId, select.value, user);
            }
        } else if (target.classList.contains("btn-cancelar-turno")) {
            const turnoId = target.dataset.turnoId;
            await actualizarEstadoTurno(turnoId, "cancelado", user);
        }
    });

    try {
        await Promise.all([cargarServicios(), cargarTurnos(user)]);
    } catch (err) {
        showAlert(err.message, "error");
    }
}

document.addEventListener("DOMContentLoaded", () => {
    if (document.getElementById("login-form")) {
        initLoginPage();
    } else if (document.getElementById("turnos-tbody")) {
        initDashboardPage();
    } else if (document.getElementById("reportes-tbody")) {
        cargarReportes();
    }
});