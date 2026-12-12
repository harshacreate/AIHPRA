const patterns = {
  tls: /\b(?:listen\s+443|ssl_certificate|https\.createServer|redirect.*https:\/\/)/i,
  hsts: /strict-transport-security|\b(?:hsts|strictTransportSecurity)\b/i,
  csp: /content-security-policy|\bcontentSecurityPolicy\b/i,
  framing: /frame-ancestors|x-frame-options|\bframeguard\b/i,
  nosniff: /x-content-type-options|\bnoSniff\b/i,
  referrer: /referrer-policy|\breferrerPolicy\b/i,
  cookies:
    /\b(?:res\.cookie|set_cookie|setcookie|set-cookie|document\.cookie)\b/i,
  mixed: /(?:\b(?:src|href)\s*=\s*["']http:\/\/)/i,
  integrity: /<script\b.*(?:src\s*=|integrity\s*=)/i,
};
export function locate(control, code) {
  const pattern = patterns[control];
  if (!pattern || !code) return [];
  const reason = ["mixed", "integrity"].includes(control)
    ? "Resource declaration candidate"
    : "Configuration candidate";
  return code
    .split(/\r\n?|\n/)
    .flatMap((text, index) =>
      pattern.test(text)
        ? [{ line: index + 1, text: text.trim().slice(0, 220), reason }]
        : [],
    )
    .slice(0, 80);
}
