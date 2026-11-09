// Preserve the server's account error contract for callers and future routing.
export async function httpError(response, fallback, ErrorType = Error) {
  let body;
  try { body = await response.json(); } catch { /* Non-JSON server failures use the fallback. */ }
  const error = new ErrorType(typeof body?.detail === "string" ? body.detail : fallback);
  error.status = response.status;
  error.code = typeof body?.code === "string" ? body.code : "http_error";
  return error;
}
