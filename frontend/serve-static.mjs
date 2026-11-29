import http from "node:http";
import fs from "node:fs";
import path from "node:path";

const PORT = Number(process.env.PORT || 3000);
const HOST = process.env.HOST || "127.0.0.1";
const OUT_DIR = path.resolve(process.cwd(), "out");
const UPSTREAM = (process.env.INTERNAL_API_URL || "http://127.0.0.1:8000/api/v1").replace(/\/+$/, "");

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".webmanifest": "application/manifest+json; charset=utf-8",
  ".txt": "text/plain; charset=utf-8",
  ".xml": "application/xml; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".woff2": "font/woff2",
  ".ico": "image/x-icon",
};

function setSecurityHeaders(res, pathname = "") {
  res.setHeader("X-Content-Type-Options", "nosniff");
  res.setHeader("X-Frame-Options", "DENY");
  res.setHeader("Referrer-Policy", "strict-origin-when-cross-origin");
  res.setHeader("Permissions-Policy", "camera=(), microphone=(), geolocation=()");
  res.setHeader(
    "Content-Security-Policy",
    "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' data:; connect-src 'self' https://janadhikar-api.onrender.com https://accounts.google.com; frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'"
  );
  if (
    pathname.startsWith("/admin") ||
    pathname.startsWith("/dashboard") ||
    pathname.startsWith("/auth")
  ) {
    res.setHeader("Cache-Control", "no-store, no-cache, must-revalidate");
  }
}

async function handleApiProxy(req, res, urlObj) {
  const relPath = urlObj.pathname.slice("/api/v1".length);
  if (
    relPath !== "" &&
    (!relPath.startsWith("/") ||
      relPath.startsWith("//") ||
      relPath.includes("..") ||
      relPath.includes("\\") ||
      relPath.includes("@"))
  ) {
    res.writeHead(400, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ detail: "Invalid API path." }));
    return;
  }
  const targetUrl = `${UPSTREAM}${relPath}${urlObj.search}`;
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  const bodyBuf = Buffer.concat(chunks);

  const forwardHeaders = {};
  for (const h of ["authorization", "content-type", "cookie", "x-csrf-token", "accept"]) {
    if (req.headers[h]) forwardHeaders[h] = String(req.headers[h]);
  }

  try {
    const upstreamRes = await fetch(targetUrl, {
      method: req.method,
      headers: forwardHeaders,
      body: !["GET", "HEAD", "OPTIONS"].includes(req.method || "GET") && bodyBuf.length > 0 ? bodyBuf : undefined,
      redirect: "manual",
    });

    const outHeaders = {};
    const ct = upstreamRes.headers.get("content-type");
    if (ct) outHeaders["Content-Type"] = ct;
    const cc = upstreamRes.headers.get("cache-control");
    if (cc) outHeaders["Cache-Control"] = cc;
    const setCookies = typeof upstreamRes.headers.getSetCookie === "function" ? upstreamRes.headers.getSetCookie() : [];
    if (setCookies.length > 0) outHeaders["Set-Cookie"] = setCookies;

    const raw = Buffer.from(await upstreamRes.arrayBuffer());
    res.writeHead(upstreamRes.status, outHeaders);
    res.end(raw);
  } catch {
    res.writeHead(502, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ detail: "Backend API service is temporarily waking up." }));
  }
}

function resolveStaticFile(pathname) {
  const decoded = decodeURIComponent(pathname);
  const normalized = path.posix.normalize(decoded);
  if (normalized.includes("..")) return null;

  const clean = normalized.replace(/^\/+/, "");
  const candidates = clean === ""
    ? [path.join(OUT_DIR, "index.html")]
    : [
        path.join(OUT_DIR, clean),
        path.join(OUT_DIR, `${clean}.html`),
        path.join(OUT_DIR, clean, "index.html"),
      ];

  for (const candidate of candidates) {
    const resolved = path.resolve(candidate);
    if (resolved !== OUT_DIR && !resolved.startsWith(OUT_DIR + path.sep)) continue;
    if (fs.existsSync(resolved) && fs.statSync(resolved).isFile()) {
      return resolved;
    }
  }
  const notFound = path.join(OUT_DIR, "404.html");
  return fs.existsSync(notFound) ? notFound : null;
}

const server = http.createServer(async (req, res) => {
  const urlObj = new URL(req.url || "/", `http://${HOST}:${PORT}`);
  setSecurityHeaders(res, urlObj.pathname);

  if (urlObj.pathname.startsWith("/api/v1")) {
    await handleApiProxy(req, res, urlObj);
    return;
  }

  const filePath = resolveStaticFile(urlObj.pathname);
  if (!filePath) {
    res.writeHead(404, { "Content-Type": "text/plain" });
    res.end("Not Found");
    return;
  }

  const ext = path.extname(filePath).toLowerCase();
  const status = filePath.endsWith("404.html") && urlObj.pathname !== "/404" ? 404 : 200;
  res.writeHead(status, { "Content-Type": MIME_TYPES[ext] || "application/octet-stream" });
  fs.createReadStream(filePath).pipe(res);
});

server.listen(PORT, HOST, () => {
  console.log(`JanAdhikar static server listening on http://${HOST}:${PORT}`);
});
