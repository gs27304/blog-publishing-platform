const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function api(path, { token, body, ...options } = {}) {
    const headers = new Headers(options.headers || {});
    if (body !== undefined) headers.set("Content-Type", "application/json");
    if (token) headers.set("Authorization", `Bearer ${token}`);

    let response;
    try {
        response = await fetch(`${API_URL}${path}`, {
            ...options,
            headers,
            body: body === undefined ? options.body : JSON.stringify(body)
        });
    } catch (error) {
        if (error instanceof TypeError) {
            throw new Error("Could not connect to the server. Please try again.");
        }
        throw error;
    }

    if (response.status === 204) {
        if (!response.ok) throw new Error(`Request failed (${response.status}).`);
        return null;
    }

    const contentType = response.headers.get("content-type") || "";
    const data = contentType.includes("application/json") ? await response.json() : null;
    if (!response.ok) {
        const detail = data?.detail;
        const message = Array.isArray(detail)
            ? detail.map((item) => item.msg).join(" ")
            : detail;
        throw new Error(message || `Request failed (${response.status}).`);
    }
    return data;
}
