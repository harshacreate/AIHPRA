// Illustrative Express configuration for the Atlas presentation fixture.
// Use the response ledger to compare declared configuration with deployed behavior.
export function applyDocumentHeaders(response) {
  response.setHeader(
    "Content-Security-Policy-Report-Only",
    "default-src 'self'",
  );
  response.setHeader("Strict-Transport-Security", "max-age=31536000");
  response.setHeader("X-Content-Type-Options", "nosniff");
  response.setHeader("Referrer-Policy", "strict-origin-when-cross-origin");
  response.cookie("theme", "light", { sameSite: "lax", path: "/" });
}
